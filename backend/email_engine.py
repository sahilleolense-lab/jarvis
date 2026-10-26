import smtplib
import time
import re
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
from typing import Dict, Any, List, Optional, Tuple

from database import (
    get_business_leads, create_campaign, update_campaign_stats,
    log_email_dispatch, get_campaigns, get_campaign_details,
    get_smtp_settings, save_smtp_settings
)

# ==================== DEFAULT PRE-BUILT OUTREACH TEMPLATES ====================

DEFAULT_TEMPLATES = {
    "web_design": {
        "title": "Web Design & Conversion Proposal",
        "description": "Tailored for map-only businesses with NO official website.",
        "target_audience": "no_website",
        "subject": "Modern Website & Customer Acquisition for {{business_name}}",
        "body": """Hello team at {{business_name}},

I came across your profile while reviewing top local {{category}} establishments in {{city}}. 

I noticed your listing on Google Maps is active and receiving customer interest, but you currently don't have an official, mobile-optimized website linked to capture and convert those inquiries.

We build modern, high-converting websites specifically for {{category}} businesses that:
1. Turn local map searchers into paying clients.
2. Automate online bookings and inquiry forms directly from mobile devices.
3. Establish your direct brand credibility online so you don't rely solely on third-party aggregators.

Would you be open to a quick 5-minute walkthrough of a preliminary concept we drafted for {{business_name}}?

Warm regards,
{{sender_name}}
Direct Contact: {{sender_email}}
"""
    },
    "seo_growth": {
        "title": "Local SEO & Customer Inbound",
        "description": "Tailored for businesses with active websites wanting more local leads.",
        "target_audience": "has_website",
        "subject": "Local SEO & High-Intent Customer Growth for {{business_name}}",
        "body": """Hi team at {{business_name}},

Hope you're having a productive week in {{city}}.

I reviewed {{website}} and noticed the solid reputation your team of {{employee_count}} has established across the {{category}} sector.

However, when local consumers in {{city}} search for top {{category}} providers, a significant portion of valuable search traffic is currently captured by directory aggregators rather than going directly to {{business_name}}.

We specialize in local search dominance and direct customer acquisition for established {{category}} brands.

Would you be open to a brief chat this week to review our complimentary audit for {{website}}?

Best regards,
{{sender_name}}
{{sender_email}}
"""
    },
    "partnership": {
        "title": "B2B Partnership & Collaboration",
        "description": "General professional networking and strategic collaboration pitch.",
        "target_audience": "all",
        "subject": "Strategic Partnership Inquiry: {{business_name}} & Local Enterprise Network",
        "body": """Dear {{business_name}} Leadership,

I am reaching out on behalf of our local enterprise network serving {{city}} and neighboring regions.

We regularly collaborate with esteemed {{category}} organizations, and based on {{business_name}}'s local track record and team footprint, we see compelling synergy for mutual client referrals and joint service delivery.

Could we schedule a brief 10-minute introductory call next Tuesday or Wednesday?

Sincerely,
{{sender_name}}
{{sender_email}}
"""
    },
    "tree_work": {
        "title": "Tree Work & Tree Care Shoutout for Homeowners",
        "description": "Tailored for tree trimming, hazard removal, arborist and storm cleanup shoutouts for local homeowners.",
        "target_audience": "all",
        "subject": "Tree Trimming & Tree Removal Services for {{city}} Homeowners - {{business_name}}",
        "body": """Hello team at {{business_name}},

With seasonal weather and neighborhood foliage changes impacting homeowners across {{city}}, local residents are actively searching for certified tree care specialists, hazardous limb clearing, and emergency tree trimming.

We are organizing a curated local home maintenance spotlight and community shoutout featuring top-rated tree care providers in {{city}}.

Given {{business_name}}'s dedicated crew of {{employee_count}} and your established service footprint in {{city}}, we would love to feature your business directly to local homeowners needing tree trimming, pruning, and stump removal.

Could you let us know if your team currently has scheduling availability to take on new residential inquiries and estimates in {{city}}?

Warm regards,
{{sender_name}}
Direct Contact: {{sender_email}}
"""
    },
    "house_work": {
        "title": "Residential House Work & Home Repair Shoutout",
        "description": "Tailored for handymen, home repair, drywall, painting, and maintenance contractors serving local homeowners.",
        "target_audience": "all",
        "subject": "Residential Handyman & Home Maintenance Inquiry - {{business_name}} in {{city}}",
        "body": """Hello team at {{business_name}},

Homeowners in {{city}} are actively searching for dependable, skilled craftsmen for residential house work—including handyman repairs, drywall, painting, carpentry, and seasonal home improvements.

We are organizing a curated contractor directory and homeowner outreach shoutout connecting {{city}} residents directly with vetted local service providers.

Considering {{business_name}}'s reputation and experienced team of {{employee_count}}, we wanted to check if you are accepting new residential projects and maintenance requests in the area.

Would you be open to receiving direct inquiries from homeowners looking for reliable house work in {{city}}?

Warm regards,
{{sender_name}}
Direct Contact: {{sender_email}}
"""
    },
    "yellowpages_direct": {
        "title": "Yellow Pages Contractor Direct Inbound Pitch",
        "description": "Tailored for Yellow Pages listed contractors to capture direct homeowner jobs without high directory fees.",
        "target_audience": "no_website",
        "subject": "Direct Homeowner Calls vs. Directory Listing Fees for {{business_name}}",
        "body": """Hi team at {{business_name}},

I noticed your listing on Yellow Pages for {{category}} serving {{city}}.

While directory platforms get attention, many local homeowners searching on mobile devices prefer booking directly through a fast, mobile-friendly website rather than sorting through crowded directory listings.

We help independent {{category}} specialists in {{city}} establish direct booking channels and professional websites, capturing 100% of homeowner calls without paying ongoing directory listing fees.

Would you be open to a quick 5-minute walkthrough of how {{business_name}} can attract more direct homeowner contracts in {{city}}?

Best regards,
{{sender_name}}
{{sender_email}}
"""
    }
}


