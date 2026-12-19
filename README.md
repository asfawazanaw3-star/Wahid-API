# Wahid (ዋሕድ) — Unified Pan-African Payment API
**One API, One Africa**  
**Founder & Applicant:** Asfaw Azanaw Gebremichel (B.Ed. in Information Technology)  
**Challenge:** KAMA Startup Program — Ethiopian Airlines Group (Track 1A: EAG · 03)

## Overview
**Wahid** (Ge'ez for *"One"*) is a unified Pan-African Payment Orchestration REST API and Web App built with **Python (FastAPI)** and **SQLite**. It enables African businesses, e-commerce platforms, and partner airlines to collect and settle cross-border payments in local currencies (ETB, KES, NGN) by leveraging Ethiopian Airlines Group's existing continental banking and mobile money infrastructure.

## Core Prototype Capabilities (`main.py`)
- **Interactive Mobile Web App (`GET /`):** Ready-to-use mobile checkout and transfer interface.
- **Unified Cross-Border Transfer (`POST /api/v1/transfer`):** Processes local-to-local currency conversions and instant ledger settlements.
- **Automated Revenue Split:** Calculates the 2% transaction fee and allocates 35% to Ethiopian Airlines Group and 65% to Wahid.
- **Persistent SQLite Ledger (`GET /api/v1/transactions`):** Securely logs every cross-border payment record.
