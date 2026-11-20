import os
import asyncio
import time
import json
import csv
import io
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import (
    init_db, log_message, get_recent_messages,
    save_memory, delete_memory, get_memory, get_all_memories, get_protocols,
    save_business_lead, get_business_leads, delete_business_lead, clear_business_leads,
    get_campaigns, get_campaign_details, get_campaign_logs, get_smtp_settings, save_smtp_settings
)
from tools_engine import get_telemetry, execute_tool_by_name, scrape_businesses_by_zip, scrape_multi_industry_by_zip
from email_engine import (
    DEFAULT_TEMPLATES, preview_campaign_targets, dispatch_mass_campaign, send_single_email
)
from llama_client import get_ollama_status, generate_llm_response

app = FastAPI(title="J.A.R.V.I.S. Core Backend", version="1.0.0")

# Enable CORS for HUD frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    init_db()
    print(">> [J.A.R.V.I.S.] Core initialized. SQLite databases and protocols active.")

class ChatRequest(BaseModel):
    message: str
    mode: Optional[str] = "speed"  # "speed", "heavy", "auto"
    session_id: Optional[str] = "default_session"
    audio_enabled: Optional[bool] = True
    client_speaks: Optional[bool] = False

class MemoryRequest(BaseModel):
    key: str
    value: str
    category: Optional[str] = "general"

class ToolRequest(BaseModel):
    tool_name: str
    params: Optional[Dict[str, Any]] = {}

class ProtocolRequest(BaseModel):
    protocol_name: str

class ScraperRequest(BaseModel):
    category: str
    zip_code: str
    limit: Optional[int] = 10
    deep_scrape: Optional[bool] = True

class MultiIndustryScraperRequest(BaseModel):
    zip_code: str
    industries: Optional[List[str]] = None
    limit_per_industry: Optional[int] = 3
    deep_scrape: Optional[bool] = True

class CampaignPreviewRequest(BaseModel):
    category: Optional[str] = None
    zip_code: Optional[str] = None
    audience_filter: Optional[str] = "all"
    subject_template: Optional[str] = None
    body_template: Optional[str] = None

class CampaignDispatchRequest(BaseModel):
    campaign_name: Optional[str] = None
    subject_template: str
    body_template: str
    category: Optional[str] = None
    zip_code: Optional[str] = None
    audience_filter: Optional[str] = "all"
    force_dry_run: Optional[bool] = None
    max_recipients: Optional[int] = 50

class SmtpSettingsRequest(BaseModel):
    smtp_host: Optional[str] = "smtp.gmail.com"
    smtp_port: Optional[int] = 587
    smtp_user: Optional[str] = ""
    smtp_password: Optional[str] = ""
    smtp_sender_name: Optional[str] = "Tony Stark | Stark Enterprises"
    smtp_use_tls: Optional[bool] = True
    smtp_dry_run: Optional[bool] = True
    smtp_delay_seconds: Optional[float] = 2.5

class SmtpTestRequest(BaseModel):
    recipient_email: str

CANDIDATE_INDEX_PATHS = [
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "jarvis-frontend", "index.html")),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html")),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "index.html")),
]

@app.get("/")
async def serve_hud():
    for path in CANDIDATE_INDEX_PATHS:
        if os.path.exists(path):
            return FileResponse(path)
    return {"status": "online", "message": "J.A.R.V.I.S. Core Online (Frontend HUD deployed independently)"}

@app.get("/api/status")
async def get_system_status():
    ollama_info = await get_ollama_status()
    telemetry = get_telemetry()
    return {
        "status": "online",
        "system": "Mark LXXXV OS",
        "ollama": ollama_info,
        "telemetry": telemetry,
        "timestamp": time.time()
    }

@app.get("/api/telemetry")
async def get_live_telemetry():
    return get_telemetry()

@app.get("/api/history")
async def get_history(limit: int = 30):
    return {"messages": get_recent_messages(limit)}

@app.get("/api/memories")
async def get_memories():
    return {"memories": get_all_memories()}

@app.post("/api/memories")
async def add_or_update_memory(req: MemoryRequest):
    save_memory(req.key, req.value, req.category or "general")
    return {"status": "success", "message": f"Memory '{req.key}' saved successfully."}

@app.delete("/api/memories/{key}")
async def remove_memory(key: str):
    success = delete_memory(key)
    return {"status": "success" if success else "not_found", "deleted": success}

