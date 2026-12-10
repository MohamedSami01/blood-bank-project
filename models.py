from datetime import date, datetime

from extensions import db


class Donor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(50))
    address = db.Column(db.String(400))
    blood_group = db.Column(db.String(10))
    date_of_birth = db.Column(db.Date)
    last_donation_date = db.Column(db.Date)
    weight = db.Column(db.Float)
    hemoglobin = db.Column(db.Float)
    chronic_conditions = db.Column(db.Text)
    photo_filename = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    donations = db.relationship('Donation', backref='donor', lazy=True)


class Donation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('donor.id'), nullable=False)
    donation_date = db.Column(db.Date, default=date.today)
    donation_time = db.Column(db.DateTime, default=datetime.utcnow)
    volume_ml = db.Column(db.Integer)
    sample_id = db.Column(db.String(120))
    status = db.Column(db.String(50), default='collected')
    notes = db.Column(db.Text)
    test_results = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    blood_unit = db.relationship('BloodUnit', backref='donation', uselist=False)


class BloodUnit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    unit_code = db.Column(db.String(120), unique=True, nullable=False)
    donation_id = db.Column(db.Integer, db.ForeignKey('donation.id'), nullable=False)
    blood_group = db.Column(db.String(10), nullable=False)
    product_type = db.Column(db.String(50), default='Whole')
    collection_date = db.Column(db.Date, default=date.today)
    expiry_date = db.Column(db.Date)
    status = db.Column(db.String(50), default='available')
    test_results = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class BloodRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    requester_name = db.Column(db.String(200))
    required_blood_group = db.Column(db.String(10))
    product_type = db.Column(db.String(50), default='Whole')
    quantity = db.Column(db.Integer, default=1)
    urgency = db.Column(db.String(50), default='normal')
    status = db.Column(db.String(50), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    fulfilled_units = db.Column(db.Text)
