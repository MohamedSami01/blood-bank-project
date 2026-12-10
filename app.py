# app.py (UPDATED: uploads, phone/address, chronic conditions, donation timestamp)
from datetime import date, datetime, timedelta #التعامل مع التواريخ والوقت
import json #للتعامل مع الامراض المزمنة
import math
import os #لرفع الصور لو موجودة
import re
from flask import Flask, request, redirect, url_for, render_template_string, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

# ---------------- App + DB setup ----------------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret'  # غيّره لما تنشر
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bloodbank.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Upload config
BASE_DIR = os.path.dirname(__file__) #المسار الاساسي بتاع المشروع
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads') #المجلد بتاع الصور 
os.makedirs(UPLOAD_FOLDER, exist_ok=True) #هنا بعمل انشاء للمجلد بتاع الصور لو مش موجود
ALLOWED_EXT = {'png','jpg','jpeg','webp','gif'} #الامتدادات المسموح بيها للصور

def parse_date_field(value, label, errors, required=False):
    value = (value or '').strip()
    if not value:
        if required:
            errors.append(f"{label} مطلوب.")
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        errors.append(f"{label} غير صالح.")
        return None

def parse_number_field(value, label, errors, minimum, maximum):
    value = (value or '').strip()
    if not value:
        return None
    try:
        number = float(value)
    except ValueError:
        errors.append(f"{label} يجب أن يكون رقمًا.")
        return None
    if not math.isfinite(number) or not minimum <= number <= maximum:
        errors.append(f"{label} يجب أن يكون بين {minimum} و{maximum}.")
        return None
    return number

def redirect_with_validation_errors(errors, endpoint, **values):
    for error in errors:
        flash(error, 'danger')
    return redirect(url_for(endpoint, **values))

# ---------------- Models ----------------
class Donor(db.Model):
    id = db.Column(db.Integer, primary_key=True) #بيانات المتبرع
    full_name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(50))
    address = db.Column(db.String(400))
    blood_group = db.Column(db.String(10))
    date_of_birth = db.Column(db.Date)
    last_donation_date = db.Column(db.Date) #بيانات طبية
    weight = db.Column(db.Float)
    hemoglobin = db.Column(db.Float)
    chronic_conditions = db.Column(db.Text)  # store JSON list or text
    photo_filename = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    donations = db.relationship('Donation', backref='donor', lazy=True)

class Donation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('donor.id'), nullable=False) #ربط التبرع بالمتبرع
    donation_date = db.Column(db.Date, default=date.today) #تاريخ ووقت التبرع
    donation_time = db.Column(db.DateTime, default=datetime.utcnow)  # timestamp
    volume_ml = db.Column(db.Integer) #بيانات التبرع
    sample_id = db.Column(db.String(120))
    status = db.Column(db.String(50), default='collected')  # ملاحظات ونتائج التبرع
    notes = db.Column(db.Text)
    test_results = db.Column(db.Text)  # optional json
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    blood_unit = db.relationship('BloodUnit', backref='donation', uselist=False)

class BloodUnit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    unit_code = db.Column(db.String(120), unique=True, nullable=False) #كود الوحدة
    donation_id = db.Column(db.Integer, db.ForeignKey('donation.id'), nullable=False) #ربط الوحدة بالتبرع
    blood_group = db.Column(db.String(10), nullable=False) #فصيلة الدم
    product_type = db.Column(db.String(50), default='Whole')  # RBC, Plasma, Whole
    collection_date = db.Column(db.Date, default=date.today) #تاريخ السحب والانتهاء
    expiry_date = db.Column(db.Date)
    status = db.Column(db.String(50), default='available')  # حالة الوحدة
    test_results = db.Column(db.Text)  # نتائج الفحوصات (json)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class BloodRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    requester_name = db.Column(db.String(200)) #اسم الجهة اللي طالبة الدم
    required_blood_group = db.Column(db.String(10)) #فصيلة الدم المطلوبة
    product_type = db.Column(db.String(50), default='Whole') #نوع المنتج المطلوب
    quantity = db.Column(db.Integer, default=1) #الكمية المطلوبة
    urgency = db.Column(db.String(50), default='normal') #الأولوية
    status = db.Column(db.String(50), default='pending')  #حالة الطلب
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    fulfilled_units = db.Column(db.Text)  # json list of unit_codes

# ensure tables
with app.app_context():
    db.create_all()

# حساب العمر
def calculate_age(dob: date) -> int:
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

# حساب الفرق بالأيام بين تاريخين
def days_between(d1: date, d2: date) -> int:
    return (d1 - d2).days

# التحقق من أهلية المتبرع
def check_eligibility(donor: dict):
    """
    donor: dict with keys date_of_birth, last_donation_date, weight, hemoglobin
    returns: (eligible:bool, reason:str)
    """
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

    hb = donor.get("hemoglobin")
    if hb is not None and hb < 12.5:
        return False, f"الهيموجلوبين {hb} أقل من 12.5"

    return True, "مؤهّل للتبرع"

BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
PRODUCT_TYPES = ['Whole', 'RBC', 'Plasma']
TEST_OUTCOMES = ['negative', 'positive']

# توافق فصائل الدم
COMPATIBILITY = {
    'O-': ['O-','O+','A-','A+','B-','B+','AB-','AB+'],
    'O+': ['O+','A+','B+','AB+'],
    'A-': ['A-','A+','AB-','AB+'],
    'A+': ['A+','AB+'],
    'B-': ['B-','B+','AB-','AB+'],
    'B+': ['B+','AB+'],
    'AB-': ['AB-','AB+'],
    'AB+': ['AB+'],
}

#بجيب الوحدات المتوافقة مع فصيلة الدم المطلوبة
def get_compatible_units(request_blood_group, product_type='Whole'):
    if not request_blood_group:
        return []
    comps = []
    for unit in BloodUnit.query.filter_by(status='available', product_type=product_type).order_by(BloodUnit.expiry_date.asc()).all():
        allowed_recipients = COMPATIBILITY.get(unit.blood_group, [])
        if request_blood_group in allowed_recipients:
            comps.append(unit)
    return comps

