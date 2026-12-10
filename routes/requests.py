from flask import Blueprint, flash, redirect, render_template, request, url_for
import json

from constants import BLOOD_GROUPS, PRODUCT_TYPES
from extensions import db
from models import BloodRequest
from services.blood_service import get_compatible_units
from utils import redirect_with_validation_errors

bp = Blueprint('requests', __name__)


@bp.route("/requests", methods=['GET', 'POST'])
def requests_list():
    if request.method == 'POST':
        errors = []
        requester = (request.form.get('requester_name') or '').strip()
        required_blood_group = (request.form.get('required_blood_group') or '').strip()
        product_type = (request.form.get('product_type') or '').strip()
        quantity_value = (request.form.get('quantity') or '').strip()
        urgency = request.form.get('urgency') or 'normal'

        if not requester:
            errors.append("اسم الجهة أو المستشفى مطلوب.")
        elif len(requester) > 200:
            errors.append("اسم الجهة يجب ألا يتجاوز 200 حرف.")
        if required_blood_group not in BLOOD_GROUPS:
            errors.append("اختر فصيلة دم صحيحة.")
        if product_type not in PRODUCT_TYPES:
            errors.append("اختر نوع منتج صحيحًا.")
        try:
            quantity = int(quantity_value)
            if not 1 <= quantity <= 1000:
                errors.append("الكمية يجب أن تكون بين 1 و1000.")
        except ValueError:
            quantity = None
            errors.append("أدخل كمية صحيحة.")
        if errors:
            return redirect_with_validation_errors(errors, 'requests.requests_list')

        req = BloodRequest(requester_name=requester, required_blood_group=required_blood_group,
                           product_type=product_type, quantity=quantity, urgency=urgency)
        db.session.add(req)
        db.session.commit()
        flash("تم إنشاء الطلب. يمكنك الآن محاولة تلبية الطلب.", "success")
        return redirect(url_for('requests.requests_list'))

    reqs = BloodRequest.query.order_by(BloodRequest.created_at.desc()).all()
    return render_template('requests/list.html', reqs=reqs, blood_groups=BLOOD_GROUPS, product_types=PRODUCT_TYPES)

@bp.route("/requests/fulfill/<int:request_id>", methods=['GET', 'POST'])
def fulfill_request(request_id):
    req = BloodRequest.query.get_or_404(request_id)
    if request.method == 'POST':
        comps = get_compatible_units(req.required_blood_group, req.product_type)
        needed = req.quantity
        chosen = []
        for u in comps:
            if needed <= 0:
                break
            chosen.append(u)
            needed -= 1
        if not chosen:
            flash("لا توجد وحدات متاحة متوافقة الآن.", "danger")
            return redirect(url_for('requests.requests_list'))
        unit_codes = []
        for u in chosen:
            u.status = 'issued'
            unit_codes.append(u.unit_code)
        req.fulfilled_units = json.dumps(unit_codes)
        req.status = 'fulfilled' if len(unit_codes) >= req.quantity else 'partially_fulfilled'
        db.session.commit()
        flash(f"تم إصدار {len(unit_codes)} وحدة. (Codes: {', '.join(unit_codes)})", "success")
        return redirect(url_for('requests.requests_list'))
    comps = get_compatible_units(req.required_blood_group, req.product_type)
    return render_template('requests/fulfill.html', req=req, comps=comps)

