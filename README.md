# 🤖 J.A.R.V.I.S. // Stark Industries Mark LXXXV System

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST%20%26%20WebSocket-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![SQLite](https://img.shields.io/badge/SQLite-Local_Vault-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](./Dockerfile)

> **Just A Rather Very Intelligent System**  
> An autonomous, full-stack AI assistant featuring a Cybernetic Holographic HUD, multi-tier reasoning engine, zero-API-cost Google Maps & Yellow Pages lead scraper, and an autonomous mass cold email campaign studio.

---

## 📸 Interface Preview

![J.A.R.V.I.S. Mark LXXXV HUD](screenshots/jarvis_capture_1789413920.png)

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph Client ["Client Tier (Holographic HUD)"]
        UI["Cybernetic HUD (index.html)"]
        VOICE["Web Audio & Speech Duplex"]
        SCRAPE_MODAL["Lead Scraper & Segregation Modal"]
        EMAIL_MODAL["Mass Outreach Campaign Studio"]
    end

    subgraph Server ["Core Backend Tier (Python FastAPI)"]
        API["FastAPI REST & WebSocket Layer (backend/main.py)"]
        ROUTER["Autonomous Intent Matrix (backend/llama_client.py)"]
        TOOLS["Telemetry & Scraping Engine (backend/tools_engine.py)"]
        OUTREACH["Cold Email Engine (backend/email_engine.py)"]
        VAULT["SQLite Memory Vault (backend/database.py)"]
    end

    subgraph Ext ["External Integrations (Zero Cost)"]
        MAPS["Google Maps Geocoding & Direct Pins"]
        YP["Yellow Pages Directory Extractor"]
        WEB["Deep Website Intelligence & Email Scrapers"]
        SMTP["Outbound SMTP Gateway / Safe Dry-Run Sandbox"]
    end

    UI <--> API
    VOICE <--> API
    SCRAPE_MODAL <--> API
    EMAIL_MODAL <--> API

    API --> ROUTER
    ROUTER --> TOOLS
    ROUTER --> OUTREACH
    ROUTER --> VAULT

    TOOLS --> MAPS
    TOOLS --> YP
    TOOLS --> WEB
    OUTREACH --> SMTP
    OUTREACH --> VAULT
```

---

## 📂 Repository Structure

```text
jarvis/
├── index.html              # Cybernetic Stark Mark LXXXV HUD Web Interface
├── README.md               # Complete System Documentation & Architecture Guide
├── .gitignore              # Production Security & File Hygiene Rules
├── screenshots/            # High-Resolution UI Captures and Previews
│   └── jarvis_capture_1789413920.png
└── backend/                # Core Python FastAPI Engine
    ├── main.py             # REST API Endpoints, WebSocket Streams & Static Routing
    ├── database.py         # SQLite Schema, Business Leads, Campaigns & Memories
    ├── email_engine.py     # Mass Cold Email Dispatcher, Templating & Rate Limiter
    ├── llama_client.py     # Autonomous Intent Routing & British Butler Persona
    ├── tools_engine.py     # System Telemetry, Yellow Pages & Maps Scraping Engine
    ├── requirements.txt    # Pinned Production Dependencies
    └── README.md           # Backend-Specific Subsystem Reference
```

---

## ⚡ Core Capabilities

### 1. 🎛️ Real-Time Telemetry Matrix
- Visual gauges for **CPU Core Loads**, **RAM Allocation**, **Disk Partitions**, and **Network Latency**.
- Sound effects: Stark suit chimes, diagnostic hums, and UI confirmation audio cues.

### 2. 🎙️ Full-Duplex Vocal Audio Engine
- **Voice Output**: Natural speech synthesis with British Butler persona and instant interruption (barge-in) handling.
- **Voice Input**: Hands-free voice recognition with live audio waveform animation.

### 3. 📍 Business Lead Generator & Scraper (`[📍 BIZ SCRAPER]`)
- **Zero API Cost**: Scrapes verified local businesses from **Google Maps** and **Yellow Pages**.
- **Accurate Headcount Estimation**: Industry-calibrated team size heuristics (arborists, handymen, contractors, healthcare, hospitality).
- **Website Segregation**: Isolates businesses with **Active Websites** from **Map-Only Prospects** (prime targets for outreach).

### 4. 📧 Mass Cold Email Outreach Engine (`[📧 MASS OUTREACH]`)
- **Dynamic Variable Templating**: Auto-substitutes `{{business_name}}`, `{{city}}`, `{{employee_count}}`, `{{website}}`, and `{{sender_name}}`.
- **Pre-Built Campaigns**: 1-click presets for **Tree Work**, **House Work / Handyman**, **Yellow Pages Lead Capture**, **Web Pitch**, and **Local SEO**.
- **Live Rendered Preview Card**: Select any target lead from a dropdown to review the exact personalized output before sending.
- **Safety Protocol**: Defaults to **Safe Dry-Run Simulation Mode** with a **2.5s anti-spam rate limiter**.

---

## 🚀 Quickstart & Setup

### 1. Setup Backend Environment
```bash
git clone https://github.com/sahilleolense-lab/jarvis.git
cd jarvis/backend

# Create and activate a clean virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Launch the Core Backend Server
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Open the Stark HUD Interface
Simply open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your web browser (or double-click `index.html`).

---

## 📡 REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/chat` | Main conversational endpoint with intent routing and query synthesis. |
| `GET` | `/api/status` | System telemetry (CPU, RAM, Disk, Battery) and core health diagnostics. |
| `GET` | `/api/leads` | Queries verified business leads with optional category, zip, and website filters. |
| `DELETE`| `/api/leads` | Purges archived business leads from the database. |
| `GET` | `/api/campaigns/templates` | Retrieves pre-built cold outreach and homeowner shoutout templates. |
| `POST`| `/api/campaigns/preview` | Previews matching recipient audience, verified emails, and sample rendered copy. |
| `POST`| `/api/campaigns/dispatch` | Executes mass outreach campaign (simulation or live SMTP) with rate limiting. |
| `GET` | `/api/campaigns` | Lists historical outreach campaigns and transmission statistics. |
| `GET` | `/api/campaigns/{id}/logs` | Itemized transmission audit logs for a specific campaign. |
| `GET` | `/api/smtp/config` | Retrieves outbound SMTP settings (passwords masked). |
| `POST`| `/api/smtp/config` | Saves outbound SMTP credentials to SQLite vault. |
| `POST`| `/api/smtp/test` | Pings and authenticates remote SMTP server. |

---

## 🛡️ Security & Privacy Notice
- Local database files (`jarvis.db`) and execution logs (`jarvis.log`) are strictly excluded via `.gitignore` and are never committed to version control.
- Running without SMTP credentials safely defaults all outbound email dispatches to `🛡️ DRY-RUN / SIMULATION MODE`.

---

## 📜 License
Distributed under the MIT License. Developed for Stark Industries autonomous workflows.