# ==================== BUSINESS LEAD SCRAPER & GEOSPATIAL MAPS ====================
@app.post("/api/scraper/businesses")
async def run_business_scraper(req: ScraperRequest):
    cat_lower = req.category.lower().strip()
    if "," in req.category or cat_lower in ["all", "everything", "all categories", "entire zipcode", "entire zip"]:
        inds = [p.strip() for p in req.category.split(",") if p.strip()] if "," in req.category else ["all"]
        return scrape_multi_industry_by_zip(
            zip_code=req.zip_code,
            industries=inds,
            limit_per_industry=req.limit or 5,
            deep_scrape=req.deep_scrape if req.deep_scrape is not None else True
        )
    result = scrape_businesses_by_zip(
        category=req.category,
        zip_code=req.zip_code,
        max_results=req.limit or 10,
        deep_scrape=req.deep_scrape if req.deep_scrape is not None else True
    )
    vocal = f"I have located {len(result.get('leads', []))} verified {req.category} establishments in zip code {req.zip_code}, sir, with contact telemetry and web presence."
    result["vocal_summary"] = vocal
    return result

@app.post("/api/scraper/multi-industry")
async def run_multi_industry_scraper(req: MultiIndustryScraperRequest):
    result = scrape_multi_industry_by_zip(
        zip_code=req.zip_code,
        industries=req.industries or ["architects", "pest_control", "services"],
        limit_per_industry=req.limit_per_industry or 3,
        deep_scrape=req.deep_scrape if req.deep_scrape is not None else True
    )
    return result

@app.get("/api/leads")
async def get_leads_endpoint(
    zip_code: Optional[str] = None,
    category: Optional[str] = None,
    has_website: Optional[bool] = None,
    employee_range: Optional[str] = None,
    limit: Optional[int] = 100
):
    leads = get_business_leads(
        zip_code=zip_code,
        category=category,
        has_website=has_website,
        employee_range=employee_range,
        limit=limit or 100
    )
    categories_tally = {}
    websites_tally = {"has_website": 0, "no_website": 0}
    employees_tally = {}
    for l in leads:
        cat = l.get("category", "General")
        categories_tally[cat] = categories_tally.get(cat, 0) + 1
        if l.get("has_website"):
            websites_tally["has_website"] += 1
        else:
            websites_tally["no_website"] += 1
        er = l.get("employee_range", "Undisclosed")
        employees_tally[er] = employees_tally.get(er, 0) + 1

    return {
        "leads": leads,
        "count": len(leads),
        "categories": categories_tally,
        "website_status": websites_tally,
        "employee_ranges": employees_tally
    }

@app.get("/api/leads/export")
async def export_leads_csv(
    zip_code: Optional[str] = None,
    category: Optional[str] = None,
    has_website: Optional[bool] = None,
    employee_range: Optional[str] = None
):
    leads = get_business_leads(
        zip_code=zip_code,
        category=category,
        has_website=has_website,
        employee_range=employee_range,
        limit=500
    )
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Name", "Category", "Zip Code", "Address", "Phone",
        "Has Website", "Website", "Employee Count", "Company Size Tier",
        "Emails", "Social Media", "Google Maps URL", "Description", "Scraped At"
    ])
    
    for l in leads:
        has_web_str = "YES" if l.get("has_website") else "NO (Opportunity)"
        emails_str = "; ".join(l.get("emails", []))
        socials_str = "; ".join([f"{k}: {v}" for k, v in l.get("socials", {}).items()])
        time_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(l.get("scraped_at", time.time())))
        writer.writerow([
            l.get("id"),
            l.get("name"),
            l.get("category"),
            l.get("zip_code"),
            l.get("address"),
            l.get("phone"),
            has_web_str,
            l.get("website"),
            l.get("employee_count", "Undisclosed"),
            l.get("employee_range", "Undisclosed"),
            emails_str,
            socials_str,
            l.get("google_maps_url"),
            l.get("description"),
            time_str
        ])
    
    csv_content = output.getvalue()
    filename = f"jarvis_leads_{zip_code or 'all'}.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@app.delete("/api/leads/{lead_id}")
async def delete_lead_endpoint(lead_id: int):
    deleted = delete_business_lead(lead_id)
    return {"status": "success" if deleted else "not_found", "deleted": deleted}

