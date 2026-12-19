from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import sqlite3
import uuid
import uvicorn

app = FastAPI(
    title="Wahid API — Unified Pan-African & Global Payment Network",
    description="One API, One Africa: Unified Pan-African & Global Payment Orchestration powered by Ethiopian Airlines Network",
    version="1.5.0"
)

DB_PATH = "wahid_ledger.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id TEXT PRIMARY KEY,
            idempotency_key TEXT,
            merchant_reference TEXT,
            timestamp TEXT,
            sender_currency TEXT,
            receiver_currency TEXT,
            amount REAL,
            total_fee REAL,
            eag_share REAL,
            wahid_share REAL,
            delivered_amount REAL,
            status TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# Base rates relative to 1 USD for clean, dynamic cross-currency conversion
USD_RATES = {
    "USD": 1.0,
    "EUR": 0.92,
    "ETB": 125.0,
    "KES": 129.0,
    "NGN": 1550.0
}

class TransferRequest(BaseModel):
    sender_currency: str
    receiver_currency: str
    amount: float
    merchant_reference: Optional[str] = "DIRECT-MERCHANT"

@app.get("/", response_class=HTMLResponse)
def home_page():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Wahid (ዋሕድ) — Pan-African & Global Payment API</title>
    <style>
        body { font-family: Arial, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 16px; }
        .card { max-width: 420px; margin: 16px auto; background: #1e293b; border-radius: 16px; padding: 22px; box-shadow: 0 10px 25px rgba(0,0,0,0.4); }
        h1 { color: #38bdf8; margin-top: 0; font-size: 24px; margin-bottom: 6px; }
        p { color: #94a3b8; font-size: 13px; margin-top: 0; }
        label { display: block; margin-top: 14px; font-size: 13px; color: #cbd5e1; font-weight: bold; }
        select, input { width: 100%; padding: 11px; margin-top: 6px; border-radius: 8px; border: 1px solid #334155; background: #0f172a; color: #fff; font-size: 14px; box-sizing: border-box; }
        button { width: 100%; margin-top: 20px; padding: 13px; background: #10b981; color: #fff; font-weight: bold; border: none; border-radius: 8px; font-size: 16px; cursor: pointer; }
        button:hover { background: #059669; }
        .result { margin-top: 18px; padding: 12px; background: #0f172a; border-radius: 8px; font-size: 12px; font-family: monospace; white-space: pre-wrap; color: #34d399; border: 1px solid #334155; display: none; }
        .links { margin-top: 18px; text-align: center; font-size: 13px; }
        .links a { color: #38bdf8; text-decoration: none; margin: 0 8px; }
    </style>
</head>
<body>
    <div class="card">
        <h1>Wahid (ዋሕድ) Pay</h1>
        <p>One API, One Africa • Powered by Ethiopian Airlines Network</p>

        <label>From Currency</label>
        <select id="fromCurrency">
            <option value="ETB">ETB (Ethiopian Birr - Telebirr)</option>
            <option value="KES">KES (Kenyan Shilling - M-Pesa)</option>
            <option value="NGN">NGN (Nigerian Naira - Bank/MoMo)</option>
            <option value="USD">USD (US Dollar - Visa/Mastercard)</option>
            <option value="EUR">EUR (Euro - SEPA/Card)</option>
        </select>

        <label>To Currency</label>
        <select id="toCurrency">
            <option value="KES">KES (Kenyan Shilling - M-Pesa)</option>
            <option value="ETB">ETB (Ethiopian Birr - Telebirr)</option>
            <option value="NGN">NGN (Nigerian Naira - Bank/MoMo)</option>
            <option value="USD">USD (US Dollar - Global Settlement)</option>
            <option value="EUR">EUR (Euro - European Settlement)</option>
        </select>

        <label>Amount</label>
        <input type="number" id="amount" value="5000" min="1" step="any">

        <label>Merchant Reference</label>
        <input type="text" id="reference" value="INV-2026-001">

        <button onclick="sendPayment()">Send Instant Transfer</button>

        <div id="resultBox" class="result"></div>

        <div class="links">
            <a href="/docs" target="_blank">API Docs (Swagger)</a> |
            <a href="/api/v1/transactions" target="_blank">View Ledger</a>
        </div>
    </div>

    <script>
        async function sendPayment() {
            const resBox = document.getElementById("resultBox");
            resBox.style.display = "block";
            resBox.style.color = "#38bdf8";
            resBox.textContent = "Processing cross-border settlement via EAG Rails...";

            const payload = {
                sender_currency: document.getElementById("fromCurrency").value,
                receiver_currency: document.getElementById("toCurrency").value,
                amount: parseFloat(document.getElementById("amount").value),
                merchant_reference: document.getElementById("reference").value
            };

            try {
                const response = await fetch("/api/v1/transfer", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const data = await response.json();
                resBox.style.color = response.ok ? "#34d399" : "#f87171";
                resBox.textContent = JSON.stringify(data, null, 2);
            } catch (err) {
                resBox.style.color = "#f87171";
                resBox.textContent = "Error: " + err.message;
            }
        }
    </script>
</body>
</html>
"""

@app.get("/health")
def health_check():
    return {"status": "healthy", "brand": "Wahid (ዋሕድ)", "database": "connected"}

@app.post("/api/v1/transfer")
def create_cross_border_payment(
    payment: TransferRequest,
    x_api_key: Optional[str] = Header(default="kama-eag-03-secret-key"),
    idempotency_key: Optional[str] = Header(default=None)
):
    if payment.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero.")

    src = payment.sender_currency.upper()
    dst = payment.receiver_currency.upper()

    if src not in USD_RATES or dst not in USD_RATES:
        raise HTTPException(status_code=400, detail=f"Unsupported currency: {src} or {dst}")

    rate = round(USD_RATES[dst] / USD_RATES[src], 6)
    fee = round(payment.amount * 0.02, 2)
    net_amount = payment.amount - fee
    delivered = round(net_amount * rate, 2)

    eag_share = round(fee * 0.35, 2)
    wahid_share = round(fee * 0.65, 2)

    tx_id = f"WHD-{uuid.uuid4().hex[:8].upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        tx_id,
        idempotency_key or tx_id,
        payment.merchant_reference,
        now_str,
        src,
        dst,
        payment.amount,
        fee,
        eag_share,
        wahid_share,
        delivered,
        "success"
    ))
    conn.commit()
    conn.close()

    return {
        "status": "success",
        "brand": "Wahid (ዋሕድ)",
        "transaction_id": tx_id,
        "merchant_reference": payment.merchant_reference,
        "timestamp": now_str,
        "sent_amount": f"{payment.amount} {src}",
        "total_fee": f"{fee} {src}",
        "revenue_split": {
            "ethiopian_airlines_share": f"{eag_share} {src}",
            "wahid_share": f"{wahid_share} {src}"
        },
        "fx_rate_applied": rate,
        "delivered_amount": f"{delivered} {dst}",
        "settlement_method": "EAG Continental Ledger Netting"
    }

@app.get("/api/v1/transactions")
def get_all_transactions():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions")
    rows = cursor.fetchall()
    conn.close()

    records = [
        {
            "transaction_id": r[0],
            "merchant_reference": r[2],
            "timestamp": r[3],
            "sender_currency": r[4],
            "receiver_currency": r[5],
            "amount": r[6],
            "total_fee": r[7],
            "eag_share": r[8],
            "wahid_share": r[9],
            "delivered_amount": r[10],
            "status": r[11]
        }
        for r in rows
    ]

    return {
        "brand": "Wahid (ዋሕድ)",
        "total_transactions": len(records),
        "records": records
    }

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
