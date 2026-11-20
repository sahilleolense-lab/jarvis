import sqlite3
import json
import time
import os
import re
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Conversations & Messages
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        model TEXT,
        tool_used TEXT,
        tool_output TEXT,
        latency_ms REAL,
        timestamp REAL NOT NULL
    )
    """)

    # 2. Memories / Key-Value Knowledge Store
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS memories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT UNIQUE NOT NULL,
        value TEXT NOT NULL,
        category TEXT DEFAULT 'general',
        created_at REAL NOT NULL,
        updated_at REAL NOT NULL
    )
    """)

    # 3. Command & Tool Execution Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS command_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        command TEXT NOT NULL,
        tool_name TEXT NOT NULL,
        params_json TEXT,
        status TEXT NOT NULL,
        output TEXT,
        execution_time_ms REAL,
        timestamp REAL NOT NULL
    )
    """)

    # 4. Protocols (Automation Sequences)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS protocols (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        steps_json TEXT NOT NULL,
        is_active INTEGER DEFAULT 1
    )
    """)

    # 5. Business Leads (Google Maps & Web Scraper Vault)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS business_leads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        zip_code TEXT NOT NULL,
        category TEXT NOT NULL,
        name TEXT NOT NULL,
        address TEXT,
        phone TEXT,
        website TEXT,
        emails_json TEXT,
        socials_json TEXT,
        google_maps_url TEXT,
        description TEXT,
        rating REAL DEFAULT 0.0,
        employee_count TEXT DEFAULT 'Undisclosed',
        employee_range TEXT DEFAULT 'Undisclosed',
        has_website INTEGER DEFAULT 0,
        scraped_at REAL NOT NULL
    )
    """)

    # 6. Mass Email Campaigns
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS campaigns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        target_zip TEXT,
        target_category TEXT,
        target_audience TEXT DEFAULT 'all',
        subject_template TEXT NOT NULL,
        body_template TEXT NOT NULL,
        total_targets INTEGER DEFAULT 0,
        sent_count INTEGER DEFAULT 0,
        failed_count INTEGER DEFAULT 0,
        dry_run INTEGER DEFAULT 1,
        status TEXT DEFAULT 'completed',
        created_at REAL NOT NULL,
        completed_at REAL
    )
    """)

    # 7. Mass Email Audit Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS email_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        campaign_id INTEGER,
        lead_id INTEGER,
        business_name TEXT NOT NULL,
        recipient_email TEXT NOT NULL,
        subject TEXT NOT NULL,
        body_preview TEXT,
        status TEXT NOT NULL,
        error_message TEXT,
        dispatched_at REAL NOT NULL,
        FOREIGN KEY(campaign_id) REFERENCES campaigns(id)
    )
    """)

    # Populate Default Memories
    defaults = [
        ("user_title", "Mr. Stark", "profile"),
        ("ai_persona", "J.A.R.V.I.S. (Just A Rather Very Intelligent System)", "system"),
        ("security_clearance", "Level Alpha-01", "security"),
        ("favorite_music", "AC/DC - Back in Black", "preferences"),
        ("base_location", "Malibu Point 10880, 90265", "location"),
        ("armor_status", "Mark LXXXV Nanotech Assembly primed", "armor")
    ]
    for key, val, cat in defaults:
        cursor.execute("""
        INSERT OR IGNORE INTO memories (key, value, category, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?)
        """, (key, val, cat, time.time(), time.time()))

    # Populate Default Protocols
    protocols = [
        ("house_party", "House Party Protocol", "Activate all auxiliary system monitors and display status across screens", json.dumps([
            {"action": "telemetry", "param": "full_scan"},
            {"action": "say", "param": "House Party Protocol engaged. All auxiliary diagnostic nodes reporting online."}
        ])),
        ("clean_slate", "Clean Slate Protocol", "Purge temporary caches and memory buffers", json.dumps([
            {"action": "purge_cache", "param": "temp"},
            {"action": "say", "param": "Clean Slate completed, sir. Volatile memory recycled."}
        ])),
        ("defense_grid", "Defense Matrix", "Verify network security and shield local endpoints", json.dumps([
            {"action": "security_check", "param": "ports"},
            {"action": "say", "param": "Defense perimeter 100% fortified. Local ports secured."}
        ])),
        ("overclock", "Overclock Core", "Maximize compute matrix throughput", json.dumps([
            {"action": "set_frequency", "param": "max"},
            {"action": "say", "param": "Neural processing matrix unthrottled. Ready for heavy computations, sir."}
        ]))
    ]
    for name, title, desc, steps in protocols:
        cursor.execute("""
        INSERT OR IGNORE INTO protocols (name, title, description, steps_json)
        VALUES (?, ?, ?, ?)
        """, (name, title, desc, steps))

    conn.commit()
    conn.close()

    try:
        purge_invalid_business_leads()
    except Exception:
        pass

def log_message(session_id: str, role: str, content: str, model: str = None, tool_used: str = None, tool_output: str = None, latency_ms: float = 0.0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO conversations (session_id, role, content, model, tool_used, tool_output, latency_ms, timestamp)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (session_id, role, content, model, tool_used, tool_output, latency_ms, time.time()))
    conn.commit()
    conn.close()

def get_recent_messages(limit: int = 30) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM conversations ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]

def save_memory(key: str, value: str, category: str = "general"):
    conn = get_connection()
    cursor = conn.cursor()
    now = time.time()
    cursor.execute("""
    INSERT INTO memories (key, value, category, created_at, updated_at)
    VALUES (?, ?, ?, ?, ?)
    ON CONFLICT(key) DO UPDATE SET value = excluded.value, category = excluded.category, updated_at = excluded.updated_at
    """, (key.strip().lower(), value.strip(), category.strip().lower(), now, now))
    conn.commit()
    conn.close()

def get_memory(key: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM memories WHERE LOWER(key) = LOWER(?)", (key.strip(),))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def delete_memory(key: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM memories WHERE LOWER(key) = LOWER(?)", (key.strip(),))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def search_memories(query: str) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    pattern = f"%{query.strip().lower()}%"
    cursor.execute("""
    SELECT * FROM memories 
    WHERE LOWER(key) LIKE ? OR LOWER(value) LIKE ? OR LOWER(category) LIKE ?
    ORDER BY updated_at DESC
    """, (pattern, pattern, pattern))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_all_memories() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM memories ORDER BY category, key")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def log_command(command: str, tool_name: str, params: Any, status: str, output: str, exec_time_ms: float):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO command_logs (command, tool_name, params_json, status, output, execution_time_ms, timestamp)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (command, tool_name, json.dumps(params) if params else "{}", status, str(output), exec_time_ms, time.time()))
    conn.commit()
    conn.close()

def get_protocols() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM protocols WHERE is_active = 1")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

US_STATES = {
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN","IA",
    "KS","KY","LA","ME","MD","MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ",
    "NM","NY","NC","ND","OH","OK","OR","PA","RI","SC","SD","TN","TX","UT","VT",
    "VA","WA","WV","WI","WY"
}

def is_valid_business_name(name: str, category: str = "", city: str = "", zip_code: str = "") -> bool:
    """Strict validation for business establishment names."""
    if not name:
        return False
    nm = name.strip().strip("'\"`")
    nm = re.sub(r"[\s\-_|:;,./]+$", "", nm).strip()
    if len(nm) < 3 or len(nm) > 65:
        return False

    nm_lower = nm.lower()

    if nm.endswith("...") or nm.endswith("…") or nm_lower.endswith(" by") or nm_lower.endswith(" and") or nm_lower.endswith(" or") or nm_lower.endswith(" of"):
        return False

    if nm.upper() in US_STATES:
        return False
    if city and nm_lower == city.lower().strip():
        return False

    # Avoid composite multiple business lists unless corporate designator
    if "," in nm:
        after_comma = nm.split(",", 1)[1].strip().lower()
        if not any(after_comma.startswith(corp) for corp in ["inc", "llc", "ltd", "co", "corp", "group", "md", "dds", "dmd", "pllc"]):
            return False

    blacklist_prefixes = [
        "reviews on", "reviews for", "reviews of", "reviews in", "ratings and reviews", "review of",
        "top 10", "the 10 best", "10 best", "best 10", "the best 10", "best hotels", "best restaurants",
        "find ", "explore ", "search for", "what are people saying", "see more", "member directory",
        "state of ", "human services", "waste & recycling", "village of", "city of", "up to ",
        "hotels from", "cars for sale", "used cars for sale", "used car dealers", "intelligence dossier",
        "empirical foundations", "comprehensive telemetry", "the technical and operational",
        "i called", "we called", "i visited", "we visited", "this is a review", "very friendly",
        "local walk-in", "dental pain?", "best emergency dentist", "restaurants in", "dentists in",
        "plumbers in", "affordable auto", "car repair near", "plumber near", "plumbing services",
        "tire installers near", "midas stores near", "landline providers in", "contact information",
        "idhs:", "lake in the hills plumbers", "urgent dental care near", "a/c contractors near",
        "compare the top", "compare top", "compare prices", "looking for", "welcome to", "free quote",
        "last updated", "updated ", "category:", "category ", "best architects", "best pest control",
        "pest control in", "architects in", "pest control for", "exterminators in"
    ]
    for pref in blacklist_prefixes:
        if nm_lower.startswith(pref) or f" {pref}" in nm_lower:
            return False

    blacklist_contains = [
        "yelp", "tripadvisor", "hotelplanner", "priceline", "expedia", "booking.com", "hotels.com",
        "duckduckgo", "more info", "best price guarantee", "limited-time", "deals + discounts",
        "compare prices", "free cancellation", "schedule an appointment", "new patients welcome",
        "office locator", "services locator", "warehouse", "click here", "read more", "same-day appointments",
        "hotel offer", "near you", "near me", "in my area", "for sale in", "located at", "last updated",
        "better business bureau", "bbb.org", "chamber of commerce", "homeowners association", "city hall",
        "mapquest", "yellow pages", "yellowpages", "yp.com", "the real yp", "superpages", "dexknows",
        "angi", "angieslist", "thumbtack", "houzz", "homeadvisor", "porch.com", "nextdoor", "category:"
    ]
    for term in blacklist_contains:
        if term in nm_lower:
            return False

    if "zip code" in nm_lower or "zipcode" in nm_lower or (zip_code and str(zip_code) in nm):
        return False
    if re.match(r"^(?:hotels?|motels?|restaurants?|plumbers?|auto repair|dentists?|doctors?|cars?|lawyers?|services?|architects?|pest control|exterminators?)\s+(?:in|near|around|for)\s+", nm_lower):
        return False

    generic_words = [
        "plumbers", "plumbing", "hotels", "cars", "restaurants", "dentists", "full dental",
        "local plumbing", "coffee shops provider", "best coffee & cafe", "services", "auto repair",
        "architects", "architecture", "pest control", "exterminators", "pest control services",
        "pest control agencies", "architectural services", "mapquest"
    ]
    if nm_lower in generic_words:
        return False

    return True

def purge_invalid_business_leads() -> int:
    """Purge any existing leads in SQLite whose names match aggregator headers, ad copy, or review phrases."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, category, zip_code FROM business_leads")
    rows = cursor.fetchall()
    to_delete = []
    for r in rows:
        lead_id = r["id"]
        nm = r["name"]
        cat = r["category"]
        zp = r["zip_code"]
        if not is_valid_business_name(nm, category=cat, zip_code=zp):
            to_delete.append(lead_id)
            
    if to_delete:
        cursor.execute(f"DELETE FROM business_leads WHERE id IN ({','.join(['?']*len(to_delete))})", to_delete)
        conn.commit()
    conn.close()
    return len(to_delete)

