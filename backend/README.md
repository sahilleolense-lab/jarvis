# ⚡ J.A.R.V.I.S. Core Backend (`jarvis-backend`)

Autonomous Python FastAPI core, reasoning matrix, zero-API-cost directory scraping engine, SQLite memory vault, and mass cold email outreach engine for the **J.A.R.V.I.S. Mark LXXXV System**.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    API["FastAPI REST & WebSocket Layer (main.py)"] --> LLM["Autonomous Reasoning & Intent Matrix (llama_client.py)"]
    API --> SCRAPE["Zero-Cost Directory Scraper (tools_engine.py)"]
    API --> MAIL["Mass Cold Outreach Engine (email_engine.py)"]
    API --> DB["SQLite Memory Vault & Persistence (database.py)"]

    SCRAPE --> YP["Yellow Pages Directory Extractor"]
    SCRAPE --> MAPS["Google Maps Geocoding & Direct URL Pin Generator"]
    SCRAPE --> SITES["Deep Sub-Page Intelligence (/about, /contact, emails, headcount)"]

    MAIL --> TPL["Dynamic Variable Interpolation ({{business_name}}, {{city}}, {{employee_count}})"]
    MAIL --> SAFE["Anti-Spam Throttle (2.5s) & Dry-Run Simulation Vault"]
```

---

## 🚀 Key Modules

| Module | Description |
| :--- | :--- |
| **`main.py`** | FastAPI application entry point, routing, WebSocket telemetry streaming, and error handling. |
| **`llama_client.py`** | Multi-tier reasoning matrix, intent routers (search, lead gen, email campaigns), query synthesis, and British Butler vocal persona. |
| **`tools_engine.py`** | Real-time system telemetry (`psutil`), DuckDuckGo Lite search, Yellow Pages parsing, company headcount estimation, and macOS native speech synthesis (`say`). |
| **`email_engine.py`** | Mass cold email campaign dispatcher, dynamic templating, safe dry-run mode, anti-spam delay throttle (2.5s), and SQLite audit logging. |
| **`database.py`** | SQLite persistence layer managing conversations, permanent memories, protocols, business leads, campaigns, and email audit logs. |

---

## 📦 Prerequisites & Installation

### Prerequisites
- Python 3.9 or higher
- macOS (recommended for native speech synthesis via `say`, though compatible across Linux/Windows)

### Installation
```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/jarvis-backend.git
cd jarvis-backend

# 2. Create and activate a clean virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install production dependencies
pip install -r requirements.txt
```

---

## 🔌 Running the Server

Start the core backend server with Uvicorn:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

- **API Documentation (Swagger UI)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Alternative Redoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 📡 REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/chat` | Main conversational endpoint with intent routing, search synthesis, and Butler persona. |
| `GET` | `/api/status` | System health check and real-time hardware telemetry (CPU, RAM, Disk, Battery). |
| `GET` | `/api/leads` | Queries scraped business leads with optional category, zip, and website filters. |
| `DELETE`| `/api/leads` | Purges archived business leads from the database. |
| `GET` | `/api/campaigns/templates` | Retrieves pre-built cold outreach and homeowner shoutout templates. |
| `POST`| `/api/campaigns/preview` | Previews matching recipient audience, verified emails, and sample rendered copy. |
| `POST`| `/api/campaigns/dispatch` | Executes mass outreach campaign (simulation or live SMTP) with rate-limiting throttle. |
| `GET` | `/api/campaigns` | Lists historical outreach campaigns and transmission statistics. |
| `GET` | `/api/campaigns/{id}/logs` | Itemized transmission audit logs for a specific campaign. |
| `GET` | `/api/smtp/config` | Retrieves outbound SMTP settings (passwords masked). |
| `POST`| `/api/smtp/config` | Saves outbound SMTP credentials to SQLite vault. |
| `POST`| `/api/smtp/test` | Pings and authenticates remote SMTP server. |

---

## 🛡️ Security & Privacy Notice
- Real database records (`jarvis.db`) and runtime logs (`jarvis.log`) are ignored via `.gitignore` and are never committed to version control.
- Running without SMTP credentials safely defaults all outbound email dispatches to `🛡️ DRY-RUN / SIMULATION MODE`.