@app.delete("/api/leads")
async def clear_leads_endpoint(zip_code: Optional[str] = None):
    deleted_count = clear_business_leads(zip_code=zip_code)
    return {"status": "success", "deleted_count": deleted_count}

@app.get("/api/protocols")
async def list_protocols():
    return {"protocols": get_protocols()}

@app.post("/api/tools/execute")
async def execute_tool(req: ToolRequest):
    result = execute_tool_by_name(req.tool_name, req.params or {})
    return result

@app.post("/api/protocols/execute")
async def execute_protocol(req: ProtocolRequest):
    proto_name = req.protocol_name
    protocols = {p["name"]: p for p in get_protocols()}
    if proto_name not in protocols:
        raise HTTPException(status_code=404, detail="Protocol not found")
    
    proto = protocols[proto_name]
    steps = json.loads(proto["steps_json"])
    results = []
    
    for step in steps:
        action = step.get("action")
        param = step.get("param")
        if action == "telemetry":
            results.append(get_telemetry())
        elif action == "say":
            results.append({"spoken": param})
        else:
            results.append({"executed": action, "param": param})

    log_message("default_session", "system", f"Protocol '{proto['title']}' executed.", model="protocol_engine")
    return {"status": "success", "protocol": proto["title"], "results": results}

class SpeakRequest(BaseModel):
    text: str

@app.post("/api/speak")
async def speak_endpoint(req: SpeakRequest):
    from tools_engine import speak_vocal_phrase
    speak_vocal_phrase(req.text)
    return {"status": "speaking", "text": req.text}

@app.post("/api/stop-speech")
@app.post("/api/interrupt")
async def stop_speech_endpoint():
    from tools_engine import stop_vocal_phrase
    stopped = stop_vocal_phrase()
    return {"status": "interrupted", "stopped": stopped}

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    start_time = time.time()
    
    # Clean speech recognition disfluencies & false starts
    from llama_client import clean_conversational_utterance, resolve_coreference
    clean_msg = clean_conversational_utterance(req.message)

    # 1. Retrieve recent dialogue history
    history = get_recent_messages(limit=6)
    formatted_history = [{"role": h["role"], "content": h["content"]} for h in history]

    # Resolve anaphoric pronouns ('on this', 'who made it', etc.) using history
    resolved_msg = resolve_coreference(clean_msg or req.message, formatted_history)

    # Log clean user message
    log_message(req.session_id, "user", clean_msg or req.message)

    # 2. Query Llama / Native Engine
    ai_result = await generate_llm_response(resolved_msg, req.mode or "speed", formatted_history)
    
    # 3. Execute any detected tool calls
    tool_outputs = []
    for tool_call in ai_result.get("tool_calls", []):
        t_name = tool_call.get("tool")
        t_params = tool_call.get("params", {})
        out = execute_tool_by_name(t_name, t_params)
        tool_outputs.append({"tool": t_name, "output": out})

    latency_ms = round((time.time() - start_time) * 1000, 2)

    # 4. Trigger Native macOS Vocal Speech (Daniel British voice)
    vocal = ai_result.get("vocal_summary")
    if not vocal:
        from llama_client import extract_conversational_speech
        vocal = extract_conversational_speech(ai_result["content"], max_sentences=3)
    spoken_success = False
    if req.audio_enabled and not req.client_speaks:
        from tools_engine import speak_vocal_phrase
        try:
            speak_vocal_phrase(vocal)
            spoken_success = True
        except Exception as e:
            print(f"Vocal synthesis error: {e}")

    # 5. Log assistant message
    log_message(
        session_id=req.session_id,
        role="assistant",
        content=ai_result["content"],
        model=ai_result["model"],
        tool_used=json.dumps([t["tool"] for t in tool_outputs]) if tool_outputs else None,
        tool_output=json.dumps(tool_outputs) if tool_outputs else None,
        latency_ms=latency_ms
    )

    return {
        "reply": ai_result["content"],
        "vocal_summary": vocal,
        "spoken_by_server": spoken_success,
        "model": ai_result["model"],
        "tier": ai_result["tier"],
        "provider": ai_result["provider"],
        "tool_results": tool_outputs,
        "sources": ai_result.get("sources", []),
        "search_query": ai_result.get("search_query"),
        "follow_ups": ai_result.get("follow_ups", []),
        "latency_ms": latency_ms
    }

# ==================== MASS EMAIL OUTREACH CAMPAIGNS ====================