def save_business_lead(lead: Dict[str, Any]) -> int:
    biz_name = lead.get("name", "Unknown Business").strip()
    biz_name = re.sub(r"\s+[|\-–—]\s+(?:The Real Yellow Pages®?|YP\.com|Yellow Pages|The Real YP).*$", "", biz_name, flags=re.I).strip()
    biz_name = re.sub(r"[\s\-_|:;,./]+$", "", biz_name).strip()
    if not is_valid_business_name(biz_name, category=lead.get("category", ""), zip_code=lead.get("zip_code", "")):
        return -1

    conn = get_connection()
    cursor = conn.cursor()
    emails = json.dumps(lead.get("emails", [])) if isinstance(lead.get("emails"), list) else lead.get("emails", "[]")
    socials = json.dumps(lead.get("socials", {})) if isinstance(lead.get("socials"), dict) else lead.get("socials", "{}")
    now = time.time()
    
    website_val = lead.get("website", "").strip()
    has_website = 1 if (lead.get("has_website") is True or (website_val and website_val.startswith("http"))) else 0
    employee_count = str(lead.get("employee_count") or ("Undisclosed" if has_website else "No Website / Map Only")).strip()
    employee_range = str(lead.get("employee_range") or ("Undisclosed" if has_website else "No Website")).strip()

    phone_val = lead.get("phone", "").strip()
    digits = re.sub(r'\D', '', phone_val)
    if digits and len(set(digits)) <= 2 and len(digits) >= 7:
        phone_val = "Available via Maps"

    cursor.execute("""
    INSERT INTO business_leads (
        zip_code, category, name, address, phone, website,
        emails_json, socials_json, google_maps_url, description, rating,
        employee_count, employee_range, has_website, scraped_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        lead.get("zip_code", "").strip(),
        lead.get("category", "").strip(),
        biz_name,
        lead.get("address", "").strip(),
        phone_val,
        website_val,
        emails,
        socials,
        lead.get("google_maps_url", "").strip(),
        lead.get("description", "").strip(),
        float(lead.get("rating", 0.0) or 0.0),
        employee_count,
        employee_range,
        has_website,
        now
    ))
    lead_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return lead_id

def get_business_leads(
    zip_code: Optional[str] = None,
    category: Optional[str] = None,
    has_website: Optional[bool] = None,
    employee_range: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM business_leads WHERE 1=1"
    params = []
    if zip_code:
        query += " AND zip_code = ?"
        params.append(zip_code.strip())
    if category:
        query += " AND LOWER(category) LIKE ?"
        params.append(f"%{category.strip().lower()}%")
    if has_website is not None:
        query += " AND has_website = ?"
        params.append(1 if has_website else 0)
    if employee_range:
        query += " AND LOWER(employee_range) = ?"
        params.append(employee_range.strip().lower())
    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()
    conn.close()
    results = []
    for r in rows:
        d = dict(r)
        try:
            d["emails"] = json.loads(d.get("emails_json") or "[]")
        except Exception:
            d["emails"] = []
        try:
            d["socials"] = json.loads(d.get("socials_json") or "{}")
        except Exception:
            d["socials"] = {}
        # Ensure backward-compatible defaults for existing records
        if "has_website" not in d or d["has_website"] is None:
            d["has_website"] = bool(d.get("website") and str(d.get("website")).startswith("http"))
        else:
            d["has_website"] = bool(d["has_website"])
        if not d.get("employee_count"):
            d["employee_count"] = "Undisclosed" if d["has_website"] else "No Website / Map Only"
        if not d.get("employee_range"):
            d["employee_range"] = "Undisclosed" if d["has_website"] else "No Website"
        results.append(d)
    return results

def delete_business_lead(lead_id: int) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM business_leads WHERE id = ?", (lead_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def clear_business_leads(zip_code: Optional[str] = None) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    if zip_code:
        cursor.execute("DELETE FROM business_leads WHERE zip_code = ?", (zip_code.strip(),))
    else:
        cursor.execute("DELETE FROM business_leads")
    count = cursor.rowcount
    conn.commit()
    conn.close()
    return count

# ==================== CAMPAIGN & SMTP MANAGEMENT ====================

def create_campaign(data: Dict[str, Any]) -> int:
    """Create a new mass email outreach campaign record."""
    conn = get_connection()
    cursor = conn.cursor()
    now = time.time()
    cursor.execute("""
    INSERT INTO campaigns (
        name, target_zip, target_category, target_audience,
        subject_template, body_template, total_targets,
        sent_count, failed_count, dry_run, status, created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("name", f"Campaign {int(now)}"),
        data.get("target_zip", ""),
        data.get("target_category", ""),
        data.get("target_audience", "all"),
        data.get("subject_template", ""),
        data.get("body_template", ""),
        int(data.get("total_targets", 0)),
        int(data.get("sent_count", 0)),
        int(data.get("failed_count", 0)),
        1 if data.get("dry_run", True) else 0,
        data.get("status", "in_progress"),
        now
    ))
    campaign_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return campaign_id

