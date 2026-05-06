# Gold Loan LOS + LMS System

A complete web-based **Loan Origination System (LOS)** and **Loan Management System (LMS)** for gold loans, built with Python + Flask.

---

## What's inside

### LOS — Loan Origination System
| Step | What happens |
|------|-------------|
| 1. New Application | Capture borrower name, phone, address, loan purpose |
| 2. KYC | Enter Aadhaar and PAN details |
| 3. Gold Valuation | Enter gold weight and purity → auto-calculates value using live MCX price |
| 4. Credit Decision | System recommends approve/decline based on 75% LTV policy |
| 5. Disbursement | Set final loan amount, interest rate, tenure → create loan account |

### LMS — Loan Management System
| Feature | What happens |
|---------|-------------|
| Loan Account | View full loan details, EMI schedule, payment history |
| Record Payment | Record EMI, prepayment, or closure payments |
| LTV Monitor | Daily LTV breach detection using live gold prices |
| Loan Closure | Close loan, release gold, issue NOC |

---

## Project structure

```
gold-loan-system/
├── app.py                    ← Main Flask app (all routes)
├── models.py                 ← Database tables (Borrower, Loan, Payment)
├── los.py                    ← LOS business logic (gold valuation, credit decision)
├── lms.py                    ← LMS business logic (EMI calc, payment recording)
├── requirements.txt          ← Python dependencies
├── .env.example              ← Template for API keys → rename to .env
├── .gitignore
├── static/
│   └── style.css             ← Custom styles
└── templates/
    ├── base.html             ← Shared layout + navbar
    ├── dashboard.html        ← Home dashboard
    ├── los/
    │   ├── los_home.html
    │   ├── new_application.html
    │   ├── kyc.html
    │   ├── valuation.html
    │   ├── decision.html
    │   └── disbursement.html
    └── lms/
        ├── lms_home.html
        ├── loan_account.html
        ├── record_payment.html
        └── ltv_monitor.html
```

---

## Setup (one time only)

### 1. Install Python
Download from **python.org/downloads** (version 3.10 or later).
During installation, tick **"Add Python to PATH"**.

### 2. Open VS Code
Open the `gold-loan-system` folder in VS Code (File → Open Folder).

### 3. Open the terminal
Press **Ctrl + `** (backtick) to open the VS Code terminal.

### 4. Create a virtual environment
```bash
python -m venv venv
```

Activate it:
- **Windows:** `venv\Scripts\activate`
- **Mac/Linux:** `source venv/bin/activate`

You should see `(venv)` at the start of your terminal line.

### 5. Install dependencies
```bash
pip install -r requirements.txt
```

### 6. Add your API keys
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Open `.env` and fill in:
```
SECRET_KEY=any-random-string-you-choose
GOLD_API_KEY=your_metals_api_key   ← free at metals-api.com
GEMINI_API_KEY=your_gemini_key     ← free at aistudio.google.com
```

> The app works without API keys — it will use a fallback gold price of ₹7,200/g.

---

## Running the app

Every time you want to use the system:

```bash
# 1. Activate virtual environment (if not already active)
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux

# 2. Run the app
python app.py
```

Then open your browser at: **http://localhost:5000**

Press `Ctrl + C` in the terminal to stop the app.

---

## Using the system

### Create a new gold loan (LOS)
1. Click **LOS → New Application** in the navbar
2. Fill in borrower details → click **Save & Proceed to KYC**
3. Enter Aadhaar and PAN → click **Save KYC**
4. Enter gold weight and purity (system auto-calculates value) → **Proceed to Decision**
5. Review the credit decision → click **Approve**
6. Set loan amount, interest rate, tenure → click **Confirm Disbursement**

### Manage an active loan (LMS)
1. Click **LMS** in the navbar to see all loans
2. Click **View** on any loan to see the full account
3. Click **Record Payment** to log an EMI or prepayment
4. Click **LTV Monitor** to see if any loans are breaching the gold LTV limit
5. Click **Close Loan** to close a fully repaid loan and release the gold

---

## Pushing to GitHub

```bash
git init
git add .
git commit -m "Gold Loan LOS + LMS — initial build"
git remote add origin https://github.com/YOUR_USERNAME/gold-loan-system.git
git push -u origin main
```

---

## Next steps (future enhancements)
- [ ] PDF generation for sanction letters and NOC
- [ ] SMS alerts via Twilio/MSG91 for LTV breaches
- [ ] User login and role-based access (loan officer, manager)
- [ ] Daily automated LTV breach email report
- [ ] Export portfolio to Excel
