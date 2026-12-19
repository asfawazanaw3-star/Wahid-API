from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import sqlite3
import hashlib
import uuid
import uvicorn

app = FastAPI(
    title="Wahid API — Unified Pan-African & Global Payment Network",
    description="One API, One Africa: Unified Pan-African & Global Payment Orchestration powered by Ethiopian Airlines Network",
    version="2.0.0"
)

DB_PATH = "wahid_ledger.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            full_name TEXT,
            username TEXT UNIQUE,
            password_hash TEXT,
            api_key TEXT,
            created_at TEXT
        )
    """)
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
            status TEXT,
            username TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

USD_RATES = {
    "USD": 1.0,
    "EUR": 0.92,
    "ETB": 125.0,
    "KES": 129.0,
    "NGN": 1550.0
}

class AuthRegister(BaseModel):
    full_name: str
    username: str
    password: str

class AuthLogin(BaseModel):
    username: str
    password: str

class TransferRequest(BaseModel):
    sender_currency: str
    receiver_currency: str
    amount: float
    merchant_reference: Optional[str] = "DIRECT-MERCHANT"
    username: Optional[str] = "guest_merchant"

@app.get("/", response_class=HTMLResponse)
def home_page():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Wahid (ዋሕድ) — Pan-African & Global Payment Platform</title>
    <style>
        * { box-sizing: border-box; font-family: 'Segoe UI', Roboto, Arial, sans-serif; }
        body { background: linear-gradient(135deg, #090d16 0%, #0f172a 100%); color: #f8fafc; margin: 0; padding: 14px; min-height: 100vh; }
        .container { max-width: 440px; margin: 10px auto; }
        .brand-header { text-align: center; margin-bottom: 18px; }
        .logo-badge { display: inline-block; background: linear-gradient(90deg, #0284c7, #10b981); color: #fff; font-weight: bold; padding: 5px 14px; border-radius: 20px; font-size: 12px; letter-spacing: 1px; margin-bottom: 6px; }
        .brand-header h1 { margin: 0; font-size: 28px; color: #ffffff; letter-spacing: -0.5px; }
        .brand-header h1 span { color: #38bdf8; }
        .brand-header p { margin: 4px 0 0; font-size: 12.5px; color: #94a3b8; }

        .card { background: rgba(30, 41, 59, 0.92); border: 1px solid #334155; border-radius: 18px; padding: 22px; box-shadow: 0 12px 30px rgba(0,0,0,0.5); }
        .tabs { display: flex; background: #0f172a; border-radius: 10px; padding: 4px; margin-bottom: 18px; border: 1px solid #1e293b; }
        .tab { flex: 1; text-align: center; padding: 9px; font-size: 13.5px; font-weight: bold; cursor: pointer; border-radius: 8px; color: #94a3b8; transition: 0.2s; }
        .tab.active { background: #0284c7; color: #ffffff; }

        label { display: block; margin-top: 13px; font-size: 12.5px; color: #cbd5e1; font-weight: 600; }
        input, select { width: 100%; padding: 11px 12px; margin-top: 5px; border-radius: 10px; border: 1px solid #334155; background: #0f172a; color: #f8fafc; font-size: 14px; outline: none; }
        input:focus, select:focus { border-color: #38bdf8; }

        .btn-primary { width: 100%; margin-top: 20px; padding: 13px; background: linear-gradient(90deg, #10b981, #059669); color: #fff; font-weight: bold; border: none; border-radius: 10px; font-size: 15px; cursor: pointer; box-shadow: 0 4px 14px rgba(16, 185, 129, 0.35); }
        .btn-primary:active { transform: scale(0.99); }
        .btn-secondary { background: #1e293b; border: 1px solid #475569; color: #cbd5e1; padding: 7px 12px; border-radius: 8px; font-size: 12px; cursor: pointer; }

        .msg { margin-top: 12px; font-size: 13px; text-align: center; padding: 9px; border-radius: 8px; display: none; }
        .msg.error { background: rgba(239, 68, 68, 0.15); color: #fca5a5; border: 1px solid #ef4444; }
        .msg.success { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; border: 1px solid #10b981; }

        /* Dashboard Header */
        .dash-top { display: flex; justify-content: space-between; align-items: center; background: #0f172a; padding: 12px 14px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 16px; }
        .user-info h3 { margin: 0; font-size: 15px; color: #38bdf8; }
        .user-info span { font-size: 11px; color: #94a3b8; font-family: monospace; }

        .receipt-card { margin-top: 16px; background: #0f172a; border: 1px solid #10b981; border-radius: 12px; padding: 14px; display: none; }
        .receipt-card h4 { margin: 0 0 8px 0; color: #34d399; font-size: 14px; border-bottom: 1px solid #1e293b; padding-bottom: 6px; }
        .receipt-row { display: flex; justify-content: space-between; font-size: 12.5px; margin-bottom: 5px; color: #cbd5e1; }
        .receipt-row strong { color: #ffffff; }

        .history-section { margin-top: 18px; }
        .history-title { font-size: 13px; font-weight: bold; color: #94a3b8; margin-bottom: 8px; display: flex; justify-content: space-between; }
        .tx-item { background: #0f172a; border: 1px solid #334155; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; font-size: 12px; }
        .tx-top { display: flex; justify-content: space-between; font-weight: bold; color: #38bdf8; margin-bottom: 4px; }
        .tx-sub { color: #94a3b8; font-size: 11.5px; }

        .footer-links { margin-top: 18px; text-align: center; font-size: 12px; color: #64748b; }
        .footer-links a { color: #38bdf8; text-decoration: none; margin: 0 6px; }
        .hidden { display: none; }
    </style>
</head>
<body>
    <div class="container">
        <div class="brand-header">
            <div class="logo-badge">ETHIOPIAN AIRLINES RAILS</div>
            <h1>Wahid <span>(ዋሕድ)</span> Pay</h1>
            <p>One API, One Africa &bull; Pan-African &amp; Global Settlement</p>
        </div>

        <!-- AUTH SECTION (LOGIN & REGISTER) -->
        <div id="authSection" class="card">
            <div class="tabs">
                <div id="tabLogin" class="tab active" onclick="switchTab('login')">Sign In (መግቢያ)</div>
                <div id="tabRegister" class="tab" onclick="switchTab('register')">Create Account (መመዝገቢያ)</div>
            </div>

            <!-- Login Form -->
            <div id="loginForm">
                <label>Username (የተጠቃሚ ስም)</label>
                <input type="text" id="loginUser" placeholder="Enter your username">

                <label>Password (የይለፍ ቃል)</label>
                <input type="password" id="loginPass" placeholder="••••••••">

                <button class="btn-primary" onclick="handleLogin()">Sign In to Dashboard</button>
            </div>

            <!-- Register Form -->
            <div id="registerForm" class="hidden">
                <label>Full Name / Business Name (ሙሉ ስም)</label>
                <input type="text" id="regName" placeholder="e.g. Asfaw Azanaw">

                <label>Username (የተጠቃሚ ስም)</label>
                <input type="text" id="regUser" placeholder="Choose a username">

                <label>Password (የይለፍ ቃል)</label>
                <input type="password" id="regPass" placeholder="Create a password">

                <button class="btn-primary" onclick="handleRegister()">Create Merchant Account</button>
            </div>

            <div id="authMsg" class="msg"></div>
        </div>

        <!-- DASHBOARD SECTION (PAYMENT APP) -->
        <div id="dashboardSection" class="card hidden">
            <div class="dash-top">
                <div class="user-info">
                    <h3 id="displayUser">Welcome, Merchant</h3>
                    <span id="displayApiKey">API Key: whd_live_...</span>
                </div>
                <button class="btn-secondary" onclick="logout()">Logout</button>
            </div>

            <label>From Currency (የሚላክበት ገንዘብ)</label>
            <select id="fromCurrency">
                <option value="ETB">ETB (Ethiopian Birr - Telebirr)</option>
                <option value="USD">USD (US Dollar - Visa/Mastercard)</option>
                <option value="EUR">EUR (Euro - SEPA/Card)</option>
                <option value="KES">KES (Kenyan Shilling - M-Pesa)</option>
                <option value="NGN">NGN (Nigerian Naira - Bank/MoMo)</option>
            </select>

            <label>To Currency (ተቀባይ ገንዘብ)</label>
            <select id="toCurrency">
                <option value="KES">KES (Kenyan Shilling - M-Pesa)</option>
                <option value="ETB">ETB (Ethiopian Birr - Telebirr)</option>
                <option value="NGN">NGN (Nigerian Naira - Bank/MoMo)</option>
                <option value="USD">USD (US Dollar - Global Settlement)</option>
                <option value="EUR">EUR (Euro - European Settlement)</option>
            </select>

            <label>Amount (መጠን)</label>
            <input type="number" id="amount" value="5000" min="1" step="any">

            <label>Merchant / Invoice Reference</label>
            <input type="text" id="reference" value="INV-2026-001">

            <button class="btn-primary" onclick="sendPayment()">Send Instant Cross-Border Transfer</button>

            <div id="receiptBox" class="receipt-card">
                <h4>&#10004; Settlement Completed</h4>
                <div id="receiptContent"></div>
            </div>

            <div class="history-section">
                <div class="history-title">
                    <span>Recent Ledger Transactions</span>
                    <a href="javascript:void(0)" onclick="loadHistory()" style="color:#38bdf8; text-decoration:none;">Refresh</a>
                </div>
                <div id="historyList"></div>
            </div>
        </div>

        <div class="footer-links">
            <a href="/docs" target="_blank">Developer API Docs</a> &bull;
            <a href="/api/v1/transactions" target="_blank">JSON Ledger</a>
        </div>
    </div>

    <script>
        let currentUser = JSON.parse(localStorage.getItem("wahid_user") || "null");

        function initApp() {
            if (currentUser) {
                document.getElementById("authSection").classList.add("hidden");
                document.getElementById("dashboardSection").classList.remove("hidden");
                document.getElementById("displayUser").textContent = currentUser.full_name + " (@" + currentUser.username + ")";
                document.getElementById("displayApiKey").textContent = "API Key: " + currentUser.api_key;
                loadHistory();
            } else {
                document.getElementById("authSection").classList.remove("hidden");
                document.getElementById("dashboardSection").classList.add("hidden");
            }
        }

        function switchTab(tab) {
            const msg = document.getElementById("authMsg");
            msg.style.display = "none";
            if (tab === "login") {
                document.getElementById("tabLogin").classList.add("active");
                document.getElementById("tabRegister").classList.remove("active");
                document.getElementById("loginForm").classList.remove("hidden");
                document.getElementById("registerForm").classList.add("hidden");
            } else {
                document.getElementById("tabRegister").classList.add("active");
                document.getElementById("tabLogin").classList.remove("active");
                document.getElementById("registerForm").classList.remove("hidden");
                document.getElementById("loginForm").classList.add("hidden");
            }
        }

        function showMsg(text, isError) {
            const msg = document.getElementById("authMsg");
            msg.textContent = text;
            msg.className = "msg " + (isError ? "error" : "success");
            msg.style.display = "block";
        }

        async function handleRegister() {
            const full_name = document.getElementById("regName").value.trim();
            const username = document.getElementById("regUser").value.trim();
            const password = document.getElementById("regPass").value.trim();
            if (!full_name || !username || !password) {
                return showMsg("Please fill in all fields.", true);
            }
            const res = await fetch("/api/v1/auth/register", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ full_name, username, password })
            });
            const data = await res.json();
            if (res.ok) {
                showMsg("Account created! Signing you in...", false);
                currentUser = data.user;
                localStorage.setItem("wahid_user", JSON.stringify(currentUser));
                setTimeout(initApp, 700);
            } else {
                showMsg(data.detail || "Registration failed.", true);
            }
        }

        async function handleLogin() {
            const username = document.getElementById("loginUser").value.trim();
            const password = document.getElementById("loginPass").value.trim();
            if (!username || !password) {
                return showMsg("Enter username and password.", true);
            }
            const res = await fetch("/api/v1/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username, password })
            });
            const data = await res.json();
            if (res.ok) {
                currentUser = data.user;
                localStorage.setItem("wahid_user", JSON.stringify(currentUser));
                initApp();
            } else {
                showMsg(data.detail || "Invalid credentials.", true);
            }
        }

        function logout() {
            localStorage.removeItem("wahid_user");
            currentUser = null;
            document.getElementById("receiptBox").style.display = "none";
            initApp();
        }

        async function sendPayment() {
            const payload = {
                sender_currency: document.getElementById("fromCurrency").value,
                receiver_currency: document.getElementById("toCurrency").value,
                amount: parseFloat(document.getElementById("amount").value),
                merchant_reference: document.getElementById("reference").value,
                username: currentUser ? currentUser.username : "guest"
            };
            const res = await fetch("/api/v1/transfer", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            const rBox = document.getElementById("receiptBox");
            const rContent = document.getElementById("receiptContent");
            rBox.style.display = "block";

            if (res.ok) {
                rContent.innerHTML = `
                    <div class="receipt-row"><span>Transaction ID:</span><strong>${data.transaction_id}</strong></div>
                    <div class="receipt-row"><span>Sent Amount:</span><strong>${data.sent_amount}</strong></div>
                    <div class="receipt-row"><span>Delivered Amount:</span><strong style="color:#34d399;">${data.delivered_amount}</strong></div>
                    <div class="receipt-row"><span>EAG Partner Share (35%):</span><strong>${data.revenue_split.ethiopian_airlines_share}</strong></div>
                    <div class="receipt-row"><span>Wahid Net Share (65%):</span><strong>${data.revenue_split.wahid_share}</strong></div>
                `;
                loadHistory();
            } else {
                rContent.innerHTML = `<span style="color:#f87171;">${data.detail}</span>`;
            }
        }

        async function loadHistory() {
            const res = await fetch("/api/v1/transactions");
            const data = await res.json();
            const list = document.getElementById("historyList");
            if (!data.records || data.records.length === 0) {
                list.innerHTML = `<div class="tx-sub">No transactions yet. Send a test transfer above.</div>`;
                return;
            }
            const recent = data.records.slice(-5).reverse();
            list.innerHTML = recent.map(tx => `
                <div class="tx-item">
                    <div class="tx-top">
                        <span>${tx.amount} ${tx.sender_currency} &rarr; ${tx.delivered_amount} ${tx.receiver_currency}</span>
                        <span>${tx.transaction_id}</span>
                    </div>
                    <div class="tx-sub">Ref: ${tx.merchant_reference} &bull; ${tx.timestamp}</div>
                </div>
            `).join("");
        }

        initApp();
    </script>
</body>
</html>
"""