def update_campaign_stats(campaign_id: int, sent_count: int, failed_count: int, status: str = "completed") -> None:
    """Update sent/failed tallies and completion time for a campaign."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE campaigns 
    SET sent_count = ?, failed_count = ?, status = ?, completed_at = ?
    WHERE id = ?
    """, (sent_count, failed_count, status, time.time(), campaign_id))
    conn.commit()
    conn.close()

def log_email_dispatch(data: Dict[str, Any]) -> int:
    """Record an individual email transmission event in the audit trail."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO email_logs (
        campaign_id, lead_id, business_name, recipient_email,
        subject, body_preview, status, error_message, dispatched_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("campaign_id"),
        data.get("lead_id"),
        data.get("business_name", ""),
        data.get("recipient_email", ""),
        data.get("subject", ""),
        data.get("body_preview", "")[:300],
        data.get("status", "sent"),
        data.get("error_message", ""),
        time.time()
    ))
    log_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return log_id

def get_campaigns(limit: int = 25) -> List[Dict[str, Any]]:
    """Retrieve historical outreach campaigns."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM campaigns ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_campaign_details(campaign_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a single campaign with audit logs."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    camp = dict(row)
    cursor.execute("SELECT * FROM email_logs WHERE campaign_id = ? ORDER BY id ASC", (campaign_id,))
    logs = cursor.fetchall()
    conn.close()
    camp["logs"] = [dict(l) for l in logs]
    return camp