# كود HTML الأساسي
BASE_HTML = """
<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <title>نظام إدارة بنك الدم - متكامل</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.rtl.min.css" rel="stylesheet">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.1/font/bootstrap-icons.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css">
  <style>
    :root{--brand:#4c0c58;--brand-dark:#34023d;--brand-soft:#f5eaf3;--brand-gradient:linear-gradient(110deg,#921b62 0%,#4c0c58 52%,#6e185f 100%);--ink:#202938;--muted:#697586;--surface:#fff;--line:#e7eaf0;--bs-danger:#4c0c58;--bs-danger-rgb:76,12,88;--bs-danger-text-emphasis:#34023d;--bs-danger-bg-subtle:#f5eaf3;--bs-danger-border-subtle:#d8c8e2}
    body{padding:24px 0;background:#f4f6f9;color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
    .container{max-width:1440px}
    .app-header{display:flex;justify-content:space-between;align-items:center;gap:20px;background:var(--surface);padding:18px 22px;margin-bottom:24px;border:1px solid var(--line);border-radius:16px;box-shadow:0 4px 18px rgba(24,39,75,.045)}
    .brand{display:flex;align-items:center;gap:12px;min-width:0}
    .logo{height:46px;width:46px;object-fit:contain}
    .brand-mark{display:grid;place-items:center;width:46px;height:46px;border-radius:14px;background:var(--brand-soft);color:var(--brand);font-size:1.45rem}
    .brand h1{font-size:1.15rem;font-weight:750;margin:0}
    .brand small{display:block;color:var(--muted);margin-top:3px}
    .main-nav{display:grid;grid-template-columns:repeat(4,auto);gap:6px;padding:6px;background:#f8f3f8;border:1px solid var(--line);border-radius:14px}
    .main-nav .btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;border:1px solid transparent;border-radius:10px;padding:9px 13px;background:transparent;color:var(--muted);font-weight:600;white-space:nowrap;transition:background .18s ease,color .18s ease,transform .18s ease}
    .main-nav .btn:hover,.main-nav .btn:focus-visible{background:#fff;border-color:#e6d9e8;color:var(--brand);transform:translateY(-1px)}
    .main-nav .btn.active,.main-nav .btn[aria-current="page"]{background:var(--brand-gradient);border-color:transparent;color:#fff;box-shadow:0 3px 9px rgba(76,12,88,.2)}
    .page-heading{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:18px}
    .page-heading h2{font-size:1.45rem;font-weight:750;margin:0}
    .page-heading p{color:var(--muted);margin:5px 0 0}
    .card{border:1px solid var(--line);border-radius:14px;box-shadow:0 4px 18px rgba(24,39,75,.04)}
    .section-card{padding:22px;margin-bottom:22px}
    .section-title{font-size:1.1rem;font-weight:700;margin-bottom:4px}
    .section-subtitle,.small-muted{font-size:.9rem;color:var(--muted)}
    .stat-card{height:100%;padding:18px;display:flex;align-items:center;gap:14px}
    .stat-icon{display:grid;place-items:center;width:46px;height:46px;flex:none;border-radius:13px;background:var(--brand-soft);color:var(--brand);font-size:1.3rem}
    .stat-value{font-size:1.55rem;font-weight:750;line-height:1.15}
    .stat-label{color:var(--muted);font-size:.9rem;margin-top:4px}
    .form-label{font-weight:600;font-size:.92rem}
    .form-control,.form-select{border-color:#dce1e8;border-radius:9px;min-height:42px}
    .form-control:focus,.form-select:focus{border-color:#9f6b9f;box-shadow:0 0 0 .2rem rgba(76,12,88,.14)}
    .form-control.is-invalid,.form-select.is-invalid{border-color:#9f6b9f;background-image:none;box-shadow:0 0 0 .15rem rgba(76,12,88,.1)}
    .custom-select-source{position:absolute!important;width:1px!important;height:1px!important;padding:0!important;margin:-1px!important;overflow:hidden!important;clip:rect(0,0,0,0)!important;white-space:nowrap!important;border:0!important;opacity:0!important;pointer-events:none!important}
    .custom-select-trigger{display:block;width:100%;text-align:start;cursor:pointer}
    .custom-select-trigger.is-invalid{border-color:#9f6b9f;box-shadow:0 0 0 .15rem rgba(76,12,88,.1)}
    .custom-select-panel{position:fixed;z-index:1085;display:flex;flex-direction:column;gap:4px;max-height:260px;overflow-y:auto;padding:6px;background:#fff;border:1px solid var(--line);border-radius:10px;box-shadow:0 8px 24px rgba(24,39,75,.18)}
    .custom-select-panel[hidden]{display:none}
    .custom-select-option{width:100%;min-height:42px;padding:8px 12px;border:0;border-radius:7px;background:transparent;color:var(--ink);font:inherit;text-align:start;cursor:pointer}
    .custom-select-option:hover,.custom-select-option:focus-visible{background:var(--brand-soft);color:var(--brand)}
    .custom-select-option[aria-selected="true"]{background:var(--brand-gradient);color:#fff}
    .field-error{display:block;color:var(--brand);font-size:.85rem;margin-top:5px}
    .ltr-select{direction:ltr;text-align:left;background-position:right .75rem center,right .75rem center;padding-right:2.25rem;padding-left:.75rem}
    .flatpickr-calendar{direction:rtl;font-family:inherit}
    .flatpickr-calendar .flatpickr-months .flatpickr-prev-month{right:0;left:auto}
    .flatpickr-calendar .flatpickr-months .flatpickr-next-month{left:0;right:auto}
    .flatpickr-calendar .flatpickr-current-month{direction:rtl;display:flex;align-items:center;justify-content:center;gap:6px}
    .flatpickr-picker-trigger{border:1px solid var(--line);border-radius:7px;background:#fff;color:var(--ink);font:inherit;font-size:.9rem;line-height:1.2;padding:4px 8px;cursor:pointer}
    .flatpickr-picker-trigger:hover,.flatpickr-picker-trigger:focus-visible{border-color:var(--brand);color:var(--brand)}
    .flatpickr-picker-panel{position:absolute;top:38px;left:8px;right:8px;z-index:5;max-height:240px;overflow-y:auto;padding:10px;background:#fff;border:1px solid var(--line);border-radius:10px;box-shadow:0 8px 24px rgba(24,39,75,.16)}
    .flatpickr-picker-panel[hidden]{display:none}
    .flatpickr-picker-grid{display:grid;gap:6px}
    .flatpickr-year-grid{grid-template-columns:repeat(4,minmax(0,1fr))}
    .flatpickr-month-grid{grid-template-columns:repeat(4,minmax(0,1fr))}
    .flatpickr-picker-option{min-height:34px;border:0;border-radius:7px;background:#f7f4f8;color:var(--ink);font:inherit;cursor:pointer}
    .flatpickr-picker-option:hover,.flatpickr-picker-option:focus-visible{background:var(--brand-soft);color:var(--brand)}
    .flatpickr-picker-option.is-selected{background:var(--brand);color:#fff}
    .btn-primary{background:var(--brand-gradient);border-color:transparent}
    .btn-primary:hover,.btn-primary:focus-visible{background:linear-gradient(110deg,#76154f 0%,#350a3e 52%,#5a114c 100%);border-color:transparent}
    .btn-outline-primary{color:var(--brand);border-color:var(--brand)}
    .btn-outline-primary:hover,.btn-outline-primary:focus-visible{color:#fff;background:var(--brand-gradient);border-color:transparent}
    .required-marker{margin-inline-start:4px;color:var(--brand);font-size:1.05em;font-weight:800}
    .donor-page-heading{justify-content:flex-start}
    .donor-cta,.donor-submit{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:50px;padding:12px 22px;border-radius:12px;font-size:1rem;font-weight:700;white-space:nowrap}
    .donor-cta{box-shadow:0 4px 12px rgba(76,12,88,.18)}
    .donor-cta:hover,.donor-submit:hover{transform:translateY(-1px);box-shadow:0 6px 16px rgba(76,12,88,.22)}
    .donor-form-actions{display:flex;justify-content:flex-start;margin-top:18px}
    .alert-danger{--bs-alert-color:var(--bs-danger-text-emphasis);--bs-alert-bg:var(--bs-danger-bg-subtle);--bs-alert-border-color:var(--bs-danger-border-subtle)}
    .text-danger{color:var(--brand)!important}
    .cond-badge{margin-left:12px;display:inline-block;margin-bottom:7px}
    .cond-badge input[type="checkbox"]{accent-color:var(--brand)}
    .donor-profile{max-width:900px;margin:0 auto;align-items:center}
    .donor-profile-details{text-align:center}
    .donor-profile-details h4{margin-bottom:20px}
    .request-form{margin-inline-end:24px}
    .table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:12px}
    .table{margin:0;vertical-align:middle}
    .table thead th{background:#f7f8fa;color:#505b6b;font-size:.86rem;font-weight:700;white-space:nowrap;border-bottom:1px solid var(--line)}
    .table td{padding:12px 10px}
    .table tbody tr:last-child td{border-bottom:0}
    [hidden]{display:none!important}
    .donor-search-wrap{flex:0 1 360px;max-width:360px}
    .donor-search{max-width:none;padding-inline-start:2.5rem}
    .donor-search-wrap .bi-search{position:absolute;inset-inline-start:14px;top:14px;color:var(--muted);pointer-events:none}
    .donor-search-count{display:block;margin-top:6px;color:var(--muted);font-size:.82rem}
    .alert{border-radius:10px}
    @media(max-width:768px){
      body{padding:12px 0}
      body>:not(.container):not(.flatpickr-calendar):not(.custom-select-panel):not(script){width:calc(100% - 24px);max-width:1440px;margin-left:auto;margin-right:auto}
      .row{margin-left:0;margin-right:0}
      .app-header{align-items:flex-start;flex-direction:column;padding:16px}
      .main-nav{width:100%;grid-template-columns:repeat(2,minmax(0,1fr))}
      .page-heading{align-items:flex-start;flex-direction:column}
      .donor-cta,.donor-submit{width:100%}
      body form>.btn{width:100%;min-height:46px}
      .donor-search-wrap{flex-basis:auto;width:100%;max-width:none}
      .donor-search{width:100%}
      .request-form{margin-inline-end:0}
      .table-wrap{max-width:100%;overflow-x:auto;overscroll-behavior-inline:contain}
      .section-card{padding:16px}
      .summary-grid{margin-inline:0}
    }
  </style>
</head>
<body>
<div class="container">
  <header class="app-header">
    <div class="brand">
      <img src="{{ url_for('static', filename='img/logo.png') }}" class="logo" alt="" onerror="this.style.display='none';this.nextElementSibling.style.display='grid'">
      <span class="brand-mark" style="display:none"><i class="bi bi-droplet-half"></i></span>
      <div>
        <h1>نظام إدارة بنك الدم</h1>
        <small>إدارة المتبرعين والمخزون والطلبات</small>
      </div>
    </div>
    <nav class="main-nav" aria-label="التنقل الرئيسي">
      <a class="btn btn-sm {% if request.endpoint in ['index', 'view_donor'] %}active{% endif %}" href="{{ url_for('index') }}" {% if request.endpoint in ['index', 'view_donor'] %}aria-current="page"{% endif %}><i class="bi bi-house"></i> الرئيسية</a>
      <a class="btn btn-sm {% if request.endpoint in ['donation_list', 'create_donation', 'lab_test'] %}active{% endif %}" href="{{ url_for('donation_list') }}" {% if request.endpoint in ['donation_list', 'create_donation', 'lab_test'] %}aria-current="page"{% endif %}><i class="bi bi-list-ul"></i> سجل التبرعات</a>
      <a class="btn btn-sm {% if request.endpoint == 'inventory' %}active{% endif %}" href="{{ url_for('inventory') }}" {% if request.endpoint == 'inventory' %}aria-current="page"{% endif %}><i class="bi bi-box-seam"></i> المخزون</a>
      <a class="btn btn-sm {% if request.endpoint in ['requests_list', 'fulfill_request'] %}active{% endif %}" href="{{ url_for('requests_list') }}" {% if request.endpoint in ['requests_list', 'fulfill_request'] %}aria-current="page"{% endif %}><i class="bi bi-envelope-paper"></i> الطلبات</a>
    </nav>
  </header>

  {% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
      {% for cat, msg in messages %}
        <div class="alert alert-{{cat}}">{{msg}}</div>
      {% endfor %}
    {% endif %}
  {% endwith %}

  {{ content|safe }}

</div>
<script src="https://cdn.jsdelivr.net/npm/flatpickr"></script>
<script src="https://cdn.jsdelivr.net/npm/flatpickr/dist/l10n/ar.js"></script>
<script>
  function initializeArabicDatePickers() {
    document.querySelectorAll('.js-date-picker').forEach((input) => {
      if (input._flatpickr) return;
      flatpickr(input, {
        locale: 'ar',
        dateFormat: 'Y-m-d',
        altInput: true,
        altFormat: 'd/m/Y',
        allowInput: true,
        disableMobile: true,
        minDate: new Date(new Date().getFullYear() - 120, 0, 1),
        maxDate: input.dataset.maxDate || undefined,
        onReady: function(_, __, instance) {
          const currentYear = new Date().getFullYear();
          const monthButton = document.createElement('button');
          monthButton.type = 'button';
          monthButton.className = 'flatpickr-picker-trigger';
          monthButton.setAttribute('aria-label', 'اختر الشهر');
          const yearButton = document.createElement('button');
          yearButton.type = 'button';
          yearButton.className = 'flatpickr-picker-trigger';
          yearButton.setAttribute('aria-label', 'اختر السنة');

          const pickerPanel = document.createElement('div');
          pickerPanel.className = 'flatpickr-picker-panel';
          pickerPanel.hidden = true;
          const yearGrid = document.createElement('div');
          yearGrid.className = 'flatpickr-picker-grid flatpickr-year-grid';
          const monthGrid = document.createElement('div');
          monthGrid.className = 'flatpickr-picker-grid flatpickr-month-grid';

          for (let year = currentYear; year >= currentYear - 120; year -= 1) {
            const option = document.createElement('button');
            option.type = 'button';
            option.className = 'flatpickr-picker-option';
            option.textContent = String(year);
            option.dataset.year = String(year);
            option.addEventListener('click', () => {
              instance.changeYear(year);
              pickerPanel.hidden = true;
            });
            yearGrid.appendChild(option);
          }

          instance.l10n.months.longhand.forEach((month, index) => {
            const option = document.createElement('button');
            option.type = 'button';
            option.className = 'flatpickr-picker-option';
            option.textContent = month;
            option.dataset.month = String(index);
            option.addEventListener('click', () => {
              instance.changeMonth(index - instance.currentMonth);
              pickerPanel.hidden = true;
            });
            monthGrid.appendChild(option);
          });

          const syncPicker = () => {
            monthButton.textContent = instance.l10n.months.longhand[instance.currentMonth];
            yearButton.textContent = String(instance.currentYear);
            yearGrid.querySelectorAll('[data-year]').forEach((option) => {
              const selected = Number(option.dataset.year) === instance.currentYear;
              option.classList.toggle('is-selected', selected);
              option.setAttribute('aria-pressed', String(selected));
            });
            monthGrid.querySelectorAll('[data-month]').forEach((option) => {
              const selected = Number(option.dataset.month) === instance.currentMonth;
              option.classList.toggle('is-selected', selected);
              option.setAttribute('aria-pressed', String(selected));
            });
          };
          const togglePicker = (type) => {
            const opening = pickerPanel.hidden || pickerPanel.dataset.type !== type;
            pickerPanel.hidden = !opening;
            if (opening) {
              pickerPanel.dataset.type = type;
              pickerPanel.replaceChildren(type === 'year' ? yearGrid : monthGrid);
              syncPicker();
              pickerPanel.querySelector('.is-selected')?.scrollIntoView({block: 'nearest'});
            }
          };

          monthButton.addEventListener('click', () => togglePicker('month'));
          yearButton.addEventListener('click', () => togglePicker('year'));
          pickerPanel.addEventListener('keydown', (event) => {
            if (event.key === 'Escape') {
              pickerPanel.hidden = true;
              yearButton.focus();
            }
          });
          instance.monthElements[0].replaceWith(monthButton);
          instance.currentYearElement.parentElement.replaceWith(yearButton);
          instance.calendarContainer.appendChild(pickerPanel);
          instance.config.onYearChange.push(syncPicker);
          instance.config.onMonthChange.push(syncPicker);
          syncPicker();
        }
      });
    });
  }
  window.addEventListener('load', initializeArabicDatePickers, {once: true});

  function initializeCustomSelects() {
    const instances = [];
    let selectIndex = 0;
    const closeAll = () => {
      instances.forEach((instance) => {
        instance.panel.hidden = true;
        instance.trigger.setAttribute('aria-expanded', 'false');
      });
    };

    document.querySelectorAll('select.ltr-select').forEach((select) => {
      selectIndex += 1;
      const label = select.labels && select.labels.length ? select.labels[0] : select.parentElement.querySelector('label');
      const labelId = label ? (label.id || `custom-select-label-${selectIndex}`) : '';
      if (label && !label.id) label.id = labelId;

      const trigger = document.createElement('button');
      trigger.type = 'button';
      trigger.className = `${select.className} custom-select-trigger`;
      trigger.setAttribute('aria-haspopup', 'listbox');
      trigger.setAttribute('aria-expanded', 'false');
      trigger.setAttribute('aria-controls', `custom-select-options-${selectIndex}`);
      if (labelId) trigger.setAttribute('aria-labelledby', labelId);
      else trigger.setAttribute('aria-label', select.name || 'اختر قيمة');

      const panel = document.createElement('div');
      panel.id = `custom-select-options-${selectIndex}`;
      panel.className = 'custom-select-panel';
      panel.setAttribute('role', 'listbox');
      panel.dir = select.dir || 'ltr';
      panel.hidden = true;

      const options = Array.from(select.options).map((option) => {
        const item = document.createElement('button');
        item.type = 'button';
        item.className = 'custom-select-option';
        item.setAttribute('role', 'option');
        item.textContent = option.textContent;
        item.setAttribute('aria-selected', String(option.selected));
        item.addEventListener('click', () => {
          select.value = option.value;
          select.dispatchEvent(new Event('input', {bubbles: true}));
          select.dispatchEvent(new Event('change', {bubbles: true}));
          closeAll();
          trigger.focus();
        });
        panel.appendChild(item);
        return {source: option, button: item};
      });

      const syncTrigger = () => {
        const selected = options.find((option) => option.source.selected);
        trigger.textContent = selected ? selected.source.textContent : '';
        options.forEach((option) => {
          option.button.setAttribute('aria-selected', String(option.source.selected));
        });
      };
      select.addEventListener('change', syncTrigger);

      const positionPanel = () => {
        const rect = trigger.getBoundingClientRect();
        const viewportWidth = document.documentElement.clientWidth;
        const width = Math.min(rect.width, viewportWidth - 16);
        const left = Math.max(8, Math.min(rect.left, viewportWidth - width - 8));
        const desiredHeight = Math.min(260, options.length * 46 + 12);
        const spaceBelow = window.innerHeight - rect.bottom - 8;
        const openBelow = spaceBelow >= Math.min(desiredHeight, 140);
        const availableHeight = openBelow ? spaceBelow : rect.top - 8;
        const height = Math.min(desiredHeight, Math.max(80, availableHeight));
        panel.style.width = `${width}px`;
        panel.style.left = `${left}px`;
        panel.style.top = `${openBelow ? rect.bottom + 4 : Math.max(8, rect.top - height - 4)}px`;
        panel.style.maxHeight = `${height}px`;
      };

      const openPanel = (focusSelected) => {
        closeAll();
        positionPanel();
        panel.hidden = false;
        trigger.setAttribute('aria-expanded', 'true');
        if (focusSelected) {
          const selected = options.find((option) => option.source.selected);
          const focusTarget = selected ? selected.button : options[0].button;
          if (focusTarget) focusTarget.focus();
        }
      };

      trigger.addEventListener('click', (event) => {
        if (panel.hidden) openPanel(event.detail === 0);
        else closeAll();
      });
      trigger.addEventListener('keydown', (event) => {
        if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
          event.preventDefault();
          openPanel(true);
        }
      });
      panel.addEventListener('keydown', (event) => {
        const optionButtons = options.map((option) => option.button);
        const currentIndex = optionButtons.indexOf(document.activeElement);
        let nextIndex = currentIndex;
        if (event.key === 'ArrowDown') nextIndex = Math.min(currentIndex + 1, optionButtons.length - 1);
        else if (event.key === 'ArrowUp') nextIndex = Math.max(currentIndex - 1, 0);
        else if (event.key === 'Home') nextIndex = 0;
        else if (event.key === 'End') nextIndex = optionButtons.length - 1;
        else if (event.key === 'Escape') {
          closeAll();
          trigger.focus();
          return;
        } else {
          return;
        }
        event.preventDefault();
        optionButtons[nextIndex].focus();
      });

      select.classList.add('custom-select-source');
      select.tabIndex = -1;
      select.setAttribute('aria-hidden', 'true');
      select.insertAdjacentElement('afterend', trigger);
      document.body.appendChild(panel);
      select._customSelectTrigger = trigger;
      instances.push({trigger, panel});
      syncTrigger();
    });
    document.addEventListener('pointerdown', (event) => {
      if (event.target.closest('.custom-select-trigger, .custom-select-panel')) return;
      closeAll();
    });
    window.addEventListener('resize', closeAll);
    window.addEventListener('scroll', (event) => {
      if (instances.some((instance) => instance.panel === event.target)) return;
      closeAll();
    }, true);
  }
  window.addEventListener('load', initializeCustomSelects, {once: true});

  function initializeArabicFormValidation() {
    document.querySelectorAll('form [required]').forEach((field) => {
      const labels = field.labels;
      const label = labels && labels.length ? labels[0] : field.parentElement.querySelector('label');
      if (!label || label.querySelector('.required-marker')) return;
      const marker = document.createElement('span');
      marker.className = 'required-marker';
      marker.setAttribute('aria-hidden', 'true');
      marker.textContent = '*';
      label.appendChild(marker);
    });

    function messageFor(field) {
      const validity = field.validity;
      if (validity.valueMissing) return 'هذا الحقل مطلوب.';
      if (validity.typeMismatch) return 'أدخل قيمة بصيغة صحيحة.';
      if (validity.patternMismatch) return 'تحقق من تنسيق القيمة المدخلة.';
      if (validity.rangeUnderflow) return 'القيمة أقل من الحد المسموح.';
      if (validity.rangeOverflow) return 'القيمة أكبر من الحد المسموح.';
      if (validity.stepMismatch || validity.badInput) return 'أدخل قيمة صحيحة.';
      return 'راجع قيمة هذا الحقل.';
    }

    function updateFieldError(field) {
      const visibleField = field._customSelectTrigger || field;
      let feedback = visibleField.nextElementSibling;
      if (field.checkValidity()) {
        field.classList.remove('is-invalid');
        visibleField.classList.remove('is-invalid');
        visibleField.removeAttribute('aria-invalid');
        if (feedback && feedback.classList.contains('field-error')) feedback.remove();
        return true;
      }

      field.classList.add('is-invalid');
      visibleField.classList.add('is-invalid');
      visibleField.setAttribute('aria-invalid', 'true');
      if (!feedback || !feedback.classList.contains('field-error')) {
        feedback = document.createElement('div');
        feedback.className = 'field-error';
        feedback.setAttribute('role', 'alert');
        visibleField.insertAdjacentElement('afterend', feedback);
      }
      feedback.textContent = messageFor(field);
      return false;
    }

    document.querySelectorAll('form').forEach((form) => {
      form.noValidate = true;
      const fields = Array.from(form.elements).filter((field) => field.willValidate);
      fields.forEach((field) => {
        field.addEventListener('input', () => {
          if (field.classList.contains('is-invalid')) updateFieldError(field);
        });
        field.addEventListener('change', () => {
          if (field.classList.contains('is-invalid')) updateFieldError(field);
        });
      });

      form.addEventListener('submit', (event) => {
        const invalidFields = fields.filter((field) => !updateFieldError(field));
        if (invalidFields.length) {
          event.preventDefault();
          const firstInvalid = invalidFields[0]._customSelectTrigger || invalidFields[0];
          firstInvalid.focus();
          firstInvalid.scrollIntoView({behavior: 'smooth', block: 'center'});
        }
      });
    });
  }
  window.addEventListener('load', initializeArabicFormValidation, {once: true});
</script>
</body>
</html>
"""

