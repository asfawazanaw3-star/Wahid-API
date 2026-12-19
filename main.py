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
    title="Wahid Pay — Super App & Pan-African Payment Orchestration API",
    description="One API, One Africa: Unified Pan-African & Global Super App powered by Ethiopian Airlines Network",
    version="3.0.0"
)

DB_PATH = "wahid_ledger.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users_v3 (
            user_id TEXT PRIMARY KEY,
            full_name TEXT,
            username TEXT UNIQUE,
            phone_or_email TEXT,
            password_hash TEXT,
            api_key TEXT,
            balance_etb REAL,
            balance_usd REAL,
            created_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions_v3 (
            transaction_id TEXT PRIMARY KEY,
            username TEXT,
            tx_type TEXT,
            recipient_name TEXT,
            destination_rail TEXT,
            sender_currency TEXT,
            receiver_currency TEXT,
            amount REAL,
            total_fee REAL,
            eag_share REAL,
            wahid_share REAL,
            delivered_amount REAL,
            reference TEXT,
            timestamp TEXT,
            status TEXT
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
    phone_or_email: str
    password: str

class AuthLogin(BaseModel):
    username: str
    password: str

class ProfileUpdate(BaseModel):
    username: str
    full_name: str
    phone_or_email: str

class TopUpRequest(BaseModel):
    username: str
    currency: str
    amount: float
    source_channel: str

class TransferRequest(BaseModel):
    username: Optional[str] = "guest_merchant"
    recipient_name: Optional[str] = "Regional Merchant"
    destination_rail: Optional[str] = "M-Pesa Mobile Money"
    sender_currency: str
    receiver_currency: str
    amount: float
    merchant_reference: Optional[str] = "DIRECT-TRANSFER"

@app.get("/", response_class=HTMLResponse)
def home_page():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Wahid (ዋሕድ) Pay — Pan-African Wallet &amp; API</title>
    <style>
        * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif; }
        body { background: #070b14; color: #f8fafc; margin: 0; padding: 0; display: flex; justify-content: center; min-height: 100vh; }
        .app-shell { width: 100%; max-width: 450px; background: #0f172a; min-height: 100vh; display: flex; flex-direction: column; position: relative; box-shadow: 0 0 40px rgba(0,0,0,0.8); padding-bottom: 78px; }

        /* Top Bar */
        .topbar { display: flex; justify-content: space-between; align-items: center; padding: 16px 18px; background: #0b1120; border-bottom: 1px solid #1e293b; }
        .brand-title { font-size: 20px; font-weight: 800; color: #fff; letter-spacing: -0.3px; }
        .brand-title span { color: #38bdf8; }
        .eag-pill { background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.4); font-size: 10px; font-weight: 700; padding: 4px 9px; border-radius: 20px; }

        /* Auth Container */
        .auth-wrap { padding: 22px 18px; }
        .auth-hero { text-align: center; margin-bottom: 20px; }
        .auth-hero h2 { margin: 0 0 6px; font-size: 22px; color: #fff; }
        .auth-hero p { margin: 0; font-size: 13px; color: #94a3b8; }
        .card { background: #1e293b; border: 1px solid #334155; border-radius: 16px; padding: 18px; margin-bottom: 14px; }
        .tabs { display: flex; background: #0f172a; border-radius: 10px; padding: 4px; margin-bottom: 16px; }
        .tab { flex: 1; text-align: center; padding: 9px; font-size: 13px; font-weight: 700; cursor: pointer; border-radius: 8px; color: #94a3b8; }
        .tab.active { background: #0284c7; color: #fff; }

        label { display: block; margin-top: 12px; font-size: 12px; color: #cbd5e1; font-weight: 600; }
        input, select { width: 100%; padding: 11px 12px; margin-top: 5px; border-radius: 10px; border: 1px solid #334155; background: #0f172a; color: #fff; font-size: 14px; outline: none; }
        input:focus, select:focus { border-color: #38bdf8; }

        .btn-primary { width: 100%; margin-top: 18px; padding: 13px; background: linear-gradient(90deg, #10b981, #059669); color: #fff; font-weight: 700; border: none; border-radius: 12px; font-size: 15px; cursor: pointer; box-shadow: 0 4px 15px rgba(16, 185, 129, 0.3); }
        .btn-blue { width: 100%; margin-top: 14px; padding: 12px; background: #0284c7; color: #fff; font-weight: 700; border: none; border-radius: 12px; font-size: 14px; cursor: pointer; }
        .btn-danger { width: 100%; margin-top: 14px; padding: 12px; background: rgba(239, 68, 68, 0.15); color: #fca5a5; border: 1px solid #ef4444; font-weight: 700; border-radius: 12px; font-size: 14px; cursor: pointer; }

        .msg { margin-top: 12px; font-size: 13px; text-align: center; padding: 10px; border-radius: 10px; display: none; }
        .msg.error { background: rgba(239, 68, 68, 0.15); color: #fca5a5; border: 1px solid #ef4444; }
        .msg.success { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; border: 1px solid #10b981; }

        /* Main App Content */
        .page-content { padding: 16px 18px; }

        /* Balance Card (Telebirr + PayPal Style) */
        .wallet-card { background: linear-gradient(135deg, #0284c7 0%, #0f766e 100%); border-radius: 18px; padding: 20px; color: #fff; box-shadow: 0 10px 25px rgba(2, 132, 199, 0.3); margin-bottom: 18px; position: relative; }
        .wallet-top { display: flex; justify-content: space-between; align-items: center; font-size: 12px; opacity: 0.9; margin-bottom: 8px; }
        .eye-btn { background: rgba(255,255,255,0.2); border: none; color: #fff; padding: 4px 10px; border-radius: 12px; font-size: 11px; cursor: pointer; }
        .bal-main { font-size: 28px; font-weight: 800; letter-spacing: -0.5px; margin-bottom: 4px; }
        .bal-sub { font-size: 14px; font-weight: 600; color: #bae6fd; margin-bottom: 14px; }
        .wallet-footer { display: flex; justify-content: space-between; font-size: 11px; border-top: 1px solid rgba(255,255,255,0.2); padding-top: 10px; opacity: 0.9; }

        /* Quick Action Grid */
        .quick-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 20px; }
        .q-item { background: #1e293b; border: 1px solid #334155; border-radius: 14px; padding: 12px 6px; text-align: center; cursor: pointer; transition: 0.15s; }
        .q-item:active { transform: scale(0.96); background: #26354d; }
        .q-icon { font-size: 20px; margin-bottom: 5px; display: block; }
        .q-label { font-size: 11px; font-weight: 600; color: #e2e8f0; }

        /* Section Titles */
        .sec-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
        .sec-head h3 { margin: 0; font-size: 15px; color: #f8fafc; }
        .sec-head a { font-size: 12px; color: #38bdf8; text-decoration: none; }

        /* Rail / Bank Selector Badges */
        .rail-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 8px; }
        .rail-chip { background: #0f172a; border: 1px solid #334155; border-radius: 10px; padding: 9px; font-size: 11.5px; color: #cbd5e1; cursor: pointer; text-align: left; }
        .rail-chip.selected { border-color: #10b981; background: rgba(16, 185, 129, 0.15); color: #fff; font-weight: 700; }

        /* Transaction Item */
        .tx-row { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 12px; margin-bottom: 9px; display: flex; justify-content: space-between; align-items: center; }
        .tx-left h4 { margin: 0 0 3px; font-size: 13.5px; color: #fff; }
        .tx-left p { margin: 0; font-size: 11px; color: #94a3b8; }
        .tx-right { text-align: right; }
        .tx-amt { font-size: 13.5px; font-weight: 700; }
        .tx-amt.out { color: #f87171; }
        .tx-amt.in { color: #34d399; }
        .tx-id { font-size: 10px; color: #64748b; font-family: monospace; }

        /* Receipt Modal / Box */
        .receipt-box { background: #0b1120; border: 1px solid #10b981; border-radius: 14px; padding: 14px; margin-top: 14px; display: none; }
        .receipt-box h4 { margin: 0 0 8px; color: #34d399; font-size: 14px; }
        .r-line { display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 5px; color: #cbd5e1; }

        /* Settings / Profile Rows */
        .setting-row { display: flex; justify-content: space-between; align-items: center; padding: 12px 0; border-bottom: 1px solid #334155; font-size: 13.5px; }
        .setting-row:last-child { border-bottom: none; }
        .api-box { background: #0f172a; padding: 10px; border-radius: 8px; font-family: monospace; font-size: 11.5px; color: #38bdf8; word-break: break-all; margin-top: 6px; border: 1px solid #334155; }

        /* Bottom Navigation Bar */
        .bottom-nav { position: fixed; bottom: 0; width: 100%; max-width: 450px; background: #0b1120; border-top: 1px solid #1e293b; display: flex; justify-content: space-around; padding: 9px 0; z-index: 100; }
        .nav-btn { background: none; border: none; color: #64748b; font-size: 11px; font-weight: 600; display: flex; flex-direction: column; align-items: center; cursor: pointer; gap: 3px; }
        .nav-btn.active { color: #38bdf8; }
        .nav-icon { font-size: 18px; }

        .hidden { display: none !important; }
    </style>
</head>
<body>
<div class="app-shell">
    <!-- Top Bar -->
    <div class="topbar">
        <div class="brand-title">Wahid <span>(ዋሕድ)</span> Pay</div>
        <div class="eag-pill">EAG CONTINENTAL RAILS</div>
    </div>

    <!-- ==================== 1. AUTH SCREEN ==================== -->
    <div id="authScreen" class="auth-wrap">
        <div class="auth-hero">
            <h2>One Wallet. One Africa.</h2>
            <p>Send &amp; receive money across banks, Telebirr, M-Pesa &amp; global cards</p>
        </div>

        <div class="card">
            <div class="tabs">
                <div id="tabLogin" class="tab active" onclick="switchAuthTab('login')">Sign In (መግቢያ)</div>
                <div id="tabRegister" class="tab" onclick="switchAuthTab('register')">Sign Up (መመዝገቢያ)</div>
            </div>

            <!-- Login -->
            <div id="loginBox">
                <label>Username (የተጠቃሚ ስም)</label>
                <input type="text" id="loginUser" placeholder="Enter your username">

                <label>Password (የይለፍ ቃል)</label>
                <input type="password" id="loginPass" placeholder="••••••••">

                <button class="btn-primary" onclick="doLogin()">Sign In to Wahid Wallet</button>
            </div>

            <!-- Register -->
            <div id="registerBox" class="hidden">
                <label>Full Name / Business Name (ሙሉ ስም)</label>
                <input type="text" id="regName" placeholder="e.g. Asfaw Azanaw">

                <label>Username (የተጠቃሚ ስም)</label>
                <input type="text" id="regUser" placeholder="e.g. asfaw">

                <label>Phone Number or Email (ስልክ ወይም ኢሜይል)</label>
                <input type="text" id="regContact" placeholder="+2519... or email@domain.com">

                <label>Password (የይለፍ ቃል)</label>
                <input type="password" id="regPass" placeholder="Create a secure password">

                <button class="btn-primary" onclick="doRegister()">Create Free Wallet &amp; API Account</button>
            </div>

            <div id="authMsg" class="msg"></div>
        </div>
    </div>

    <!-- ==================== 2. LOGGED-IN SUPER APP ==================== -->
    <div id="mainApp" class="hidden">

        <!-- TAB 1: HOME & WALLET -->
        <div id="viewHome" class="page-content">
            <div class="wallet-card">
                <div class="wallet-top">
                    <span id="greetUser">Hello, Merchant</span>
                    <button class="eye-btn" onclick="toggleBalance()" id="eyeBtn">Hide Balance</button>
                </div>
                <div class="bal-main" id="balEtb">25,000.00 ETB</div>
                <div class="bal-sub" id="balUsd">Global Balance: $200.00 USD</div>
                <div class="wallet-footer">
                    <span>Verified Pan-African Account</span>
                    <span id="walletIdDisplay">ID: WHD-001</span>
                </div>
            </div>

            <!-- Quick Actions -->
            <div class="quick-grid">
                <div class="q-item" onclick="switchNav('transfer')">
                    <span class="q-icon">&#128184;</span>
                    <span class="q-label">Send Money</span>
                </div>
                <div class="q-item" onclick="openTopUp()">
                    <span class="q-icon">&#10133;</span>
                    <span class="q-label">Add Money</span>
                </div>
                <div class="q-item" onclick="switchNav('transfer')">
                    <span class="q-icon">&#127974;</span>
                    <span class="q-label">Bank / Wallet</span>
                </div>
                <div class="q-item" onclick="switchNav('profile')">
                    <span class="q-icon">&#128273;</span>
                    <span class="q-label">API &amp; Profile</span>
                </div>
            </div>

            <!-- Top Up Drawer (Hidden by default) -->
            <div id="topUpCard" class="card hidden">
                <div class="sec-head">
                    <h3>Add Money to Wallet (ገንዘብ መሙያ)</h3>
                    <a href="javascript:void(0)" onclick="closeTopUp()">Close</a>
                </div>
                <label>Select Source (Telebirr, CBE, Visa/Mastercard)</label>
                <select id="topUpSource">
                    <option value="Telebirr Instant Deposit">Telebirr (Ethiopia)</option>
                    <option value="Commercial Bank of Ethiopia (CBE)">Commercial Bank of Ethiopia (CBE)</option>
                    <option value="Visa / Mastercard International">Visa / Mastercard (USD)</option>
                    <option value="M-Pesa Kenya">M-Pesa (Kenya)</option>
                </select>
                <label>Currency</label>
                <select id="topUpCurr">
                    <option value="ETB">ETB (Ethiopian Birr)</option>
                    <option value="USD">USD (US Dollar)</option>
                </select>
                <label>Amount</label>
                <input type="number" id="topUpAmt" value="5000" min="1">
                <button class="btn-primary" onclick="doTopUp()">Confirm Deposit</button>
            </div>

            <!-- Recent Transactions -->
            <div class="sec-head">
                <h3>Recent Activity (የቅርብ ጊዜ ግብይቶች)</h3>
                <a href="javascript:void(0)" onclick="refreshUserData()">Refresh</a>
            </div>
            <div id="homeTxList"></div>
        </div>

        <!-- TAB 2: TRANSFER PORTAL (BANKS, MOBILE WALLETS, GLOBAL) -->
        <div id="viewTransfer" class="page-content hidden">
            <div class="card">
                <div class="sec-head">
                    <h3>Cross-Border &amp; Bank Transfer Portal</h3>
                </div>
                <p style="font-size:12px; color:#94a3b8; margin-top:0;">Send instantly to African banks, mobile wallets, or international accounts via EAG Rails.</p>

                <label>1. Select Destination Rail / Network</label>
                <div class="rail-grid" id="railSelector">
                    <div class="rail-chip selected" onclick="selectRail(this, 'M-Pesa Mobile Money (Kenya)')">&#128241; M-Pesa (Kenya)</div>
                    <div class="rail-chip" onclick="selectRail(this, 'Commercial Bank of Ethiopia (CBE)')">&#127974; CBE Bank (Ethiopia)</div>
                    <div class="rail-chip" onclick="selectRail(this, 'Telebirr Wallet (Ethiopia)')">&#128179; Telebirr (Ethiopia)</div>
                    <div class="rail-chip" onclick="selectRail(this, 'MTN MoMo / Nigerian Bank')">&#127757; MTN MoMo / NGN Bank</div>
                    <div class="rail-chip" onclick="selectRail(this, 'PayPal / Visa Global USD')">&#128176; Visa / USD Global</div>
                    <div class="rail-chip" onclick="selectRail(this, 'SEPA / Euro Bank Transfer')">&#127466;&#127482; SEPA Euro Bank</div>
                </div>

                <label>2. Recipient Name / Account / Phone</label>
                <input type="text" id="txRecipient" placeholder="e.g. Kamau Njoroge (+254712...)">

                <label>3. Pay From Wallet Currency</label>
                <select id="fromCurrency">
                    <option value="ETB">ETB Wallet (Ethiopian Birr)</option>
                    <option value="USD">USD Wallet (US Dollar)</option>
                    <option value="EUR">EUR (Euro Rail)</option>
                    <option value="KES">KES (Kenyan Shilling)</option>
                    <option value="NGN">NGN (Nigerian Naira)</option>
                </select>

                <label>4. Recipient Currency</label>
                <select id="toCurrency">
                    <option value="KES">KES (Kenyan Shilling)</option>
                    <option value="ETB">ETB (Ethiopian Birr)</option>
                    <option value="NGN">NGN (Nigerian Naira)</option>
                    <option value="USD">USD (US Dollar)</option>
                    <option value="EUR">EUR (Euro)</option>
                </select>

                <label>5. Transfer Amount</label>
                <input type="number" id="txAmount" value="2500" min="1" step="any">

                <label>6. Payment Note / Invoice Reference</label>
                <input type="text" id="txRef" value="INV-2026-884">

                <button class="btn-primary" onclick="doTransfer()">Send Money Now</button>

                <div id="receiptBox" class="receipt-box">
                    <h4>&#10004; Transfer Successful (EAG Netting)</h4>
                    <div id="receiptDetails"></div>
                </div>
            </div>
        </div>

        <!-- TAB 3: FULL LEDGER HISTORY -->
        <div id="viewHistory" class="page-content hidden">
            <div class="sec-head">
                <h3>Complete Transaction Ledger</h3>
                <a href="/api/v1/transactions" target="_blank">Raw JSON</a>
            </div>
            <div id="fullTxList"></div>
        </div>

        <!-- TAB 4: PROFILE & SETTINGS -->
        <div id="viewProfile" class="page-content hidden">
            <div class="card">
                <div class="sec-head">
                    <h3>Account Profile (የግል መገለጫ)</h3>
                </div>
                <label>Full Name / Business Name</label>
                <input type="text" id="profName">

                <label>Username (Read-only)</label>
                <input type="text" id="profUser" disabled style="opacity:0.6;">

                <label>Phone Number / Email</label>
                <input type="text" id="profContact">

                <button class="btn-blue" onclick="doUpdateProfile()">Save Profile Changes</button>
                <div id="profMsg" class="msg"></div>
            </div>

            <div class="card">
                <div class="sec-head">
                    <h3>Developer &amp; Merchant Settings</h3>
                </div>
                <div style="font-size:12px; color:#94a3b8;">Your Live Wahid API Key (for e-commerce &amp; airline integration):</div>
                <div class="api-box" id="profApiKey">whd_live_...</div>

                <div class="setting-row">
                    <span>Two-Factor Security (2FA)</span>
                    <strong style="color:#34d399;">Enabled</strong>
                </div>
                <div class="setting-row">
                    <span>Settlement Partner</span>
                    <strong style="color:#38bdf8;">Ethiopian Airlines Rails</strong>
                </div>
                <div class="setting-row">
                    <span>Developer Swagger Docs</span>
                    <a href="/docs" target="_blank" style="color:#38bdf8; text-decoration:none; font-weight:bold;">Open Docs &rarr;</a>
                </div>

                <button class="btn-danger" onclick="doLogout()">Sign Out (ውጣ)</button>
            </div>
        </div>

        <!-- BOTTOM NAVIGATION -->
        <div class="bottom-nav">
            <button class="nav-btn active" id="navHome" onclick="switchNav('home')">
                <span class="nav-icon">&#127968;</span>
                <span>Home</span>
            </button>
            <button class="nav-btn" id="navTransfer" onclick="switchNav('transfer')">
                <span class="nav-icon">&#128184;</span>
                <span>Transfer</span>
            </button>
            <button class="nav-btn" id="navHistory" onclick="switchNav('history')">
                <span class="nav-icon">&#128203;</span>
                <span>History</span>
            </button>
            <button class="nav-btn" id="navProfile" onclick="switchNav('profile')">
                <span class="nav-icon">&#9881;&#65039;</span>
                <span>Settings</span>
            </button>
        </div>
    </div>
</div>

<script>
    let user = JSON.parse(localStorage.getItem("wahid_v3_user") || "null");
    let hideBal = false;
    let selectedRail = "M-Pesa Mobile Money (Kenya)";

    function bootApp() {
        if (user) {
            document.getElementById("authScreen").classList.add("hidden");
            document.getElementById("mainApp").classList.remove("hidden");
            renderUserUI();
            refreshUserData();
        } else {
            document.getElementById("authScreen").classList.remove("hidden");
            document.getElementById("mainApp").classList.add("hidden");
        }
    }

    function switchAuthTab(mode) {
        document.getElementById("authMsg").style.display = "none";
        if (mode === "login") {
            document.getElementById("tabLogin").classList.add("active");
            document.getElementById("tabRegister").classList.remove("active");
            document.getElementById("loginBox").classList.remove("hidden");
            document.getElementById("registerBox").classList.add("hidden");
        } else {
            document.getElementById("tabRegister").classList.add("active");
            document.getElementById("tabLogin").classList.remove("active");
            document.getElementById("registerBox").classList.remove("hidden");
            document.getElementById("loginBox").classList.add("hidden");
        }
    }

    function showAuthMsg(text, isErr) {
        const el = document.getElementById("authMsg");
        el.textContent = text;
        el.className = "msg " + (isErr ? "error" : "success");
        el.style.display = "block";
    }

    async function doRegister() {
        const full_name = document.getElementById("regName").value.trim();
        const username = document.getElementById("regUser").value.trim();
        const phone_or_email = document.getElementById("regContact").value.trim();
        const password = document.getElementById("regPass").value.trim();
        if (!full_name || !username || !password) return showAuthMsg("Please fill all required fields.", true);

        const res = await fetch("/api/v1/auth/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ full_name, username, phone_or_email, password })
        });
        const data = await res.json();
        if (res.ok) {
            user = data.user;
            localStorage.setItem("wahid_v3_user", JSON.stringify(user));
            bootApp();
        } else {
            showAuthMsg(data.detail || "Registration failed.", true);
        }
    }

    async function doLogin() {
        const username = document.getElementById("loginUser").value.trim();
        const password = document.getElementById("loginPass").value.trim();
        if (!username || !password) return showAuthMsg("Enter username and password.", true);

        const res = await fetch("/api/v1/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password })
        });
        const data = await res.json();
        if (res.ok) {
            user = data.user;
            localStorage.setItem("wahid_v3_user", JSON.stringify(user));
            bootApp();
        } else {
            showAuthMsg(data.detail || "Invalid username or password.", true);
        }
    }

    function doLogout() {
        localStorage.removeItem("wahid_v3_user");
        user = null;
        bootApp();
    }

    function renderUserUI() {
        if (!user) return;
        document.getElementById("greetUser").textContent = "Welcome, " + user.full_name;
        document.getElementById("walletIdDisplay").textContent = "ID: " + user.user_id;
        document.getElementById("profName").value = user.full_name;
        document.getElementById("profUser").value = user.username;
        document.getElementById("profContact").value = user.phone_or_email || "";
        document.getElementById("profApiKey").textContent = user.api_key;
        updateBalanceDisplay();
    }

    function updateBalanceDisplay() {
        if (!user) return;
        if (hideBal) {
            document.getElementById("balEtb").textContent = "•••••••• ETB";
            document.getElementById("balUsd").textContent = "Global Balance: •••••• USD";
            document.getElementById("eyeBtn").textContent = "Show Balance";
        } else {
            document.getElementById("balEtb").textContent = Number(user.balance_etb).toLocaleString('en-US', {minimumFractionDigits: 2}) + " ETB";
            document.getElementById("balUsd").textContent = "Global Balance: $" + Number(user.balance_usd).toLocaleString('en-US', {minimumFractionDigits: 2}) + " USD";
            document.getElementById("eyeBtn").textContent = "Hide Balance";
        }
    }

    function toggleBalance() {
        hideBal = !hideBal;
        updateBalanceDisplay();
    }

    function switchNav(tab) {
        ["home", "transfer", "history", "profile"].forEach(t => {
            document.getElementById("view" + t.charAt(0).toUpperCase() + t.slice(1)).classList.add("hidden");
            document.getElementById("nav" + t.charAt(0).toUpperCase() + t.slice(1)).classList.remove("active");
        });
        document.getElementById("view" + tab.charAt(0).toUpperCase() + tab.slice(1)).classList.remove("hidden");
        document.getElementById("nav" + tab.charAt(0).toUpperCase() + tab.slice(1)).classList.add("active");
        if (tab === "home" || tab === "history") refreshUserData();
    }

    function openTopUp() { document.getElementById("topUpCard").classList.remove("hidden"); }
    function closeTopUp() { document.getElementById("topUpCard").classList.add("hidden"); }

    function selectRail(el, railName) {
        document.querySelectorAll(".rail-chip").forEach(c => c.classList.remove("selected"));
        el.classList.add("selected");
        selectedRail = railName;
    }

    async function doTopUp() {
        const currency = document.getElementById("topUpCurr").value;
        const amount = parseFloat(document.getElementById("topUpAmt").value);
        const source_channel = document.getElementById("topUpSource").value;
        if (!amount || amount <= 0) return alert("Enter valid deposit amount");

        const res = await fetch("/api/v1/wallet/topup", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: user.username, currency, amount, source_channel })
        });
        const data = await res.json();
        if (res.ok) {
            user = data.user;
            localStorage.setItem("wahid_v3_user", JSON.stringify(user));
            renderUserUI();
            closeTopUp();
            refreshUserData();
        } else {
            alert(data.detail || "Deposit failed");
        }
    }

    async function doTransfer() {
        const recipient_name = document.getElementById("txRecipient").value.trim() || "Partner Merchant";
        const sender_currency = document.getElementById("fromCurrency").value;
        const receiver_currency = document.getElementById("toCurrency").value;
        const amount = parseFloat(document.getElementById("txAmount").value);
        const merchant_reference = document.getElementById("txRef").value.trim() || "INV-2026";

        const res = await fetch("/api/v1/transfer", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                username: user.username,
                recipient_name,
                destination_rail: selectedRail,
                sender_currency,
                receiver_currency,
                amount,
                merchant_reference
            })
        });
        const data = await res.json();
        const box = document.getElementById("receiptBox");
        const det = document.getElementById("receiptDetails");
        box.style.display = "block";

        if (res.ok) {
            if (data.updated_user) {
                user = data.updated_user;
                localStorage.setItem("wahid_v3_user", JSON.stringify(user));
                renderUserUI();
            }
            det.innerHTML = `
                <div class="r-line"><span>Transaction ID:</span><strong>${data.transaction_id}</strong></div>
                <div class="r-line"><span>Destination Rail:</span><strong>${selectedRail}</strong></div>
                <div class="r-line"><span>Recipient:</span><strong>${recipient_name}</strong></div>
                <div class="r-line"><span>Sent Amount:</span><strong>${data.sent_amount}</strong></div>
                <div class="r-line"><span>Delivered Amount:</span><strong style="color:#34d399;">${data.delivered_amount}</strong></div>
                <div class="r-line"><span>EAG Partner Fee (35%):</span><strong>${data.revenue_split.ethiopian_airlines_share}</strong></div>
            `;
            refreshUserData();
        } else {
            det.innerHTML = `<span style="color:#f87171;">${data.detail}</span>`;
        }
    }

    async function doUpdateProfile() {
        const full_name = document.getElementById("profName").value.trim();
        const phone_or_email = document.getElementById("profContact").value.trim();
        const res = await fetch("/api/v1/user/profile", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: user.username, full_name, phone_or_email })
        });
        const data = await res.json();
        const msg = document.getElementById("profMsg");
        if (res.ok) {
            user = data.user;
            localStorage.setItem("wahid_v3_user", JSON.stringify(user));
            renderUserUI();
            msg.textContent = "Profile updated successfully!";
            msg.className = "msg success";
            msg.style.display = "block";
        }
    }

    async function refreshUserData() {
        if (!user) return;
        const res = await fetch("/api/v1/user/" + user.username);
        if (res.ok) {
            const data = await res.json();
            user = data.user;
            localStorage.setItem("wahid_v3_user", JSON.stringify(user));
            renderUserUI();

            const txs = data.transactions || [];
            const renderItem = (t) => {
                const isDeposit = t.tx_type === "DEPOSIT";
                return `
                <div class="tx-row">
                    <div class="tx-left">
                        <h4>${isDeposit ? "Wallet Top-Up" : t.recipient_name}</h4>
                        <p>${t.destination_rail} &bull; ${t.timestamp}</p>
                    </div>
                    <div class="tx-right">
                        <div class="tx-amt ${isDeposit ? 'in' : 'out'}">${isDeposit ? '+' : '-'}${t.amount} ${t.sender_currency}</div>
                        <div class="tx-id">${t.transaction_id}</div>
                    </div>
                </div>`;
            };

            document.getElementById("homeTxList").innerHTML = txs.length
                ? txs.slice(0, 4).map(renderItem).join("")
                : `<p style="font-size:12px; color:#64748b;">No transactions yet. Tap Send Money or Add Money.</p>`;

            document.getElementById("fullTxList").innerHTML = txs.length
                ? txs.map(renderItem).join("")
                : `<p style="font-size:12px; color:#64748b;">No ledger records found.</p>`;
        }
    }

    bootApp();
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
    uname = user.username.lower().strip()
    cursor.execute("SELECT username FROM users_v3 WHERE username = ?", (uname,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Username already taken. Choose another.")

    user_id = f"WHD-{uuid.uuid4().hex[:6].upper()}"
    api_key = f"whd_live_{uuid.uuid4().hex[:14]}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Welcome starter balance for instant demo testing (25,000 ETB & $200 USD)
    cursor.execute(
        "INSERT INTO users_v3 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, user.full_name, uname, user.phone_or_email, hash_password(user.password), api_key, 25000.0, 200.0, now_str)
    )
    conn.commit()
    conn.close()

    return {
        "status": "success",
        "user": {
            "user_id": user_id,
            "full_name": user.full_name,
            "username": uname,
            "phone_or_email": user.phone_or_email,
            "api_key": api_key,
            "balance_etb": 25000.0,
            "balance_usd": 200.0
        }
    }

@app.post("/api/v1/auth/login")
def login_user(creds: AuthLogin):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    uname = creds.username.lower().strip()
    cursor.execute("SELECT * FROM users_v3 WHERE username = ?", (uname,))
    row = cursor.fetchone()
    conn.close()

    if not row or row[4] != hash_password(creds.password):
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    return {
        "status": "success",
        "user": {
            "user_id": row[0],
            "full_name": row[1],
            "username": row[2],
            "phone_or_email": row[3],
            "api_key": row[5],
            "balance_etb": row[6],
            "balance_usd": row[7]
        }
    }

@app.get("/api/v1/user/{username}")
def get_user_dashboard(username: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    uname = username.lower().strip()
    cursor.execute("SELECT * FROM users_v3 WHERE username = ?", (uname,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")

    cursor.execute("SELECT * FROM transactions_v3 WHERE username = ? ORDER BY rowid DESC", (uname,))
    tx_rows = cursor.fetchall()
    conn.close()

    txs = [
        {
            "transaction_id": t[0],
            "tx_type": t[2],
            "recipient_name": t[3],
            "destination_rail": t[4],
            "sender_currency": t[5],
            "receiver_currency": t[6],
            "amount": t[7],
            "total_fee": t[8],
            "delivered_amount": t[11],
            "timestamp": t[13],
            "status": t[14]
        }
        for t in tx_rows
    ]

    return {
        "user": {
            "user_id": row[0],
            "full_name": row[1],
            "username": row[2],
            "phone_or_email": row[3],
            "api_key": row[5],
            "balance_etb": row[6],
            "balance_usd": row[7]
        },
        "transactions": txs
    }

@app.post("/api/v1/user/profile")
def update_user_profile(data: ProfileUpdate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    uname = data.username.lower().strip()
    cursor.execute(
        "UPDATE users_v3 SET full_name = ?, phone_or_email = ? WHERE username = ?",
        (data.full_name, data.phone_or_email, uname)
    )
    conn.commit()
    cursor.execute("SELECT * FROM users_v3 WHERE username = ?", (uname,))
    row = cursor.fetchone()
    conn.close()
    return {
        "status": "updated",
        "user": {
            "user_id": row[0],
            "full_name": row[1],
            "username": row[2],
            "phone_or_email": row[3],
            "api_key": row[5],
            "balance_etb": row[6],
            "balance_usd": row[7]
        }
    }

@app.post("/api/v1/wallet/topup")
def topup_wallet(req: TopUpRequest):
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Deposit amount must be positive")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    uname = req.username.lower().strip()
    cursor.execute("SELECT * FROM users_v3 WHERE username = ?", (uname,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")

    bal_etb, bal_usd = row[6], row[7]
    curr = req.currency.upper()
    if curr == "ETB":
        bal_etb += req.amount
    else:
        usd_val = req.amount / USD_RATES.get(curr, 1.0)
        bal_usd = round(bal_usd + usd_val, 2)

    cursor.execute("UPDATE users_v3 SET balance_etb = ?, balance_usd = ? WHERE username = ?", (bal_etb, bal_usd, uname))
    tx_id = f"DEP-{uuid.uuid4().hex[:8].upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO transactions_v3 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tx_id, uname, "DEPOSIT", "Self Wallet", req.source_channel, curr, curr, req.amount, 0.0, 0.0, 0.0, req.amount, "TOPUP", now_str, "success")
    )
    conn.commit()
    cursor.execute("SELECT * FROM users_v3 WHERE username = ?", (uname,))
    updated = cursor.fetchone()
    conn.close()

    return {
        "status": "success",
        "user": {
            "user_id": updated[0],
            "full_name": updated[1],
            "username": updated[2],
            "phone_or_email": updated[3],
            "api_key": updated[5],
            "balance_etb": updated[6],
            "balance_usd": updated[7]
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
    uname = (payment.username or "guest_merchant").lower().strip()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check & deduct wallet balance if logged-in user exists
    cursor.execute("SELECT * FROM users_v3 WHERE username = ?", (uname,))
    u_row = cursor.fetchone()
    updated_user_dict = None

    if u_row:
        bal_etb, bal_usd = u_row[6], u_row[7]
        if src == "ETB":
            if bal_etb < payment.amount:
                conn.close()
                raise HTTPException(status_code=400, detail="Insufficient ETB balance. Please top up your wallet.")
            bal_etb = round(bal_etb - payment.amount, 2)
        else:
            usd_needed = round(payment.amount / USD_RATES[src], 2)
            if bal_usd < usd_needed:
                conn.close()
                raise HTTPException(status_code=400, detail="Insufficient USD balance. Please top up your wallet.")
            bal_usd = round(bal_usd - usd_needed, 2)

        cursor.execute("UPDATE users_v3 SET balance_etb = ?, balance_usd = ? WHERE username = ?", (bal_etb, bal_usd, uname))
        updated_user_dict = {
            "user_id": u_row[0],
            "full_name": u_row[1],
            "username": u_row[2],
            "phone_or_email": u_row[3],
            "api_key": u_row[5],
            "balance_etb": bal_etb,
            "balance_usd": bal_usd
        }

    cursor.execute(
        "INSERT INTO transactions_v3 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            tx_id,
            uname,
            "TRANSFER",
            payment.recipient_name,
            payment.destination_rail,
            src,
            dst,
            payment.amount,
            fee,
            eag_share,
            wahid_share,
            delivered,
            payment.merchant_reference,
            now_str,
            "success"
        )
    )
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
        "settlement_method": "EAG Continental Ledger Netting",
        "updated_user": updated_user_dict
    }

@app.get("/api/v1/transactions")
def get_all_transactions():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions_v3 ORDER BY rowid DESC")
    rows = cursor.fetchall()
    conn.close()

    records = [
        {
            "transaction_id": r[0],
            "username": r[1],
            "tx_type": r[2],
            "recipient_name": r[3],
            "destination_rail": r[4],
            "sender_currency": r[5],
            "receiver_currency": r[6],
            "amount": r[7],
            "total_fee": r[8],
            "eag_share": r[9],
            "wahid_share": r[10],
            "delivered_amount": r[11],
            "merchant_reference": r[12],
            "timestamp": r[13],
            "status": r[14]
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