@app.get("/api/campaigns/templates")
async def get_outreach_templates():
    """Retrieve pre-built cold outreach email templates."""
    return {"templates": DEFAULT_TEMPLATES}

@app.post("/api/campaigns/preview")
async def preview_campaign(req: CampaignPreviewRequest):
    """Preview eligible recipients and render a sample email before sending."""
    return preview_campaign_targets(
        category=req.category,
        zip_code=req.zip_code,
        audience_filter=req.audience_filter or "all",
        subject_template=req.subject_template or "",
        body_template=req.body_template or ""
    )

@app.post("/api/campaigns/dispatch")
async def dispatch_campaign(req: CampaignDispatchRequest):
    """Launch mass cold email campaign or simulated dry-run dispatch."""
    return dispatch_mass_campaign(
        campaign_name=req.campaign_name or "Cold Outreach Campaign",
        subject_template=req.subject_template,
        body_template=req.body_template,
        category=req.category,
        zip_code=req.zip_code,
        audience_filter=req.audience_filter or "all",
        force_dry_run=req.force_dry_run,
        max_recipients=req.max_recipients or 50
    )

@app.get("/api/campaigns")
async def list_campaigns(limit: int = 20):
    """Retrieve historical outreach campaigns."""
    return {"campaigns": get_campaigns(limit)}

@app.get("/api/campaigns/{campaign_id}")
async def get_campaign(campaign_id: int):
    """Retrieve campaign details with audit log."""
    camp = get_campaign_details(campaign_id)
    if not camp:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return camp

@app.get("/api/campaigns/{campaign_id}/logs")
async def get_campaign_log_items(campaign_id: int, limit: int = 100):
    """Retrieve transmission audit logs for a campaign."""
    return {"logs": get_campaign_logs(campaign_id, limit)}

@app.get("/api/smtp/config")
async def get_smtp_config():
    """Get current SMTP settings (password masked for security)."""
    cfg = get_smtp_settings()
    has_pwd = bool(cfg.get("smtp_password"))
    safe_cfg = {**cfg, "smtp_password": "••••••••" if has_pwd else "", "has_password": has_pwd}
    return safe_cfg

@app.post("/api/smtp/config")
async def update_smtp_config(req: SmtpSettingsRequest):
    """Update SMTP settings in memory vault."""
    current = get_smtp_settings()
    data = req.dict(exclude_unset=True)
    if data.get("smtp_password") in ["••••••••", ""]:
        data["smtp_password"] = current.get("smtp_password", "")
    save_smtp_settings(data)
    return {"status": "success", "message": "SMTP configuration saved to neural memory, sir."}

@app.post("/api/smtp/test")
async def test_smtp_send(req: SmtpTestRequest):
    """Send a single test email to verify SMTP credentials."""
    cfg = get_smtp_settings()
    res = send_single_email(
        recipient_email=req.recipient_email,
        subject="[J.A.R.V.I.S.] Outbound SMTP Connection Verification",
        body_text="All systems nominal, sir. Outbound SMTP transmission verified. Cold email campaign engine ready.",
        smtp_settings=cfg,
        dry_run=False
    )
    return res

@app.websocket("/ws/jarvis")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print(">> [WebSocket] HUD client connected.")
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            action = payload.get("action")

            if action == "chat":
                msg = payload.get("message", "")
                mode = payload.get("mode", "speed")
                
                # Send immediate processing acknowledgement
                await websocket.send_json({
                    "event": "thinking",
                    "mode": mode
                })

                ai_res = await generate_llm_response(msg, mode)
                
                # Run tools
                tool_results = []
                for tc in ai_res.get("tool_calls", []):
                    t_res = execute_tool_by_name(tc.get("tool"), tc.get("params", {}))
                    tool_results.append(t_res)

                await websocket.send_json({
                    "event": "reply",
                    "content": ai_res["content"],
                    "model": ai_res["model"],
                    "tier": ai_res["tier"],
                    "tool_results": tool_results,
                    "sources": ai_res.get("sources", []),
                    "search_query": ai_res.get("search_query"),
                    "follow_ups": ai_res.get("follow_ups", [])
                })

            elif action == "ping":
                telemetry = get_telemetry()
                await websocket.send_json({
                    "event": "telemetry",
                    "data": telemetry
                })

    except WebSocketDisconnect:
        print(">> [WebSocket] HUD client disconnected.")
    except Exception as e:
        print(f">> [WebSocket Error]: {e}")
