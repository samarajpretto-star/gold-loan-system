from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Borrower(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    name         = db.Column(db.String(100), nullable=False)
    phone        = db.Column(db.String(15),  nullable=False)
    aadhaar      = db.Column(db.String(12))
    pan          = db.Column(db.String(10))
    address      = db.Column(db.Text)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    applications = db.relationship('LoanApplication', backref='borrower', lazy=True)

class LoanApplication(db.Model):
    id                = db.Column(db.Integer, primary_key=True)
    borrower_id       = db.Column(db.Integer, db.ForeignKey('borrower.id'), nullable=False)
    gold_weight_grams = db.Column(db.Float)
    gold_purity       = db.Column(db.Integer)
    gold_value        = db.Column(db.Float)
    loan_requested    = db.Column(db.Float)
    loan_purpose      = db.Column(db.String(100))
    status            = db.Column(db.String(30), default='draft')
    created_at        = db.Column(db.DateTime, default=datetime.utcnow)
    loan              = db.relationship('Loan', backref='application', uselist=False)

class Loan(db.Model):
    id             = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('loan_application.id'), nullable=False)
    loan_amount    = db.Column(db.Float, nullable=False)
    interest_rate  = db.Column(db.Float, default=0.12)
    tenure_months  = db.Column(db.Integer, default=12)
    sanctioned_ltv = db.Column(db.Float, default=0.75)
    disbursed_at   = db.Column(db.DateTime)
    status         = db.Column(db.String(20), default='active')
    outstanding    = db.Column(db.Float)
    payments       = db.relationship('Payment', backref='loan', lazy=True)

class Payment(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    loan_id      = db.Column(db.Integer, db.ForeignKey('loan.id'), nullable=False)
    amount       = db.Column(db.Float, nullable=False)
    payment_type = db.Column(db.String(20))
    paid_at      = db.Column(db.DateTime, default=datetime.utcnow)
    receipt_no   = db.Column(db.String(30))
    notes        = db.Column(db.Text)