# اختيارات الامراض المزمنة
CHRONIC_OPTIONS = [
    "سكري (Diabetes)",
    "ضغط عالي (Hypertension)",
    "أمراض قلبية (Heart disease)",
    "التهاب كبدي (Hepatitis)",
    "سرطان (Cancer)",
    "أخرى (Other)"
]

#الصفحة الرئيسية: تسجيل متبرع + قائمة المتبرعين (مع سبب الأهلية)

@app.route("/", methods=['GET','POST'])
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
                photo_filename = f"{int(datetime.utcnow().timestamp())}_{fname}"

        if errors:
            return redirect_with_validation_errors(errors, 'index')

        if photo_filename:
            photo.save(os.path.join(UPLOAD_FOLDER, photo_filename))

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
        return redirect(url_for('index'))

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
    return render_template_string(BASE_HTML + """
    {% block content %}
    <section class="page-heading donor-page-heading">
      <div>
        <h2>لوحة إدارة المتبرعين</h2>
        <p>نظرة سريعة على بنك الدم وسجّل المتبرعين الجدد من مكان واحد.</p>
      </div>
      <a class="btn btn-primary donor-cta" href="#donor-form"><i class="bi bi-person-plus"></i> تسجيل متبرع</a>
    </section>

    <section class="summary-grid row g-3 mb-4" aria-label="ملخص بنك الدم">
      <div class="col-6 col-lg-3"><div class="card stat-card"><span class="stat-icon"><i class="bi bi-people"></i></span><div><div class="stat-value">{{ donors_info|length }}</div><div class="stat-label">إجمالي المتبرعين</div></div></div></div>
      <div class="col-6 col-lg-3"><div class="card stat-card"><span class="stat-icon"><i class="bi bi-heart-pulse"></i></span><div><div class="stat-value">{{ eligible_count }}</div><div class="stat-label">مؤهلون للتبرع</div></div></div></div>
      <div class="col-6 col-lg-3"><div class="card stat-card"><span class="stat-icon"><i class="bi bi-box-seam"></i></span><div><div class="stat-value">{{ available_units }}</div><div class="stat-label">وحدات متاحة</div></div></div></div>
      <div class="col-6 col-lg-3"><div class="card stat-card"><span class="stat-icon"><i class="bi bi-envelope-paper"></i></span><div><div class="stat-value">{{ pending_requests }}</div><div class="stat-label">طلبات قيد الانتظار</div></div></div></div>
    </section>

    <div class="card section-card" id="donor-form">
      <div class="mb-3">
        <h3 class="section-title">تسجيل متبرع جديد</h3>
        <div class="section-subtitle">أدخل البيانات الأساسية والطبية لتقييم أهلية المتبرع.</div>
      </div>
      <form method="post" enctype="multipart/form-data">
        <div class="row">
          <div class="col-md-6 mb-2">
            <label class="form-label">الاسم الكامل</label>
            <input class="form-control" name="full_name" maxlength="200" required>
          </div>
          <div class="col-md-6 mb-2">
            <label class="form-label">فصيلة الدم</label>
            <select class="form-select blood-group-select ltr-select" dir="ltr" name="blood_group" required>
              <option value="">اختر الفصيلة</option>
              {% for group in blood_groups %}
                <option value="{{ group }}">{{ group }}</option>
              {% endfor %}
            </select>
          </div>
        </div>

        <div class="row">
          <div class="col-md-4 mb-2">
            <label class="form-label">تاريخ الميلاد</label>
            <input class="form-control js-date-picker" type="text" name="date_of_birth" data-max-date="{{ today }}" placeholder="يوم/شهر/سنة" autocomplete="off" required>
          </div>
          <div class="col-md-4 mb-2">
            <label class="form-label">تاريخ آخر تبرع (إن وجد)</label>
            <input class="form-control js-date-picker" type="text" name="last_donation_date" data-max-date="{{ today }}" placeholder="يوم/شهر/سنة" autocomplete="off">
          </div>
          <div class="col-md-2 mb-2">
            <label class="form-label">الوزن (كجم)</label>
            <input class="form-control" type="number" min="1" max="400" step="0.1" name="weight">
          </div>
          <div class="col-md-2 mb-2">
            <label class="form-label">الهيموغلوبين (g/dL)</label>
            <input class="form-control" type="number" min="1" max="30" step="0.1" name="hemoglobin">
          </div>
        </div>

        <div class="row">
          <div class="col-md-4 mb-2">
            <label class="form-label">الهاتف</label>
            <input class="form-control" type="tel" name="phone" maxlength="20" placeholder="رقم الهاتف">
          </div>
          <div class="col-md-8 mb-2">
            <label class="form-label">العنوان</label>
            <input class="form-control" name="address" maxlength="400" placeholder="المدينة/المنطقة/العنوان">
          </div>
        </div>

        <div class="row">
          <div class="col-md-8 mb-2">
            <label class="form-label">الأمراض المزمنة (اختر إن وُجد)</label>
            <div>
              {% for opt in chronic_options %}
                <label class="cond-badge"><input type="checkbox" name="chronic" value="{{ opt }}"> {{ opt }}</label>
              {% endfor %}
            </div>
            <div class="mt-2">
              <input class="form-control" name="chronic_other" maxlength="200" placeholder="أخرى (اذكر)">
            </div>
          </div>
          <div class="col-md-4 mb-2">
            <label class="form-label">صورة المتبرع (اختياري)</label>
            <input class="form-control" type="file" name="photo" accept=".png,.jpg,.jpeg,.webp,.gif">
            <div class="small-muted mt-1">مكان حفظ الصورة: static/uploads/</div>
          </div>
        </div>

        <div class="donor-form-actions">
          <button class="btn btn-primary donor-submit"><i class="bi bi-person-plus"></i> حفظ بيانات المتبرع</button>
        </div>
      </form>
    </div>

    <section class="card section-card">
    <div class="page-heading mb-3">
      <div>
        <h3 class="section-title">قائمة المتبرعين</h3>
        <div class="section-subtitle">ابحث بالاسم أو الهاتف أو فصيلة الدم.</div>
      </div>
      <div class="donor-search-wrap position-relative" role="search">
        <i class="bi bi-search" aria-hidden="true"></i>
        <input type="search" class="form-control donor-search" id="donor-search" placeholder="ابحث بالاسم أو الهاتف أو الفصيلة..." aria-label="البحث في قائمة المتبرعين" aria-controls="donor-table" autocomplete="off">
        <small class="donor-search-count" id="donor-search-count" aria-live="polite"></small>
      </div>
    </div>
    <div class="table-wrap">
    <table class="table table-hover" id="donor-table">
      <thead><tr><th>#</th><th>الاسم</th><th>فصيلة</th><th>الهاتف</th><th>العمر</th><th>آخر تبرع</th><th>أهلية</th><th>أمراض مزمنة</th><th>سبب / ملاحظة</th><th>إجراءات</th></tr></thead>
      <tbody>
      {% for item in donors_info %}
        {% set d = item.donor %}
        <tr class="donor-row" data-search="{{ d.full_name }} {{ d.phone or '' }} {{ d.blood_group or '' }}">
          <td>{{ loop.index }}</td>
          <td>
            <div class="d-flex align-items-center">
            {% if d.photo_filename %}
              <img src="{{ url_for('static', filename='uploads/' ~ d.photo_filename) }}" style="height:48px; width:48px; object-fit:cover; border-radius:6px; margin-left:8px;">
            {% else %}
              <i class="bi bi-person-circle" style="font-size:28px; margin-left:8px;"></i>
            {% endif %}
            <div><div class="fw-semibold">{{ d.full_name }}</div><div class="small-muted">مسجل: {{ d.created_at.date() }}</div></div>
            </div>
          </td>
          <td>{{ d.blood_group or '-' }}</td>
          <td>{{ d.phone or '-' }}</td>
          <td>{{ item.age or '-' }}</td>
          <td>{{ d.last_donation_date or '-' }}</td>
          <td>
            {% if item.eligible %}
              <span class="text-success">مؤهّل</span>
            {% else %}
              <span class="text-danger">غير مؤهّل</span>
            {% endif %}
          </td>
          <td>
            {% if item.chronic %}
              {% for c in item.chronic %}
                <span class="badge bg-warning text-dark">{{ c }}</span>
              {% endfor %}
            {% else %}
              -
            {% endif %}
          </td>
          <td style="max-width:300px;white-space:normal;">{{ item.reason }}</td>
          <td>
            <a class="btn btn-sm btn-success" href="{{ url_for('create_donation', donor_id=d.id) }}"><i class="bi bi-bandaid-fill"></i> تسجيل تبرع</a>
            <a class="btn btn-sm btn-info" href="{{ url_for('view_donor', donor_id=d.id) }}"><i class="bi bi-eye"></i> عرض</a>
          </td>
        </tr>
      {% endfor %}
        <tr id="donor-empty" {% if donors_info %}hidden{% endif %}><td colspan="10" class="text-center text-secondary py-4">لا يوجد متبرعون مطابقون للبحث.</td></tr>
      </tbody>
    </table>
    </div>
    </section>
    <script>
      const donorSearch = document.getElementById('donor-search');
      const donorRows = Array.from(document.querySelectorAll('.donor-row'));
      const donorEmpty = document.getElementById('donor-empty');
      const donorSearchCount = document.getElementById('donor-search-count');
      donorSearch.addEventListener('input', () => {
        const query = donorSearch.value.trim().toLocaleLowerCase();
        let visibleCount = 0;
        donorRows.forEach((row) => {
          const matches = row.dataset.search.toLocaleLowerCase().includes(query);
          row.hidden = !matches;
          if (matches) visibleCount += 1;
        });
        donorEmpty.hidden = visibleCount > 0;
        donorSearchCount.textContent = `عدد النتائج: ${visibleCount}`;
      });
      donorSearch.dispatchEvent(new Event('input'));
    </script>
    {% endblock %}
    """, donors_info=donors_info, chronic_options=CHRONIC_OPTIONS,
         eligible_count=eligible_count, available_units=available_units,
         pending_requests=pending_requests, blood_groups=BLOOD_GROUPS,
         today=date.today().isoformat())

