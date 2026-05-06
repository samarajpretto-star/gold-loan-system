from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Borrower, LoanApplication, Loan, Payment
from los import calculate_gold_value, make_credit_decision, get_gold_price_per_gram
from lms import calculate_emi, record_payment_entry, amortisation_schedule
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-me")
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///goldloan.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

with app.app_context():
    db.create_all()

# ── Template filter: format Indian Rupees ─────────────────────────────────
@app.template_filter('inr')
def inr_filter(value):
    try:
        return f"₹{float(value):,.0f}"
    except (TypeError, ValueError):
        return "₹0"

@app.template_filter('pct')
def pct_filter(value):
    try:
        return f"{float(value)*100:.1f}%"
    except (TypeError, ValueError):
        return "0%"

@app.context_processor
def inject_gold_price():
    """Makes gold_price available in every template (used by navbar)."""
    try:
        price = get_gold_price_per_gram()
        return {"gold_price": f"{price:,.0f}"}
    except Exception:
        return {"gold_price": "—"}

# ══════════════════════════════════════════════════════════════════
# DASHBOARD
# ══════════════════════════════════════════════════════════════════

@app.route('/')
def dashboard():
    total_apps      = LoanApplication.query.count()
    active_loans    = Loan.query.filter_by(status='active').count()
    closed_loans    = Loan.query.filter_by(status='closed').count()
    total_disbursed = db.session.query(db.func.sum(Loan.loan_amount)).scalar() or 0
    total_outstanding = db.session.query(db.func.sum(Loan.outstanding)).filter(Loan.status == 'active').scalar() or 0
    recent_apps     = LoanApplication.query.order_by(LoanApplication.created_at.desc()).limit(6).all()
    active_loan_list = Loan.query.filter_by(status='active').order_by(Loan.disbursed_at.desc()).limit(6).all()
    return render_template('dashboard.html',
        total_apps=total_apps,
        active_loans=active_loans,
        closed_loans=closed_loans,
        total_disbursed=total_disbursed,
        total_outstanding=total_outstanding,
        recent_apps=recent_apps,
        active_loan_list=active_loan_list,
    )

# ══════════════════════════════════════════════════════════════════
# LOS — Loan Origination System
# ══════════════════════════════════════════════════════════════════

@app.route('/los')
def los_home():
    applications = LoanApplication.query.order_by(LoanApplication.created_at.desc()).all()
    return render_template('los/los_home.html', applications=applications)

@app.route('/los/new', methods=['GET', 'POST'])
def new_application():
    if request.method == 'POST':
        borrower = Borrower(
            name    = request.form['name'].strip(),
            phone   = request.form['phone'].strip(),
            address = request.form['address'].strip(),
        )
        db.session.add(borrower)
        db.session.flush()
        application = LoanApplication(
            borrower_id    = borrower.id,
            loan_purpose   = request.form['loan_purpose'].strip(),
            loan_requested = float(request.form['loan_requested']),
            status         = 'draft',
        )
        db.session.add(application)
        db.session.commit()
        flash(f'Application #{application.id} created for {borrower.name}', 'success')
        return redirect(url_for('kyc', application_id=application.id))
    return render_template('los/new_application.html')

@app.route('/los/kyc/<int:application_id>', methods=['GET', 'POST'])
def kyc(application_id):
    app_obj = LoanApplication.query.get_or_404(application_id)
    if request.method == 'POST':
        app_obj.borrower.aadhaar = request.form['aadhaar'].strip()
        app_obj.borrower.pan     = request.form['pan'].strip().upper()
        app_obj.status           = 'kyc_done'
        db.session.commit()
        flash('KYC details saved successfully', 'success')
        return redirect(url_for('valuation', application_id=application_id))
    return render_template('los/kyc.html', application=app_obj)

@app.route('/los/valuation/<int:application_id>', methods=['GET', 'POST'])
def valuation(application_id):
    app_obj    = LoanApplication.query.get_or_404(application_id)
    gold_price = get_gold_price_per_gram()
    if request.method == 'POST':
        weight  = float(request.form['weight'])
        purity  = int(request.form['purity'])
        value   = calculate_gold_value(weight, purity, gold_price)
        app_obj.gold_weight_grams = weight
        app_obj.gold_purity       = purity
        app_obj.gold_value        = value
        app_obj.status            = 'valued'
        db.session.commit()
        flash(f'Gold valued at {value:,.0f} (weight: {weight}g, purity: {purity}K)', 'success')
        return redirect(url_for('decision', application_id=application_id))
    return render_template('los/valuation.html', application=app_obj, gold_price=gold_price)

