import requests, os
from dotenv import load_dotenv
load_dotenv()

FALLBACK_GOLD_PRICE = 7200.0  # INR per gram 24K — update periodically

def get_gold_price_per_gram():
    key = os.getenv("GOLD_API_KEY", "")
    if not key or key == "your_metals_api_key_here":
        return FALLBACK_GOLD_PRICE
    try:
        url  = f"https://metals-api.com/api/latest?access_key={key}&base=INR&symbols=XAU"
        data = requests.get(url, timeout=10).json()
        return round(1 / data["rates"]["XAU"] / 31.1035, 2)
    except Exception:
        return FALLBACK_GOLD_PRICE

def calculate_gold_value(weight_grams, karat, price_per_gram=None):
    if not weight_grams or not karat:
        return 0
    if price_per_gram is None:
        price_per_gram = get_gold_price_per_gram()
    return round(weight_grams * (karat / 24.0) * price_per_gram, 2)

def make_credit_decision(application):
    if not application.gold_value or not application.loan_requested:
        return {"decision": "incomplete", "reason": "Gold not valued yet", "current_ltv": 0, "max_loan": 0}
    ltv     = application.loan_requested / application.gold_value
    max_ltv = 0.75
    max_loan = round(application.gold_value * max_ltv)
    if ltv > max_ltv:
        return {
            "decision":    "refer",
            "reason":      f"Requested LTV {ltv*100:.1f}% exceeds policy limit of {max_ltv*100:.0f}%",
            "current_ltv": ltv,
            "max_loan":    max_loan,
        }
    return {
        "decision":    "approve",
        "reason":      f"LTV {ltv*100:.1f}% is within the {max_ltv*100:.0f}% policy limit",
        "current_ltv": ltv,
        "max_loan":    max_loan,
    }