@app.post("/api/v1/auth/register")
def register_user(user: AuthRegister):
    if len(user.password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters.")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM users WHERE username = ?", (user.username.lower(),))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Username already exists. Please choose another.")

    user_id = f"USR-{uuid.uuid4().hex[:6].upper()}"
    api_key = f"whd_live_{uuid.uuid4().hex[:12]}"
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        "INSERT INTO users VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, user.full_name, user.username.lower(), hash_password(user.password), api_key, created_at)
    )
    conn.commit()
    conn.close()

    return {
        "status": "success",
        "user": {
            "user_id": user_id,
            "full_name": user.full_name,
            "username": user.username.lower(),
            "api_key": api_key
        }
    }

@app.post("/api/v1/auth/login")
def login_user(creds: AuthLogin):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_id, full_name, username, password_hash, api_key FROM users WHERE username = ?",
        (creds.username.lower(),)
    )
    row = cursor.fetchone()
    conn.close()

    if not row or row[3] != hash_password(creds.password):
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    return {
        "status": "success",
        "user": {
            "user_id": row[0],
            "full_name": row[1],
            "username": row[2],
            "api_key": row[4]
        }
    }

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
        INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
        "success",
        payment.username or "guest"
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
            "status": r[11],
            "username": r[12] if len(r) > 12 else "guest"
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
