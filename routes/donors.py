from datetime import date
import json
import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from PIL import UnidentifiedImageError
from werkzeug.utils import secure_filename

from constants import BLOOD_GROUPS, CHRONIC_OPTIONS
from extensions import db
from models import BloodRequest, BloodUnit, Donor
from services.blood_service import calculate_age, check_eligibility
from utils import ALLOWED_EXT, parse_date_field, parse_number_field, redirect_with_validation_errors, save_optimized_photo

bp = Blueprint('donors', __name__)


@bp.route("/", methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        errors = []
        full_name = (request.form.get('full_name') or '').strip()
        phone = (request.form.get('phone') or '').strip() or None
        address = (request.form.get('address') or '').strip() or None
        blood_group = (request.form.get('blood_group') or '').strip()
        dob_date = parse_date_field(request.form.get('date_of_birth'), 'تاريخ الميلاد', errors, required=True)
        last_date = parse_date_field(request.form.get('last_donation_date'), 'تاريخ آخر تبرع', errors)
        weight_f = parse_number_field(request.form.get('weight'), 'الوزن', errors, 1, 400)
        hb_f = parse_number_field(request.form.get('hemoglobin'), 'الهيموغلوبين', errors, 1, 30)

        if not full_name:
            errors.append("الاسم الكامل مطلوب.")
        elif len(full_name) > 200:
            errors.append("الاسم الكامل يجب ألا يتجاوز 200 حرف.")
        if blood_group not in BLOOD_GROUPS:
            errors.append("اختر فصيلة دم صحيحة.")
        if phone and (
            not re.fullmatch(r'[\d+().\-\s]{7,20}', phone)
            or not 7 <= len(re.findall(r'\d', phone)) <= 15
        ):
            errors.append("أدخل رقم هاتف صحيحًا (من 7 إلى 15 رقمًا).")
        if address and len(address) > 400:
            errors.append("العنوان يجب ألا يتجاوز 400 حرف.")
        if dob_date and dob_date > date.today():
            errors.append("تاريخ الميلاد لا يمكن أن يكون في المستقبل.")
        if last_date and last_date > date.today():
            errors.append("تاريخ آخر تبرع لا يمكن أن يكون في المستقبل.")
        if dob_date and last_date and last_date < dob_date:
            errors.append("تاريخ آخر تبرع يجب أن يأتي بعد تاريخ الميلاد.")

        # بتعامل مع الامراض المزمنة
        conds = request.form.getlist('chronic') or []
        other_cond = request.form.get('chronic_other') or ''
        if any(condition not in CHRONIC_OPTIONS for condition in conds):
            errors.append("اختر الأمراض المزمنة من الخيارات المتاحة.")
        if other_cond.strip():
            conds.append(other_cond.strip())
        if len(other_cond.strip()) > 200:
            errors.append("وصف الحالة الأخرى يجب ألا يتجاوز 200 حرف.")
        chronic_json = json.dumps(conds, ensure_ascii=False)

        # Validate uploads before saving anything.
        photo = request.files.get('photo')
        photo_filename = None
        if photo and photo.filename:
            fname = secure_filename(photo.filename)
            ext = fname.rsplit('.',1)[-1].lower() if '.' in fname else ''
            if not fname or ext not in ALLOWED_EXT:
                errors.append("صيغة الصورة غير مدعومة. استخدم PNG أو JPG أو WEBP أو GIF.")
            else:
                try:
                    photo_filename = save_optimized_photo(photo)
                except (UnidentifiedImageError, OSError):
                    errors.append("تعذر قراءة ملف الصورة. استخدم صورة صالحة.")

        if errors:
            return redirect_with_validation_errors(errors, 'donors.index')

        donor = Donor(
            full_name=full_name, phone=phone, address=address,
            blood_group=blood_group, date_of_birth=dob_date,
            last_donation_date=last_date, weight=weight_f, hemoglobin=hb_f,
            chronic_conditions=chronic_json, photo_filename=photo_filename
        )
        db.session.add(donor)
        db.session.commit()

        eligible, msg = check_eligibility({
            'date_of_birth': dob_date,
            'last_donation_date': last_date,
            'weight': weight_f,
            'hemoglobin': hb_f
        })
        flash(msg, 'success' if eligible else 'danger')
        return redirect(url_for('donors.index'))

    donors = Donor.query.order_by(Donor.created_at.desc()).all()
    donors_info = []
    for d in donors:
        eligible, reason = check_eligibility({
            'date_of_birth': d.date_of_birth,
            'last_donation_date': d.last_donation_date,
            'weight': d.weight,
            'hemoglobin': d.hemoglobin
        })
        donors_info.append({
            'donor': d,
            'eligible': eligible,
            'reason': reason,
            'age': calculate_age(d.date_of_birth) if d.date_of_birth else None,
            'chronic': json.loads(d.chronic_conditions) if d.chronic_conditions else []
        })
    eligible_count = sum(1 for item in donors_info if item['eligible'])
    available_units = BloodUnit.query.filter_by(status='available').count()
    pending_requests = BloodRequest.query.filter_by(status='pending').count()

    # عرض الصفحة
    return render_template('donors/index.html', donors_info=donors_info, chronic_options=CHRONIC_OPTIONS, eligible_count=eligible_count, available_units=available_units, pending_requests=pending_requests, blood_groups=BLOOD_GROUPS, today=date.today().isoformat())

@bp.route("/donor/<int:donor_id>")
def view_donor(donor_id):
    d = Donor.query.get_or_404(donor_id)
    chronic = json.loads(d.chronic_conditions) if d.chronic_conditions else []
    return render_template('donors/detail.html', d=d, chronic=chronic)