@app.route('/los/decision/<int:application_id>', methods=['GET', 'POST'])
def decision(application_id):
    app_obj = LoanApplication.query.get_or_404(application_id)
    result  = make_credit_decision(app_obj)
    if request.method == 'POST':
        choice = request.form['decision']
        app_obj.status = 'approved' if choice == 'approve' else 'declined'
        db.session.commit()
        if app_obj.status == 'approved':
            flash('Application approved! Proceed to disbursement.', 'success')
            return redirect(url_for('disbursement', application_id=application_id))
        flash('Application declined.', 'warning')
        return redirect(url_for('los_home'))
    return render_template('los/decision.html', application=app_obj, result=result)

@app.route('/los/disburse/<int:application_id>', methods=['GET', 'POST'])
def disbursement(application_id):
    app_obj  = LoanApplication.query.get_or_404(application_id)
    max_loan = round(app_obj.gold_value * 0.75) if app_obj.gold_value else 0
    if request.method == 'POST':
        loan_amount   = float(request.form['loan_amount'])
        interest_rate = float(request.form['interest_rate']) / 100
        tenure_months = int(request.form['tenure_months'])
        loan = Loan(
            application_id = app_obj.id,
            loan_amount    = loan_amount,
            interest_rate  = interest_rate,
            tenure_months  = tenure_months,
            sanctioned_ltv = 0.75,
            disbursed_at   = datetime.utcnow(),
            outstanding    = loan_amount,
            status         = 'active',
        )
        app_obj.status = 'disbursed'
        db.session.add(loan)
        db.session.commit()
        flash(f'Loan of ₹{loan_amount:,.0f} disbursed successfully! Loan ID: GL{loan.id:04d}', 'success')
        return redirect(url_for('loan_account', loan_id=loan.id))
    return render_template('los/disbursement.html', application=app_obj, max_loan=max_loan)

# ══════════════════════════════════════════════════════════════════
# LMS — Loan Management System
# ══════════════════════════════════════════════════════════════════

@app.route('/lms')
def lms_home():
    loans = Loan.query.order_by(Loan.disbursed_at.desc()).all()
    return render_template('lms/lms_home.html', loans=loans)

@app.route('/lms/loan/<int:loan_id>')
def loan_account(loan_id):
    loan     = Loan.query.get_or_404(loan_id)
    emi      = calculate_emi(loan.loan_amount, loan.interest_rate, loan.tenure_months)
    schedule = amortisation_schedule(loan.loan_amount, loan.interest_rate, loan.tenure_months)
    payments = Payment.query.filter_by(loan_id=loan_id).order_by(Payment.paid_at.desc()).all()
    return render_template('lms/loan_account.html', loan=loan, emi=emi, schedule=schedule, payments=payments)

@app.route('/lms/payment/<int:loan_id>', methods=['GET', 'POST'])
def record_payment(loan_id):
    loan = Loan.query.get_or_404(loan_id)
    emi  = calculate_emi(loan.loan_amount, loan.interest_rate, loan.tenure_months)
    if request.method == 'POST':
        amount = float(request.form['amount'])
        ptype  = request.form['payment_type']
        notes  = request.form.get('notes', '')
        record_payment_entry(loan, amount, ptype, notes)
        db.session.commit()
        flash(f'Payment of ₹{amount:,.0f} recorded successfully!', 'success')
        return redirect(url_for('loan_account', loan_id=loan_id))
    return render_template('lms/record_payment.html', loan=loan, emi=emi)

@app.route('/lms/ltv')
def ltv_monitor():
    gold_price   = get_gold_price_per_gram()
    loans        = Loan.query.filter_by(status='active').all()
    breach_data  = []
    for loan in loans:
        app_obj    = loan.application
        gold_value = calculate_gold_value(
            app_obj.gold_weight_grams or 0,
            app_obj.gold_purity or 22,
            gold_price
        )
        current_ltv = loan.outstanding / gold_value if gold_value else 0
        breach_data.append({
            'loan':        loan,
            'gold_value':  gold_value,
            'current_ltv': current_ltv,
            'breach':      current_ltv > loan.sanctioned_ltv,
            'shortfall':   max(0, loan.outstanding - gold_value * loan.sanctioned_ltv),
        })
    breaches = sum(1 for b in breach_data if b['breach'])
    return render_template('lms/ltv_monitor.html',
        breach_data=breach_data,
        gold_price=gold_price,
        breaches=breaches,
    )

@app.route('/lms/close/<int:loan_id>', methods=['POST'])
def close_loan(loan_id):
    loan = Loan.query.get_or_404(loan_id)
    if loan.outstanding > 0:
        record_payment_entry(loan, loan.outstanding, 'closure', 'Full closure payment')
    loan.status      = 'closed'
    loan.outstanding = 0
    db.session.commit()
    flash(f'Loan GL{loan_id:04d} closed. NOC issued. Gold released to borrower.', 'success')
    return redirect(url_for('lms_home'))

if __name__ == '__main__':
    print("\n  Gold Loan LOS + LMS System")
    print("  Open your browser at: http://localhost:5000\n")
    app.run(debug=True)
