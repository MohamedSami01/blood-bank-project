from flask import Blueprint, flash, redirect, render_template, url_for
from extensions import db
from models import BloodUnit

bp = Blueprint('inventory', __name__)


@bp.route("/inventory")
def inventory():
    units = BloodUnit.query.order_by(BloodUnit.expiry_date.asc()).all()
    return render_template('inventory/list.html', units=units)

@bp.route("/unit/reserve/<int:unit_id>")
def reserve_unit(unit_id):
    unit = BloodUnit.query.get_or_404(unit_id)
    if unit.status != 'available':
        flash("الوحدة غير متاحة للحجز", "danger")
        return redirect(url_for('inventory.inventory'))
    unit.status = 'reserved'
    db.session.commit()
    flash("تم حجز الوحدة", "success")
    return redirect(url_for('inventory.inventory'))

