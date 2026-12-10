from datetime import date

from constants import COMPATIBILITY
from models import BloodUnit


def calculate_age(dob: date) -> int:
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def days_between(first: date, second: date) -> int:
    return (first - second).days


def check_eligibility(donor: dict):
    today = date.today()
    if not donor.get("date_of_birth"):
        return False, "تاريخ الميلاد غير مُدخل"

    age = calculate_age(donor["date_of_birth"])
    if age is None:
        return False, "خطأ في تاريخ الميلاد"
    if age < 18:
        return False, f"العمر {age} أقل من 18 سنة"
    if age > 65:
        return False, f"العمر {age} أكبر من 65 سنة"

    last = donor.get("last_donation_date")
    if last:
        diff_days = days_between(today, last)
        if diff_days < 56:
            return False, f"آخر تبرع كان منذ {diff_days} يوم — يحتاج 56 يوم"

    weight = donor.get("weight")
    if weight is not None and weight < 50:
        return False, f"الوزن {weight} كجم أقل من 50 كجم"

    hemoglobin = donor.get("hemoglobin")
    if hemoglobin is not None and hemoglobin < 12.5:
        return False, f"الهيموجلوبين {hemoglobin} أقل من 12.5"

    return True, "مؤهّل للتبرع"


def get_compatible_units(request_blood_group, product_type='Whole'):
    if not request_blood_group:
        return []

    compatible = []
    units = BloodUnit.query.filter_by(status='available', product_type=product_type).order_by(
        BloodUnit.expiry_date.asc()
    ).all()
    allowed_recipients = COMPATIBILITY.get(request_blood_group, [])
    for unit in units:
        if unit.blood_group in allowed_recipients:
            compatible.append(unit)
    return compatible