def get_campaign_logs(campaign_id: int, limit: int = 100) -> List[Dict[str, Any]]:
    """Retrieve email logs for a specific campaign."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM email_logs WHERE campaign_id = ? ORDER BY id ASC LIMIT ?", (campaign_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_smtp_settings() -> Dict[str, Any]:
    """Retrieve stored SMTP credentials from memory vault (defaults to safe simulation mode)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM memories WHERE key LIKE 'smtp_%'")
    rows = cursor.fetchall()
    conn.close()
    settings = {
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "smtp_user": "",
        "smtp_password": "",
        "smtp_sender_name": "Tony Stark | Stark Enterprises",
        "smtp_use_tls": True,
        "smtp_dry_run": True,
        "smtp_delay_seconds": 2.5
    }
    for r in rows:
        k = r["key"]
        v = r["value"]
        if k == "smtp_port":
            try: settings["smtp_port"] = int(v)
            except Exception: pass
        elif k in ["smtp_use_tls", "smtp_dry_run"]:
            settings[k] = (v.lower() in ["true", "1", "yes"])
        elif k == "smtp_delay_seconds":
            try: settings["smtp_delay_seconds"] = float(v)
            except Exception: pass
        else:
            settings[k] = v
    return settings

def save_smtp_settings(settings: Dict[str, Any]) -> None:
    """Save or update SMTP configuration in memories."""
    now = time.time()
    conn = get_connection()
    cursor = conn.cursor()
    for k, v in settings.items():
        key_name = k if k.startswith("smtp_") else f"smtp_{k}"
        cursor.execute("""
        INSERT INTO memories (key, value, category, created_at, updated_at)
        VALUES (?, ?, 'smtp_config', ?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
        """, (key_name, str(v), now, now))
    conn.commit()
    conn.close()

# Auto-initialize database on load
init_db()