# يعرض تفاصيل المتبرع وسجل التبرعات
@app.route("/donor/<int:donor_id>")
def view_donor(donor_id):
    d = Donor.query.get_or_404(donor_id)
    chronic = json.loads(d.chronic_conditions) if d.chronic_conditions else []
    return render_template_string(BASE_HTML + """
    {% block content %}
      <div class="row donor-profile">
        <div class="col-md-8 donor-profile-details">
          <h4>تفاصيل المتبرع</h4>
          <dl class="row">
            <dt class="col-sm-3">الاسم</dt><dd class="col-sm-9">{{ d.full_name }}</dd>
            <dt class="col-sm-3">الهاتف</dt><dd class="col-sm-9">{{ d.phone or '-' }}</dd>
            <dt class="col-sm-3">العنوان</dt><dd class="col-sm-9">{{ d.address or '-' }}</dd>
            <dt class="col-sm-3">فصيلة الدم</dt><dd class="col-sm-9">{{ d.blood_group or '-' }}</dd>
            <dt class="col-sm-3">تاريخ الميلاد</dt><dd class="col-sm-9">{{ d.date_of_birth or '-' }}</dd>
            <dt class="col-sm-3">آخر تبرع</dt><dd class="col-sm-9">{{ d.last_donation_date or '-' }}</dd>
            <dt class="col-sm-3">وزن</dt><dd class="col-sm-9">{{ d.weight or '-' }}</dd>
            <dt class="col-sm-3">Hb</dt><dd class="col-sm-9">{{ d.hemoglobin or '-' }}</dd>
            <dt class="col-sm-3">أمراض مزمنة</dt>
            <dd class="col-sm-9">
              {% if chronic %}
                {% for c in chronic %}<span class="badge bg-warning text-dark">{{ c }}</span> {% endfor %}
              {% else %}-{% endif %}
            </dd>
          </dl>
        </div>
        <div class="col-md-4 text-center">
          {% if d.photo_filename %}
            <img src="{{ url_for('static', filename='uploads/' ~ d.photo_filename) }}" style="max-width:100%; border-radius:6px;">
          {% else %}
            <i class="bi bi-person-circle" style="font-size:120px;"></i>
          {% endif %}
        </div>
      </div>

      <h5 class="mt-4">سجل التبرعات</h5>
      <div class="table-wrap">
      <table class="table">
        <thead><tr><th>#</th><th>تاريخ</th><th>الوقت</th><th>حجم (ml)</th><th>حالة</th><th>إجراءات</th></tr></thead>
        <tbody>
        {% for t in d.donations %}
          <tr>
            <td>{{ loop.index }}</td>
            <td>{{ t.donation_date }}</td>
            <td>{{ t.donation_time.strftime('%Y-%m-%d %H:%M:%S') if t.donation_time else '-' }}</td>
            <td>{{ t.volume_ml or '-' }}</td>
            <td>{{ t.status }}</td>
            <td>
              <a class="btn btn-sm btn-primary" href="{{ url_for('lab_test', donation_id=t.id) }}">إدخال نتائج المعمل</a>
            </td>
          </tr>
        {% endfor %}
        </tbody>
      </table>
      </div>
    {% endblock %}
    """, d=d, chronic=chronic)

