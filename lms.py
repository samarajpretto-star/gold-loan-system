from models import Payment, db
from datetime import datetime
import uuid

def calculate_emi(principal, annual_rate, tenure_months):
    r = annual_rate / 12
    if r == 0 or tenure_months == 0:
        return round(principal / max(tenure_months, 1), 2)
    emi = principal * r * (1 + r)**tenure_months / ((1 + r)**tenure_months - 1)
    return round(emi, 2)

def amortisation_schedule(principal, annual_rate, tenure_months):
    emi       = calculate_emi(principal, annual_rate, tenure_months)
    r         = annual_rate / 12
    balance   = principal
    schedule  = []
    for month in range(1, tenure_months + 1):
        interest  = round(balance * r, 2)
        principal_part = round(emi - interest, 2)
        balance   = max(round(balance - principal_part, 2), 0)
        schedule.append({
            "month":     month,
            "emi":       emi,
            "principal": principal_part,
            "interest":  interest,
            "balance":   balance,
        })
    return schedule

def record_payment_entry(loan, amount, payment_type, notes=""):
    receipt = f"GL{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:4].upper()}"
    payment = Payment(
        loan_id      = loan.id,
        amount       = amount,
        payment_type = payment_type,
        receipt_no   = receipt,
        notes        = notes,
    )
    loan.outstanding = max(0, round(loan.outstanding - amount, 2))
    db.session.add(payment)
    return payment