def render_template_string(template_str: str, lead: Dict[str, Any], sender_name: str = "", sender_email: str = "") -> str:
    """Substitutes dynamic business variables into a template string."""
    if not template_str:
        return ""

    city = ""
    addr = lead.get("address", "")
    if addr:
        parts = [p.strip() for p in addr.split(",")]
        if len(parts) >= 2:
            city = parts[0]
    if not city:
        city = f"Zip Code {lead.get('zip_code', 'your area')}"

    website_text = lead.get("website", "")
    if not website_text or not website_text.startswith("http"):
        website_text = "your Google Maps business listing"

    replacements = {
        r"\{\{\s*business_name\s*\}\}": lead.get("name", "Valued Business"),
        r"\{\{\s*name\s*\}\}": lead.get("name", "Valued Business"),
        r"\{\{\s*category\s*\}\}": lead.get("category", "services"),
        r"\{\{\s*city\s*\}\}": city,
        r"\{\{\s*address\s*\}\}": lead.get("address", city),
        r"\{\{\s*website\s*\}\}": website_text,
        r"\{\{\s*employee_count\s*\}\}": lead.get("employee_count", "dedicated professionals"),
        r"\{\{\s*phone\s*\}\}": lead.get("phone", "Available via Maps"),
        r"\{\{\s*zip_code\s*\}\}": lead.get("zip_code", ""),
        r"\{\{\s*sender_name\s*\}\}": sender_name or "Stark Business Intelligence",
        r"\{\{\s*sender_email\s*\}\}": sender_email or "outreach@stark-jarvis.internal"
    }

    result = template_str
    for pattern, val in replacements.items():
        result = re.sub(pattern, str(val), result, flags=re.IGNORECASE)

    return result