# تسجيل تبرع جديد
@app.route("/donation/create/<int:donor_id>", methods=['GET','POST'])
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
            return redirect_with_validation_errors(errors, 'create_donation', donor_id=donor.id)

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
            return redirect(url_for('view_donor', donor_id=donor.id))

        # منع التبرع مرتين في نفس اليوم لنفس المتبرع
        existing_same_day = Donation.query.filter_by(donor_id=donor.id, donation_date=donation_date).first()
        if existing_same_day:
            flash("لا يمكن تسجيل أكثر من تبرع واحد في نفس اليوم للمتبرع نفسه.", "danger")
            return redirect(url_for('view_donor', donor_id=donor.id))

        # مراجعة آخر تبرع للتأكد من مرور 56 يوم
        if donor.last_donation_date:
            days_since = (donation_date - donor.last_donation_date).days
            if days_since < 56:
                flash(f"المتبرع تبرع قبل {days_since} يومًا — يجب أن يمر 56 يومًا على الأقل بين التبرعات.", "danger")
                return redirect(url_for('view_donor', donor_id=donor.id))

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
            return redirect(url_for('view_donor', donor_id=donor.id))

        flash("تم تسجيل التبرع. انتقل لإدخال نتائج المعمل.", "success")
        return redirect(url_for('lab_test', donation_id=donation.id))

    # بعرض الفورم
    return render_template_string(BASE_HTML + """
    {% block content %}
      <h4>تسجيل تبرع لـ {{ donor.full_name }}</h4>
      <form method="post">
        <div class="row">
          <div class="col-md-4 mb-2">
            <label>تاريخ التبرع</label>
            <input class="form-control js-date-picker" type="text" name="donation_date" value="{{ today }}" data-max-date="{{ today }}" placeholder="يوم/شهر/سنة" autocomplete="off" required>
          </div>
          <div class="col-md-4 mb-2">
            <label>وقت التبرع (HH:MM)</label>
            <input class="form-control" type="time" name="donation_time" value="{{ now_time }}">
          </div>
          <div class="col-md-4 mb-2">
            <label>حجم بالمليلتر</label>
            <input class="form-control" name="volume_ml" type="number" min="1" max="1000" step="1" required>
          </div>
        </div>
        <div class="row">
          <div class="col-md-4 mb-2">
            <label>Sample ID (اختياري)</label>
            <input class="form-control" name="sample_id" maxlength="120">
          </div>
        </div>

        <button class="btn btn-success mt-2">تسجيل التبرع</button>
      </form>
    {% endblock %}
    """, donor=donor, today=date.today().isoformat(), now_time=datetime.utcnow().strftime('%H:%M'))

