from datetime import date, datetime, timedelta
import json
from flask import Blueprint, flash, redirect, render_template, request, url_for
from constants import BLOOD_GROUPS, PRODUCT_TYPES, TEST_OUTCOMES
from extensions import db
from models import BloodUnit, Donation, Donor
from services.blood_service import check_eligibility
from utils import parse_date_field, redirect_with_validation_errors

bp = Blueprint('donations', __name__)


@bp.route("/donation/create/<int:donor_id>", methods=['GET', 'POST'])
def create_donation(donor_id):
    donor = Donor.query.get_or_404(donor_id)

    if request.method == 'POST':
        errors = []
        donation_date = parse_date_field(request.form.get('donation_date'), 'تاريخ التبرع', errors, required=True)
        donation_time_str = (request.form.get('donation_time') or '').strip()
        volume = (request.form.get('volume_ml') or '').strip()
        sample_id = (request.form.get('sample_id') or '').strip() or None

        if donation_date and donation_date > date.today():
            errors.append("تاريخ التبرع لا يمكن أن يكون في المستقبل.")
        if donation_time_str:
            try:
                parsed_time = datetime.strptime(donation_time_str, '%H:%M').time()
            except ValueError:
                errors.append("أدخل وقتًا صحيحًا بصيغة ساعة:دقيقة.")
                parsed_time = None
        else:
            parsed_time = datetime.utcnow().time()

        if not volume:
            errors.append("حجم التبرع مطلوب.")
            vol_i = None
        else:
            try:
                vol_i = int(volume)
                if not 1 <= vol_i <= 1000:
                    errors.append("حجم التبرع يجب أن يكون بين 1 و1000 مل.")
            except ValueError:
                vol_i = None
                errors.append("حجم التبرع يجب أن يكون عددًا صحيحًا.")
        if sample_id and len(sample_id) > 120:
            errors.append("رقم العينة يجب ألا يتجاوز 120 حرفًا.")
        if errors:
            return redirect_with_validation_errors(errors, 'donations.create_donation', donor_id=donor.id)

        donation_time = datetime.combine(donation_date, parsed_time)

        # التحقق من أهلية المتبرع
        eligible, reason = check_eligibility({
            'date_of_birth': donor.date_of_birth,
            'last_donation_date': donor.last_donation_date,
            'weight': donor.weight,
            'hemoglobin': donor.hemoglobin
        })

        if not eligible:
            flash(f"غير مسموح بتسجيل التبرع: {reason}", "danger")
            return redirect(url_for('donors.view_donor', donor_id=donor.id))

        # منع التبرع مرتين في نفس اليوم لنفس المتبرع
        existing_same_day = Donation.query.filter_by(donor_id=donor.id, donation_date=donation_date).first()
        if existing_same_day:
            flash("لا يمكن تسجيل أكثر من تبرع واحد في نفس اليوم للمتبرع نفسه.", "danger")
            return redirect(url_for('donors.view_donor', donor_id=donor.id))

        # مراجعة آخر تبرع للتأكد من مرور 56 يوم
        if donor.last_donation_date:
            days_since = (donation_date - donor.last_donation_date).days
            if days_since < 56:
                flash(f"المتبرع تبرع قبل {days_since} يومًا — يجب أن يمر 56 يومًا على الأقل بين التبرعات.", "danger")
                return redirect(url_for('donors.view_donor', donor_id=donor.id))

        # إنشاء سجل التبرع
        try:
            donation = Donation(
                donor_id=donor.id,
                donation_date=donation_date,
                donation_time=donation_time,
                volume_ml=vol_i,
                sample_id=sample_id,
                status='collected'
            )
            db.session.add(donation)
            #بحدث تاريخ آخر تبرع للمتبرع
            donor.last_donation_date = donation.donation_date
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash("حدث خطأ أثناء تسجيل التبرع. حاول مرة أخرى.", "danger")
            return redirect(url_for('donors.view_donor', donor_id=donor.id))

        flash("تم تسجيل التبرع. انتقل لإدخال نتائج المعمل.", "success")
        return redirect(url_for('donations.lab_test', donation_id=donation.id))

    # بعرض الفورم
    return render_template('donations/create.html', donor=donor, today=date.today().isoformat(), now_time=datetime.utcnow().strftime('%H:%M'))

@bp.route("/lab/<int:donation_id>", methods=['GET', 'POST'])
def lab_test(donation_id):
    donation = Donation.query.get_or_404(donation_id)
    donor = donation.donor
    if request.method == 'POST':
        errors = []
        blood_group = (request.form.get('blood_group') or donor.blood_group or '').strip()
        product_type = (request.form.get('product_type') or '').strip()
        hbv = (request.form.get('hbv') or '').strip()
        hcv = (request.form.get('hcv') or '').strip()
        hiv = (request.form.get('hiv') or '').strip()
        syph = (request.form.get('syph') or '').strip()
        notes = (request.form.get('notes') or '').strip() or None

        if blood_group not in BLOOD_GROUPS:
            errors.append("اختر فصيلة دم صحيحة.")
        if product_type not in PRODUCT_TYPES:
            errors.append("اختر نوع منتج صحيحًا.")
        if any(outcome not in TEST_OUTCOMES for outcome in (hbv, hcv, hiv, syph)):
            errors.append("أكمل نتائج الفحوصات باختيار نتيجة صحيحة لكل فحص.")
        if notes and len(notes) > 1000:
            errors.append("الملاحظات يجب ألا تتجاوز 1000 حرف.")
        if errors:
            return redirect_with_validation_errors(errors, 'donations.lab_test', donation_id=donation.id)

        results = {'HBV': hbv, 'HCV': hcv, 'HIV': hiv, 'Syphilis': syph}
        donation.test_results = json.dumps(results)
        donation.status = 'tested'
        donation.notes = notes

        # لو في نتيجة موجبة، رفض التبرع
        if any(v.lower() == 'positive' for v in results.values()):
            donation.status = 'rejected'
            db.session.commit()
            flash("الفحوصات أظهرت نتيجة موجبة → تم رفض التبرع.", "danger")
            return redirect(url_for('donors.view_donor', donor_id=donor.id))

        # إنشاء وحدة دم جديدة
        unit_code = f"BB-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{donation.id}"
        expiry = date.today() + timedelta(days=35)
        unit = BloodUnit(
            unit_code=unit_code,
            donation_id=donation.id,
            blood_group=blood_group or 'Unknown',
            product_type=product_type,
            collection_date=donation.donation_date,
            expiry_date=expiry,
            status='available',
            test_results=json.dumps(results)
        )
        db.session.add(unit)
        donation.status = 'unit_created'
        db.session.commit()
        flash(f"تم إنشاء وحدة دم (code: {unit_code}) وفحص سليم.", "success")
        return redirect(url_for('inventory.inventory'))

    return render_template('donations/lab.html', donation=donation, donor=donor, blood_groups=BLOOD_GROUPS, product_types=PRODUCT_TYPES, test_outcomes=TEST_OUTCOMES)

@bp.route("/donations")
def donation_list():
    donations = Donation.query.order_by(Donation.created_at.desc()).all()
    return render_template('donations/list.html', donations=donations)