def preview_campaign_targets(
    category: Optional[str] = None,
    zip_code: Optional[str] = None,
    audience_filter: str = "all",
    subject_template: str = "",
    body_template: str = ""
) -> Dict[str, Any]:
    """Inspects target leads and renders a sample preview before launching a mass dispatch."""
    has_web = None
    if audience_filter == "has_website":
        has_web = True
    elif audience_filter == "no_website":
        has_web = False

    leads = get_business_leads(zip_code=zip_code, category=category, has_website=has_web, limit=200)

    ready_recipients = []
    missing_email_leads = []

    for l in leads:
        emails = l.get("emails", [])
        if emails and len(emails) > 0 and "@" in emails[0]:
            ready_recipients.append({
                "id": l["id"],
                "name": l["name"],
                "primary_email": emails[0],
                "all_emails": emails,
                "category": l.get("category", ""),
                "zip_code": l.get("zip_code", ""),
                "has_website": l.get("has_website", False),
                "employee_count": l.get("employee_count", "Undisclosed"),
                "phone": l.get("phone", "")
            })
        else:
            missing_email_leads.append({
                "id": l["id"],
                "name": l["name"],
                "category": l.get("category", ""),
                "zip_code": l.get("zip_code", ""),
                "phone": l.get("phone", ""),
                "google_maps_url": l.get("google_maps_url", "")
            })

    smtp = get_smtp_settings()
    sender_name = smtp.get("smtp_sender_name") or "Stark Intelligence"
    sender_email = smtp.get("smtp_user") or "outreach@stark-jarvis.internal"

    # Render sample email for the first ready recipient if available
    sample_preview = None
    if ready_recipients:
        first_lead = next((l for l in leads if l["id"] == ready_recipients[0]["id"]), None)
        if first_lead:
            subj_tpl = subject_template or DEFAULT_TEMPLATES["web_design"]["subject"]
            body_tpl = body_template or DEFAULT_TEMPLATES["web_design"]["body"]
            sample_preview = {
                "recipient_name": first_lead["name"],
                "recipient_email": ready_recipients[0]["primary_email"],
                "rendered_subject": render_template_string(subj_tpl, first_lead, sender_name, sender_email),
                "rendered_body": render_template_string(body_tpl, first_lead, sender_name, sender_email)
            }

    return {
        "status": "success",
        "total_matching_leads": len(leads),
        "ready_recipient_count": len(ready_recipients),
        "missing_email_count": len(missing_email_leads),
        "ready_recipients": ready_recipients[:30],
        "missing_email_leads": missing_email_leads[:20],
        "sample_preview": sample_preview,
        "dry_run_mode": smtp.get("smtp_dry_run", True),
        "smtp_configured": bool(smtp.get("smtp_user") and smtp.get("smtp_password"))
    }


def send_single_email(
    recipient_email: str,
    subject: str,
    body_text: str,
    smtp_settings: Dict[str, Any],
    dry_run: bool = True
) -> Dict[str, Any]:
    """Transmits an email via SMTP or simulates transmission in safe dry-run mode."""
    if dry_run or not (smtp_settings.get("smtp_user") and smtp_settings.get("smtp_password")):
        time.sleep(0.15)
        return {
            "status": "simulated",
            "message": "Email transmission simulated successfully in safe Dry-Run mode."
        }

    host = smtp_settings.get("smtp_host", "smtp.gmail.com")
    port = int(smtp_settings.get("smtp_port", 587))
    user = smtp_settings.get("smtp_user", "")
    password = smtp_settings.get("smtp_password", "")
    sender_name = smtp_settings.get("smtp_sender_name", user)
    use_tls = smtp_settings.get("smtp_use_tls", True)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr((sender_name, user))
    msg["To"] = recipient_email
    msg.attach(MIMEText(body_text, "plain", "utf-8"))

    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, timeout=12.0) as server:
                server.login(user, password)
                server.sendmail(user, [recipient_email], msg.as_string())
        else:
            with smtplib.SMTP(host, port, timeout=12.0) as server:
                if use_tls:
                    server.starttls()
                server.login(user, password)
                server.sendmail(user, [recipient_email], msg.as_string())

        return {"status": "sent", "message": f"Successfully delivered to {recipient_email}."}
    except Exception as e:
        return {"status": "failed", "error": str(e), "message": f"SMTP transmission failed: {str(e)}"}