# إدخال نتائج معمل للتبرع
@app.route("/lab/<int:donation_id>", methods=['GET','POST'])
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
            return redirect_with_validation_errors(errors, 'lab_test', donation_id=donation.id)

        results = {'HBV': hbv, 'HCV': hcv, 'HIV': hiv, 'Syphilis': syph}
        donation.test_results = json.dumps(results)
        donation.status = 'tested'
        donation.notes = notes

        # لو في نتيجة موجبة، رفض التبرع
        if any(v.lower() == 'positive' for v in results.values()):
            donation.status = 'rejected'
            db.session.commit()
            flash("الفحوصات أظهرت نتيجة موجبة → تم رفض التبرع.", "danger")
            return redirect(url_for('view_donor', donor_id=donor.id))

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
        return redirect(url_for('inventory'))

    return render_template_string(BASE_HTML + """
    {% block content %}
      <h4>إدخال نتائج معمل لتبرع رقم {{ donation.id }} - المتبرع: {{ donor.full_name }}</h4>
      <form method="post">
        <div class="row">
          <div class="col-md-4 mb-2">
            <label>فصيلة الدم (يمكن تغييرها)</label>
            <select class="form-select blood-group-select ltr-select" dir="ltr" name="blood_group" required>
              <option value="">اختر الفصيلة</option>
              {% for group in blood_groups %}
                <option value="{{ group }}" {% if group == donor.blood_group %}selected{% endif %}>{{ group }}</option>
              {% endfor %}
            </select>
          </div>
          <div class="col-md-4 mb-2">
            <label>نوع المنتج</label>
            <select class="form-select product-type-select ltr-select" dir="ltr" name="product_type" required>
              <option value="">اختر نوع المنتج</option>
              {% for product in product_types %}
                <option value="{{ product }}">{{ product }}</option>
              {% endfor %}
            </select>
          </div>
          <div class="col-md-4 mb-2">
            <label>ملاحظات</label>
            <input class="form-control" name="notes" maxlength="1000">
          </div>
        </div>

        <h6 class="mt-3">نتائج الفحوصات</h6>
        <div class="row">
          <div class="col-md-3"><label>HBV</label><select class="form-select ltr-select" dir="ltr" name="hbv" required>{% for outcome in test_outcomes %}<option value="{{ outcome }}">{{ outcome }}</option>{% endfor %}</select></div>
          <div class="col-md-3"><label>HCV</label><select class="form-select ltr-select" dir="ltr" name="hcv" required>{% for outcome in test_outcomes %}<option value="{{ outcome }}">{{ outcome }}</option>{% endfor %}</select></div>
          <div class="col-md-3"><label>HIV</label><select class="form-select ltr-select" dir="ltr" name="hiv" required>{% for outcome in test_outcomes %}<option value="{{ outcome }}">{{ outcome }}</option>{% endfor %}</select></div>
          <div class="col-md-3"><label>Syphilis</label><select class="form-select ltr-select" dir="ltr" name="syph" required>{% for outcome in test_outcomes %}<option value="{{ outcome }}">{{ outcome }}</option>{% endfor %}</select></div>
        </div>

        <button class="btn btn-primary mt-3">حفظ نتائج وإنشاء وحدة (إن كانت سلبية)</button>
      </form>
    {% endblock %}
    """, donation=donation, donor=donor, blood_groups=BLOOD_GROUPS,
         product_types=PRODUCT_TYPES, test_outcomes=TEST_OUTCOMES)

# عرض المخزون
@app.route("/inventory")
def inventory():
    units = BloodUnit.query.order_by(BloodUnit.expiry_date.asc()).all()
    return render_template_string(BASE_HTML + """
    {% block content %}
      <h4>المخزون (Blood Units)</h4>
      <div class="table-wrap">
      <table class="table table-bordered">
        <thead><tr><th>#</th><th>كود</th><th>فصيلة</th><th>نوع</th><th>تاريخ السحب</th><th>انتهاء الصلاحية</th><th>حالة</th><th>إجراءات</th></tr></thead>
        <tbody>
        {% for u in units %}
          <tr>
            <td>{{ loop.index }}</td>
            <td>{{ u.unit_code }}</td>
            <td>{{ u.blood_group }}</td>
            <td>{{ u.product_type }}</td>
            <td>{{ u.collection_date }}</td>
            <td>{{ u.expiry_date }}</td>
            <td>{{ u.status }}</td>
            <td>
              {% if u.status == 'available' %}
                <a class="btn btn-sm btn-success" href="{{ url_for('reserve_unit', unit_id=u.id) }}">حجز</a>
              {% else %}
                -
              {% endif %}
            </td>
          </tr>
        {% endfor %}
        </tbody>
      </table>
      </div>
    {% endblock %}
    """, units=units)