def dispatch_mass_campaign(
    campaign_name: str,
    subject_template: str,
    body_template: str,
    category: Optional[str] = None,
    zip_code: Optional[str] = None,
    audience_filter: str = "all",
    force_dry_run: Optional[bool] = None,
    max_recipients: int = 50,
    progress_callback: Optional[Any] = None
) -> Dict[str, Any]:
    """Executes a mass cold outreach campaign with rate-limited throttling and full audit logging."""
    smtp = get_smtp_settings()
    is_dry_run = force_dry_run if force_dry_run is not None else smtp.get("smtp_dry_run", True)
    
    if not (smtp.get("smtp_user") and smtp.get("smtp_password")):
        is_dry_run = True

    delay = float(smtp.get("smtp_delay_seconds", 2.0))
    sender_name = smtp.get("smtp_sender_name") or "Stark Intelligence"
    sender_email = smtp.get("smtp_user") or "outreach@stark-jarvis.internal"

    has_web = None
    if audience_filter == "has_website":
        has_web = True
    elif audience_filter == "no_website":
        has_web = False

    leads = get_business_leads(zip_code=zip_code, category=category, has_website=has_web, limit=200)

    targets = []
    for l in leads:
        emails = l.get("emails", [])
        if emails and len(emails) > 0 and "@" in emails[0]:
            targets.append((l, emails[0]))

    targets = targets[:max_recipients]

    campaign_id = create_campaign({
        "name": campaign_name or f"Outreach - {category or 'General'} - {zip_code or 'All'}",
        "target_zip": zip_code or "",
        "target_category": category or "",
        "target_audience": audience_filter,
        "subject_template": subject_template,
        "body_template": body_template,
        "total_targets": len(targets),
        "sent_count": 0,
        "failed_count": 0,
        "dry_run": is_dry_run,
        "status": "in_progress"
    })

    sent_count = 0
    failed_count = 0
    dispatch_logs = []

    for idx, (lead, email_addr) in enumerate(targets):
        rendered_subject = render_template_string(subject_template, lead, sender_name, sender_email)
        rendered_body = render_template_string(body_template, lead, sender_name, sender_email)

        res = send_single_email(
            recipient_email=email_addr,
            subject=rendered_subject,
            body_text=rendered_body,
            smtp_settings=smtp,
            dry_run=is_dry_run
        )

        status = res.get("status", "failed")
        err_msg = res.get("error", "")

        if status in ["sent", "simulated"]:
            sent_count += 1
        else:
            failed_count += 1

        log_id = log_email_dispatch({
            "campaign_id": campaign_id,
            "lead_id": lead.get("id"),
            "business_name": lead.get("name", "Unknown"),
            "recipient_email": email_addr,
            "subject": rendered_subject,
            "body_preview": rendered_body[:250],
            "status": status,
            "error_message": err_msg
        })

        dispatch_logs.append({
            "log_id": log_id,
            "business_name": lead.get("name"),
            "recipient_email": email_addr,
            "status": status,
            "error": err_msg,
            "timestamp": time.time()
        })

        if progress_callback:
            try:
                progress_callback({
                    "campaign_id": campaign_id,
                    "index": idx + 1,
                    "total": len(targets),
                    "current_business": lead.get("name"),
                    "status": status
                })
            except Exception:
                pass

        if not is_dry_run and idx < len(targets) - 1:
            time.sleep(delay)
        elif is_dry_run and idx < len(targets) - 1:
            time.sleep(0.08)

    update_campaign_stats(campaign_id, sent_count, failed_count, "completed")

    return {
        "status": "success",
        "campaign_id": campaign_id,
        "campaign_name": campaign_name,
        "dry_run": is_dry_run,
        "total_targets": len(targets),
        "sent_count": sent_count,
        "failed_count": failed_count,
        "dispatch_logs": dispatch_logs,
        "message": f"Campaign successfully executed: {sent_count} sent ({'Simulated Dry-Run' if is_dry_run else 'Live SMTP'}), {failed_count} failed."
    }