# حجز وحدة دم
@app.route("/unit/reserve/<int:unit_id>")
def reserve_unit(unit_id):
    unit = BloodUnit.query.get_or_404(unit_id)
    if unit.status != 'available':
        flash("الوحدة غير متاحة للحجز", "danger")
        return redirect(url_for('inventory'))
    unit.status = 'reserved'
    db.session.commit()
    flash("تم حجز الوحدة", "success")
    return redirect(url_for('inventory'))

# قائمة طلبات الدم + إنشاء طلب جديد
@app.route("/requests", methods=['GET','POST'])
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
            return redirect_with_validation_errors(errors, 'requests_list')

        req = BloodRequest(requester_name=requester, required_blood_group=required_blood_group,
                           product_type=product_type, quantity=quantity, urgency=urgency)
        db.session.add(req)
        db.session.commit()
        flash("تم إنشاء الطلب. يمكنك الآن محاولة تلبية الطلب.", "success")
        return redirect(url_for('requests_list'))

    reqs = BloodRequest.query.order_by(BloodRequest.created_at.desc()).all()
    return render_template_string(BASE_HTML + """
    {% block content %}
      <h4>إنشاء طلب دم</h4>
      <form method="post" class="request-form mb-3">
        <div class="row">
          <div class="col-md-4">
            <label>اسم الجهة / المستشفى</label>
            <input class="form-control" name="requester_name" maxlength="200" required>
          </div>
          <div class="col-md-3">
            <label>فصيلة الدم المطلوبة</label>
            <select class="form-select blood-group-select ltr-select" dir="ltr" name="required_blood_group" required>
              <option value="">اختر الفصيلة</option>
              {% for group in blood_groups %}
                <option value="{{ group }}">{{ group }}</option>
              {% endfor %}
            </select>
          </div>
          <div class="col-md-2">
            <label>الكمية</label>
            <input class="form-control" name="quantity" type="number" min="1" max="1000" step="1" value="1" required>
          </div>
          <div class="col-md-3">
            <label>الهدف (نوع المنتج)</label>
            <select class="form-select product-type-select ltr-select" dir="ltr" name="product_type" required>
              {% for product in product_types %}
                <option value="{{ product }}">{{ product }}</option>
              {% endfor %}
            </select>
          </div>
        </div>
        <button class="btn btn-primary mt-2">إرسال الطلب</button>
      </form>

      <h5>قائمة الطلبات</h5>
      <div class="table-wrap">
      <table class="table">
        <thead><tr><th>#</th><th>الجهة</th><th>فصيلة</th><th>كمية</th><th>الحالة</th><th>إجراءات</th></tr></thead>
        <tbody>
        {% for r in reqs %}
          <tr>
            <td>{{ loop.index }}</td>
            <td>{{ r.requester_name }}</td>
            <td>{{ r.required_blood_group }}</td>
            <td>{{ r.quantity }}</td>
            <td>{{ r.status }}</td>
            <td>
              <a class="btn btn-sm btn-success" href="{{ url_for('fulfill_request', request_id=r.id) }}">مطابقة و تلبية</a>
            </td>
          </tr>
        {% endfor %}
        </tbody>
      </table>
      </div>
    {% endblock %}
    """, reqs=reqs, blood_groups=BLOOD_GROUPS, product_types=PRODUCT_TYPES)

@app.route("/requests/fulfill/<int:request_id>", methods=['GET','POST'])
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
            return redirect(url_for('requests_list'))
        unit_codes = []
        for u in chosen:
            u.status = 'issued'
            unit_codes.append(u.unit_code)
        req.fulfilled_units = json.dumps(unit_codes)
        req.status = 'fulfilled' if len(unit_codes) >= req.quantity else 'partially_fulfilled'
        db.session.commit()
        flash(f"تم إصدار {len(unit_codes)} وحدة. (Codes: {', '.join(unit_codes)})", "success")
        return redirect(url_for('requests_list'))
    comps = get_compatible_units(req.required_blood_group, req.product_type)
    return render_template_string(BASE_HTML + """
    {% block content %}
      <h4>مطابقة طلب رقم {{ req.id }} - {{ req.requester_name }}</h4>
      <p>فصيلة مطلوبة: <strong>{{ req.required_blood_group }}</strong> | كمية: {{ req.quantity }} | نوع: {{ req.product_type }}</p>
      <h5>الوحدات المتاحة المتوافقة</h5>
      {% if comps %}
        <div class="table-wrap">
        <table class="table">
          <thead><tr><th>#</th><th>كود</th><th>فصيلة</th><th>الانتهاء</th><th>حالة</th></tr></thead>
          <tbody>
          {% for u in comps %}
            <tr>
              <td>{{ loop.index }}</td>
              <td>{{ u.unit_code }}</td>
              <td>{{ u.blood_group }}</td>
              <td>{{ u.expiry_date }}</td>
              <td>{{ u.status }}</td>
            </tr>
          {% endfor %}
          </tbody>
        </table>
        </div>
        <form method="post">
          <button class="btn btn-success">مطابقة تلقائية وإصدار</button>
        </form>
      {% else %}
        <div class="alert alert-warning">لا توجد وحدات متاحة الآن.</div>
      {% endif %}
    {% endblock %}
    """, req=req, comps=comps)

# سجل التبرعات
@app.route("/donations")
def donation_list():
    donations = Donation.query.order_by(Donation.created_at.desc()).all()
    return render_template_string(BASE_HTML + """
    {% block content %}
      <h4>سجل التبرعات</h4>
      <div class="table-wrap">
      <table class="table">
        <thead><tr><th>#</th><th>المتبرع</th><th>تاريخ</th><th>الوقت</th><th>حجم</th><th>حالة</th><th>وحدة</th></tr></thead>
        <tbody>
        {% for t in donations %}
          <tr>
            <td>{{ loop.index }}</td>
            <td>{{ t.donor.full_name }}</td>
            <td>{{ t.donation_date }}</td>
            <td>{{ t.donation_time.strftime('%Y-%m-%d %H:%M:%S') if t.donation_time else '-' }}</td>
            <td>{{ t.volume_ml or '-' }}</td>
            <td>{{ t.status }}</td>
            <td>{{ t.blood_unit.unit_code if t.blood_unit else '-' }}</td>
          </tr>
        {% endfor %}
        </tbody>
      </table>
      </div>
    {% endblock %}
    """, donations=donations)

# تشغيل التطبيق
if __name__ == "__main__":
    app.run(debug=True)
