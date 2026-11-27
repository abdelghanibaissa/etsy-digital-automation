"""High-craft Etsy digital product engine for Atelier (100% Python stdlib).

Produces genuinely sellable, niche-specific digital products:
- Multi-page (4-page) Swiss-editorial vector PDFs (US Letter + ISO A4) with domain-specific
  field grids, tables, checklists, and dot-grid notes/authorization blocks.
- 5-tab live-formula Excel & Google Sheets `.xlsx` workbooks (Dashboard with SUMIF category
  rollups, 12-Month SUMIFS Monthly_PL, Transactions, Categories, Setup_Guide).
- 3-Plate coordinated Gallery Wall Art triptychs across 4 print ratios (2:3, 3:4, 4:5, A4).
- Clickable Canva Template Access PDFs with real PDF URI link annotations.
- 5-slide Etsy Listing Carousel (Hero, Inside-Look Multi-Page Spread, Key Features,
  Sizes & Formats, How It Works) automatically rasterized to 2400x1800 PNG via headless
  Microsoft Edge/Chrome on Windows so every photo uploads straight to Etsy.
"""

from __future__ import annotations

import io
import os
import subprocess
import tempfile
import zipfile
from html import escape as html_esc
from pathlib import Path
from typing import Any

import ai_router

PALETTES: dict[str, dict[str, str]] = {
    "warm_linen": {
        "name": "Warm Linen",
        "paper": "#F6F2EA",
        "surface": "#FFFFFF",
        "ink": "#1E1D1A",
        "muted": "#6B655B",
        "accent": "#9C523B",
        "rule": "#DDD5C7",
    },
    "forest_sage": {
        "name": "Forest Sage",
        "paper": "#F3F5F1",
        "surface": "#FFFFFF",
        "ink": "#1A2420",
        "muted": "#586860",
        "accent": "#2F5D46",
        "rule": "#CFD9D1",
    },
    "terracotta_clay": {
        "name": "Terracotta Clay",
        "paper": "#F7EFE8",
        "surface": "#FFFDFB",
        "ink": "#261B17",
        "muted": "#765B50",
        "accent": "#B84A2E",
        "rule": "#E2CFC2",
    },
    "charcoal_editorial": {
        "name": "Charcoal Editorial",
        "paper": "#F4F3F0",
        "surface": "#FFFFFF",
        "ink": "#141414",
        "muted": "#5D5D5A",
        "accent": "#3C4650",
        "rule": "#D4D2CC",
    },
}


# ---------- 1. Niche-Aware Blueprint Resolution ----------
def resolve_blueprint(
    niche: dict[str, Any],
    title_concept: str,
    product_type: str,
    use_ai: bool = True,
) -> tuple[dict[str, Any], str]:
    """Builds a domain-accurate blueprint via Claude Sonnet 5.5 (if OpenRouter key set)
    or via tailored domain presets when offline."""
    if use_ai and os.getenv("OPENROUTER_API_KEY", "").strip() and product_type != "wall_art":
        try:
            bp, model = ai_router.generate_product_blueprint_with_openrouter(
                niche, title_concept, product_type
            )
            if isinstance(bp, dict) and (bp.get("pages") or bp.get("income_categories")):
                return bp, f"openrouter:{model}"
        except Exception:
            pass
    return _domain_fallback_blueprint(niche, title_concept, product_type), "studio_preset"


def _domain_fallback_blueprint(
    niche: dict[str, Any], title_concept: str, product_type: str
) -> dict[str, Any]:
    kw = f"{title_concept} {niche.get('keyword', '')}".lower()

    if product_type == "spreadsheet":
        if any(w in kw for w in ("salon", "hair", "barber", "booth", "beauty", "esthetic")):
            return {
                "subtitle": "Salon & Booth Renter Ledger",
                "feature_callouts": [
                    "Live 12-Month Profit & Loss Dashboard",
                    "Pre-Built Salon & Booth Tax Categories",
                    "Automatic 25% Quarterly Tax Reserve",
                    "Works in Microsoft Excel & Google Sheets",
                ],
                "income_categories": [
                    "Cut & Styling Services",
                    "Color & Balayage Services",
                    "Retail Product Sales",
                    "Client Tips & Gratuities",
                    "Bridal & Event Styling",
                ],
                "expense_categories": [
                    "Weekly Booth / Chair Rent",
                    "Color & Backbar Supplies",
                    "Shears, Tools & Equipment",
                    "Booking Software & POS Fees",
                    "Liability Insurance & License",
                    "Laundry, Towels & Capes",
                    "Education & Trade Classes",
                    "Marketing & Instagram Ads",
                ],
                "sample_transactions": [
                    {"date": "2026-01-05", "month": "Jan", "description": "Weekly Booth Rent - Studio Chair #4", "category": "Weekly Booth / Chair Rent", "income": 0.0, "expense": 275.0, "notes": "Recurring Monday"},
                    {"date": "2026-01-09", "month": "Jan", "description": "Balayage & Gloss Client Payouts", "category": "Color & Balayage Services", "income": 1240.0, "expense": 0.0, "notes": "Square deposit"},
                    {"date": "2026-01-12", "month": "Jan", "description": "SalonCentric Developer & Toner Restock", "category": "Color & Backbar Supplies", "income": 0.0, "expense": 186.50, "notes": "Receipt #4021"},
                    {"date": "2026-01-18", "month": "Jan", "description": "Haircuts & Blowouts (Week 3)", "category": "Cut & Styling Services", "income": 910.0, "expense": 0.0, "notes": "8 appointments"},
                    {"date": "2026-01-22", "month": "Jan", "description": "Client Cash & Card Tips", "category": "Client Tips & Gratuities", "income": 265.0, "expense": 0.0, "notes": "Monthly log"},
                    {"date": "2026-02-02", "month": "Feb", "description": "Weekly Booth Rent - Studio Chair #4", "category": "Weekly Booth / Chair Rent", "income": 0.0, "expense": 275.0, "notes": "Recurring Monday"},
                    {"date": "2026-02-07", "month": "Feb", "description": "Shampoo & Mask Retail Sales", "category": "Retail Product Sales", "income": 320.0, "expense": 0.0, "notes": "6 bottles sold"},
                    {"date": "2026-02-11", "month": "Feb", "description": "Vagaro Booking Subscription", "category": "Booking Software & POS Fees", "income": 0.0, "expense": 35.0, "notes": "Monthly plan"},
                    {"date": "2026-02-19", "month": "Feb", "description": "Color & Highlights Payouts", "category": "Color & Balayage Services", "income": 1480.0, "expense": 0.0, "notes": "Square deposit"},
                    {"date": "2026-03-04", "month": "Mar", "description": "Cosmetology Liability Insurance", "category": "Liability Insurance & License", "income": 0.0, "expense": 149.0, "notes": "Annual policy"},
                    {"date": "2026-03-14", "month": "Mar", "description": "Spring Bridal Trial & Styling", "category": "Bridal & Event Styling", "income": 650.0, "expense": 0.0, "notes": "Deposit + balance"},
                    {"date": "2026-03-21", "month": "Mar", "description": "Foil, Brushes & Backbar Supplies", "category": "Color & Backbar Supplies", "income": 0.0, "expense": 142.0, "notes": "Wholesale order"},
                ],
                "setup_steps": [
                    "Open the .xlsx file in Microsoft Excel or upload to Google Drive -> Open with Google Sheets.",
                    "Customize your chair rent and service categories on the Categories tab if needed.",
                    "Log weekly payouts and supply receipts in Transactions (use 3-letter Month: Jan, Feb, Mar...).",
                    "Review Dashboard and Monthly_PL anytime for automatic Net Profit and 25% Tax Reserve.",
                ],
            }

        return {
            "subtitle": "5-Tab Automated Financial Workbook",
            "feature_callouts": [
                "Auto-Calculating 12-Month Profit & Loss",
                "Live SUMIF Category Expense Breakdown",
                "Built-In Quarterly Tax Reserve Tracker",
                "Excel (.xlsx) & Google Sheets Ready",
            ],
            "income_categories": [
                "Primary Client Services",
                "Digital / Product Sales",
                "Retainer & Recurring Income",
                "Consulting & Add-Ons",
                "Other Business Revenue",
            ],
            "expense_categories": [
                "Software & Subscriptions",
                "Materials & Direct Supplies",
                "Marketing & Advertising",
                "Platform & Payment Fees",
                "Workspace & Utilities",
                "Insurance & Professional Fees",
                "Equipment & Hardware",
                "Education & Licenses",
            ],
            "sample_transactions": [
                {"date": "2026-01-04", "month": "Jan", "description": "Client Retainer Invoice #101", "category": "Primary Client Services", "income": 1450.0, "expense": 0.0, "notes": "Paid via ACH"},
                {"date": "2026-01-09", "month": "Jan", "description": "Cloud & Design Software Suite", "category": "Software & Subscriptions", "income": 0.0, "expense": 49.0, "notes": "Monthly"},
                {"date": "2026-01-16", "month": "Jan", "description": "Digital Storefront Payout", "category": "Digital / Product Sales", "income": 680.0, "expense": 0.0, "notes": "Net deposit"},
                {"date": "2026-01-22", "month": "Jan", "description": "Listing & Processing Fees", "category": "Platform & Payment Fees", "income": 0.0, "expense": 62.50, "notes": "Monthly statement"},
                {"date": "2026-02-05", "month": "Feb", "description": "Project Milestone Invoice #102", "category": "Primary Client Services", "income": 1820.0, "expense": 0.0, "notes": "Paid in full"},
                {"date": "2026-02-12", "month": "Feb", "description": "Targeted Search Ads", "category": "Marketing & Advertising", "income": 0.0, "expense": 120.0, "notes": "Campaign A"},
                {"date": "2026-02-20", "month": "Feb", "description": "Direct Supplies Restock", "category": "Materials & Direct Supplies", "income": 0.0, "expense": 165.0, "notes": "Vendor receipt"},
                {"date": "2026-03-03", "month": "Mar", "description": "Monthly Retainer Invoice #103", "category": "Retainer & Recurring Income", "income": 1600.0, "expense": 0.0, "notes": "Auto-pay"},
                {"date": "2026-03-11", "month": "Mar", "description": "Business Liability Policy", "category": "Insurance & Professional Fees", "income": 0.0, "expense": 180.0, "notes": "Q1 installment"},
                {"date": "2026-03-24", "month": "Mar", "description": "Strategy Audit Session", "category": "Consulting & Add-Ons", "income": 450.0, "expense": 0.0, "notes": "90-min session"},
            ],
            "setup_steps": [
                "Open in Microsoft Excel or upload to Google Drive -> Open with Google Sheets.",
                "Review the Categories tab and tailor expense names to match your business.",
                "Replace sample rows in Transactions with your own entries (keep Month as Jan..Dec).",
                "Check Dashboard and Monthly_PL for automatic annual totals, margins, and tax reserve.",
            ],
        }

    if any(w in kw for w in ("pet", "dog", "cat", "groom", "sitter", "board")):
        return {
            "subtitle": "4-Page Client Intake & Care Binder",
            "feature_callouts": [
                "4 Complete Client & Pet Care Forms",
                "Emergency Vet & Medication Chart Included",
                "Home Access & Daily Routine Checklist",
                "Crisp US Letter + ISO A4 Vector PDFs",
            ],
            "pages": [
                {
                    "title": "Client & Emergency Contacts",
                    "kicker": "PAGE 01 / CLIENT ONBOARDING",
                    "blocks": [
                        {"heading": "OWNER DETAILS", "kind": "field_grid", "fields": ["Owner Full Name", "Primary Mobile Phone", "Secondary / Partner Name", "Email Address", "Home Street Address", "Travel Dates & Return Time"]},
                        {"heading": "VETERINARY & EMERGENCY CONTACTS", "kind": "field_grid", "fields": ["Primary Vet Clinic", "Vet Phone Number", "24-Hr Emergency Clinic", "Local Emergency Contact", "Emergency Contact Phone", "Max Authorized Vet Spend ($)"]},
                        {"heading": "VETERINARY CARE AUTHORIZATION", "kind": "notes_box", "prompt": "Owner Signature & Date authorizing emergency veterinary treatment if unreachable:"},
                    ],
                },
                {
                    "title": "Pet Profile & Feeding Schedule",
                    "kicker": "PAGE 02 / NUTRITION & BEHAVIOR",
                    "blocks": [
                        {"heading": "PET IDENTIFICATION", "kind": "field_grid", "fields": ["Pet Name(s)", "Breed & Color", "Age & Weight", "Microchip Number", "Spayed / Neutered (Y/N)", "Known Allergies"]},
                        {"heading": "DAILY FEEDING & TREAT SCHEDULE", "kind": "table", "columns": ["Meal / Time", "Food Brand & Type", "Portion", "Special Prep / Notes"], "rows": 5},
                        {"heading": "BEHAVIOR, TRIGGERS & COMFORT NOTES", "kind": "notes_box", "prompt": "Leash manners, fear triggers, hiding spots, favorite toys, and reactivity notes:"},
                    ],
                },
                {
                    "title": "Medication & Health Protocol",
                    "kicker": "PAGE 03 / MEDICAL LOG",
                    "blocks": [
                        {"heading": "MEDICATION ADMINISTRATION CHART", "kind": "table", "columns": ["Medication Name", "Dosage", "Time(s)", "Given With Food?"], "rows": 6},
                        {"heading": "PRE-VISIT HEALTH CHECKLIST", "kind": "checklist", "items": ["Current Rabies & DHPP vaccination records verified", "Flea, tick, and heartworm preventatives up to date", "All medications labeled and counted prior to departure", "Carrier, leash, harness, and waste bags located", "Emergency vet card placed near main entry"]},
                        {"heading": "MEDICAL HISTORY NOTES", "kind": "notes_box", "prompt": "Chronic conditions, recent surgeries, or signs to watch for:"},
                    ],
                },
                {
                    "title": "Home Access & Daily Visit Log",
                    "kicker": "PAGE 04 / HOME SECURITY & CARE",
                    "blocks": [
                        {"heading": "ENTRY & HOUSEHOLD ACCESS", "kind": "field_grid", "fields": ["Door / Gate Code", "Alarm Code & Company", "Wi-Fi Network / Password", "Water Shutoff / Breaker", "Trash & Recycling Day", "Key Return Instructions"]},
                        {"heading": "EACH-VISIT CARE CHECKLIST", "kind": "checklist", "items": ["Refresh water bowls & follow exact feeding schedule", "Walk / backyard relief & clean litter box", "Administer scheduled medications & log time", "Bring in mail/packages & rotate indoor lights", "Lock all doors/gates & send owner photo update"]},
                        {"heading": "VISIT LOG & OWNER HANDOFF", "kind": "table", "columns": ["Date", "Arrival / Depart", "Meals & Relief", "Sitter Initials"], "rows": 5},
                    ],
                },
            ],
        }

    if any(w in kw for w in ("nurs", "clinic", "shift", "patient", "icu", "med surg")):
        return {
            "subtitle": "4-Page Clinical Shift Organizer",
            "feature_callouts": [
                "4-Patient & 6-Patient Shift Report Grids",
                "Dedicated Medication, Labs & I/O Tracking",
                "SBAR Handoff & End-of-Shift Checklist",
                "Print-Ready US Letter & ISO A4 PDFs",
            ],
            "pages": [
                {
                    "title": "Shift Handoff & Patient Snapshot",
                    "kicker": "PAGE 01 / REPORT SHEET",
                    "blocks": [
                        {"heading": "SHIFT HEADER", "kind": "field_grid", "fields": ["Date & Shift (Day/Night)", "Unit / Floor", "Charge Nurse / Ext", "Code Status Check"]},
                        {"heading": "PATIENT ASSIGNMENT MATRIX", "kind": "table", "columns": ["Room / Pt", "Dx & Precautions", "Code / Allergies", "Key Goals"], "rows": 6},
                        {"heading": "PRIORITY ALERTS & FOLLOW-UPS", "kind": "notes_box", "prompt": "Critical labs, pending consults, and family update reminders:"},
                    ],
                },
                {
                    "title": "Medications & Timed Tasks",
                    "kicker": "PAGE 02 / MAR & HOURLY PLAN",
                    "blocks": [
                        {"heading": "TIMED MEDICATION PASS", "kind": "table", "columns": ["Time", "Room", "Medication / IV", "Hold Params / Done"], "rows": 7},
                        {"heading": "SHIFT SAFETY CHECKLIST", "kind": "checklist", "items": ["Bedside shift report & IV line tracing completed", "Fall risk, bed alarm, and call light verified", "High-alert drips double-checked with RN", "Pending labs & imaging orders reviewed", "PRN pain reassessments documented"]},
                        {"heading": "PROVIDER ORDERS & CALLS", "kind": "notes_box", "prompt": "MD/NP callbacks, order clarifications, and telemetry notes:"},
                    ],
                },
                {
                    "title": "Vitals, Labs & Intake / Output",
                    "kicker": "PAGE 03 / CLINICAL TRENDS",
                    "blocks": [
                        {"heading": "VITALS & ASSESSMENT LOG", "kind": "table", "columns": ["Time", "BP / HR", "RR / SpO2 / Temp", "Pain / Neuro"], "rows": 6},
                        {"heading": "KEY LAB TRENDS", "kind": "field_grid", "fields": ["WBC / Hgb / Plt", "Na / K / Cl / CO2", "BUN / Cr / GFR", "Glucose / Lactate", "INR / PTT", "Troponin / Cultures"]},
                        {"heading": "INTAKE & OUTPUT SUMMARY", "kind": "notes_box", "prompt": "PO / IV intake, urine output, drains, and net shift balance:"},
                    ],
                },
                {
                    "title": "SBAR Handoff & End-of-Shift",
                    "kicker": "PAGE 04 / SBAR REPORT",
                    "blocks": [
                        {"heading": "SBAR SUMMARY", "kind": "field_grid", "fields": ["Situation (Admit Dx)", "Background (PMH)", "Assessment (Changes)", "Recommendation (Next Shift)"]},
                        {"heading": "END-OF-SHIFT CLOSEOUT", "kind": "checklist", "items": ["All charting, I&Os, and care plans signed", "IV bags & tubing labeled and stocked for oncoming RN", "Wounds, drains, and dressings assessed & documented", "Discharge / transfer paperwork prepared", "Clean bedside report delivered to oncoming nurse"]},
                        {"heading": "CLINICAL REFLECTION & PEARLS", "kind": "notes_box", "prompt": "Clinical takeaways, skills practiced, and preceptor feedback:"},
                    ],
                },
            ],
        }

    if any(w in kw for w in ("airbnb", "rental", "vrbo", "guest", "welcome", "host")):
        return {
            "subtitle": "4-Page Editorial Guest Welcome Book",
            "feature_callouts": [
                "Complete 4-Page Guest Hospitality Suite",
                "Wi-Fi, House Rules, Local Guide & Checkout",
                "Clickable Canva Edit Link PDF Included",
                "Crisp US Letter + ISO A4 Print Files",
            ],
            "pages": [
                {
                    "title": "Welcome & Property Essentials",
                    "kicker": "PAGE 01 / ARRIVAL GUIDE",
                    "blocks": [
                        {"heading": "ESSENTIAL ACCESS DETAILS", "kind": "field_grid", "fields": ["Property Name", "Wi-Fi Network Name", "Wi-Fi Password", "Smart Lock / Entry Code", "Host Phone / Text", "Check-In / Check-Out"]},
                        {"heading": "FIRST-HOUR ARRIVAL CHECKLIST", "kind": "checklist", "items": ["Connect to high-speed Wi-Fi using credentials above", "Adjust thermostat (recommended 68-72 F)", "Locate extra linens, coffee bar, and kitchen essentials", "Review quiet hours and parking pass instructions", "Message host if anything needs attention"]},
                        {"heading": "WELCOME NOTE FROM YOUR HOST", "kind": "notes_box", "prompt": "Personal greeting and favorite detail about the neighborhood:"},
                    ],
                },
                {
                    "title": "House Rules & Home Guide",
                    "kicker": "PAGE 02 / CARE & APPLIANCES",
                    "blocks": [
                        {"heading": "HOUSE GUIDELINES", "kind": "checklist", "items": ["Quiet hours observed from 10:00 PM to 8:00 AM", "Strictly non-smoking indoors (including vaping)", "Registered guests only unless approved in advance", "Please remove outdoor shoes on rugs", "Report any accidental breakage promptly so we can help"]},
                        {"heading": "APPLIANCE & AMENITY QUICK GUIDE", "kind": "table", "columns": ["Amenity", "Location", "How to Operate"], "rows": 5},
                        {"heading": "PARKING & TRASH INSTRUCTIONS", "kind": "notes_box", "prompt": "Designated parking spot, bin location, and collection schedule:"},
                    ],
                },
                {
                    "title": "Local Favorites & Emergency Info",
                    "kicker": "PAGE 03 / NEIGHBORHOOD",
                    "blocks": [
                        {"heading": "HOST PICKS: COFFEE, DINING & GROCERIES", "kind": "table", "columns": ["Place Name", "Category", "Distance", "What to Order"], "rows": 6},
                        {"heading": "SAFETY & EMERGENCY CONTACTS", "kind": "field_grid", "fields": ["Emergency Services", "Nearest Urgent Care", "Property Street Address", "Fire Extinguisher Spot"]},
                        {"heading": "HIDDEN GEMS & DAY TRIPS", "kind": "notes_box", "prompt": "Favorite walking trails, viewpoints, markets, and sunset spots:"},
                    ],
                },
                {
                    "title": "Smooth Check-Out Checklist",
                    "kicker": "PAGE 04 / DEPARTURE",
                    "blocks": [
                        {"heading": "BEFORE YOU HEAD OUT", "kind": "checklist", "items": ["Load and start the dishwasher with used dishes", "Place used bath towels in the laundry hamper", "Bag kitchen trash and place in outdoor bin", "Turn off lights, A/C or heat, and lock all windows", "Double-check chargers/closets & lock the front door"]},
                        {"heading": "DEPARTURE DETAILS", "kind": "field_grid", "fields": ["Check-Out Time", "Key / Lockbox Return", "Review Reminder Link", "Direct Rebooking Contact"]},
                        {"heading": "THANK YOU FOR STAYING", "kind": "notes_box", "prompt": "Thank-you message inviting a 5-star review and return visit:"},
                    ],
                },
            ],
        }

    # Default editorial 4-page Swiss-grid planner / template bundle
    return {
        "subtitle": "4-Page Swiss-Grid Editorial Bundle",
        "feature_callouts": [
            "4 Coordinated Minimalist Print Layouts",
            "Daily Focus, Weekly Reset & Habit Cadence",
            "Distraction-Free Swiss Typographic Grid",
            "US Letter + ISO A4 Print-Ready PDFs",
        ],
        "pages": [
            {
                "title": f"{title_concept} — Daily Focus",
                "kicker": "PAGE 01 / DAILY EXECUTION",
                "blocks": [
                    {"heading": "DAY HEADER", "kind": "field_grid", "fields": ["Date", "Primary Theme / Intention", "Energy Level (1-5)", "Sleep / Hydration"]},
                    {"heading": "TIME-BLOCKED SCHEDULE", "kind": "table", "columns": ["Time", "Deep Work / Appointment", "Priority", "Done"], "rows": 7},
                    {"heading": "END-OF-DAY WINS & NOTES", "kind": "notes_box", "prompt": "What moved the needle today & first task for tomorrow morning:"},
                ],
            },
            {
                "title": "Weekly Reset & Priorities",
                "kicker": "PAGE 02 / WEEKLY OVERVIEW",
                "blocks": [
                    {"heading": "WEEKLY NON-NEGOTIABLES", "kind": "checklist", "items": ["Complete primary milestone #1 before Wednesday", "Clear inbox and administrative follow-ups", "Schedule two uninterrupted deep-work blocks", "Review weekly finances and upcoming deadlines", "Sunday 20-minute workspace and calendar reset"]},
                    {"heading": "DAY-BY-DAY ANCHOR PLAN", "kind": "table", "columns": ["Day", "Top Anchor Task", "Key Appointment", "Done"], "rows": 7},
                    {"heading": "NEXT WEEK PARKING LOT", "kind": "notes_box", "prompt": "Ideas and tasks to defer cleanly until next week:"},
                ],
            },
            {
                "title": "Project & Action Breakdown",
                "kicker": "PAGE 03 / PROJECT SPRINT",
                "blocks": [
                    {"heading": "PROJECT SPECIFICATION", "kind": "field_grid", "fields": ["Project Name", "Target Completion Date", "Definition of Done", "Key Collaborator / Owner"]},
                    {"heading": "MILESTONE ACTION TABLE", "kind": "table", "columns": ["Step", "Concrete Next Action", "Est. Time", "Status"], "rows": 7},
                    {"heading": "BLOCKERS & RESOURCES", "kind": "notes_box", "prompt": "Links, dependencies, or decisions needed to finish cleanly:"},
                ],
            },
            {
                "title": "Monthly Habit & Review Sheet",
                "kicker": "PAGE 04 / CADENCE & REFLECTION",
                "blocks": [
                    {"heading": "MONTHLY CADENCE TRACKER", "kind": "table", "columns": ["Habit / Ritual", "Wk 1", "Wk 2", "Wk 3 / Wk 4"], "rows": 6},
                    {"heading": "MONTHLY REVIEW CHECKLIST", "kind": "checklist", "items": ["Celebrate top 3 completed milestones", "Identify one recurring friction point to eliminate", "Archive finished notes and declutter workspace", "Set 3 realistic focus targets for next month"]},
                    {"heading": "REFLECTION NOTES", "kind": "notes_box", "prompt": "What worked well this month and what to simplify next month:"},
                ],
            },
        ],
    }


# ---------- 2. Pure-Vector Multi-Page PDF 1.4 Generator (with Clickable URI Links!) ----------
def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    c = hex_color.lstrip("#")
    return (int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0)


def _pdf_esc(text: str) -> str:
    rep = (
        text.replace("—", "-")
        .replace("–", "-")
        .replace("×", "x")
        .replace("•", "-")
        .replace("·", "-")
        .replace("→", "->")
        .replace("‘", "'")
        .replace("’", "'")
        .replace("“", '"')
        .replace("”", '"')
    )
    ascii_only = "".join(ch if 32 <= ord(ch) < 127 else " " for ch in rep)
    return ascii_only.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _assemble_pdf(
    streams: list[str],
    w: float,
    h: float,
    page_links: dict[int, list[tuple[float, float, float, float, str]]] | None = None,
) -> bytes:
    """Assembles a valid multi-page PDF 1.4 with optional clickable URI link annotations."""
    page_links = page_links or {}
    # Object numbering:
    # 1: Catalog, 2: Pages, 3..6: Type1 Fonts (F1..F4)
    # Dynamically allocate page, content, and link annotation objects cleanly.
    objects: list[str] = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "",  # placeholder for Pages
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>",
    ]
    kid_refs: list[str] = []

    for page_idx, st in enumerate(streams):
        page_obj_id = len(objects) + 1
        content_obj_id = page_obj_id + 1
        kid_refs.append(f"{page_obj_id} 0 R")

        annot_refs: list[str] = []
        annot_bodies: list[str] = []
        links = page_links.get(page_idx, [])
        for idx, (x1, y1, x2, y2, uri) in enumerate(links):
            annot_id = content_obj_id + 1 + idx
            annot_refs.append(f"{annot_id} 0 R")
            annot_bodies.append(
                f"<< /Type /Annot /Subtype /Link /Rect [{x1:.2f} {y1:.2f} {x2:.2f} {y2:.2f}] "
                f"/Border [0 0 0] /A << /S /URI /URI ({_pdf_esc(uri)}) >> >>"
            )

        annots_entry = f" /Annots [ {' '.join(annot_refs)} ]" if annot_refs else ""
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w:.2f} {h:.2f}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> "
            f"/Contents {content_obj_id} 0 R{annots_entry} >>"
        )
        objects.append(f"<< /Length {len(st.encode('latin-1'))} >>\nstream\n{st}endstream")
        objects.extend(annot_bodies)

    objects[1] = f"<< /Type /Pages /Kids [ {' '.join(kid_refs)} ] /Count {len(streams)} >>"

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for idx, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n{body}\nendobj\n".encode("latin-1"))

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(out)


def render_blueprint_pdf(
    brief: dict[str, Any],
    blueprint: dict[str, Any],
    size_name: str,
) -> bytes:
    dims = {
        "us_letter": (612.0, 792.0, "US LETTER  8.5 x 11 IN"),
        "a4": (595.28, 841.89, "ISO A4  210 x 297 MM"),
        "poster_2x3": (720.0, 1080.0, "RATIO 2:3  UP TO 24 x 36 IN"),
        "poster_3x4": (720.0, 960.0, "RATIO 3:4  UP TO 18 x 24 IN"),
        "poster_4x5": (720.0, 900.0, "RATIO 4:5  UP TO 16 x 20 IN"),
    }
    w, h, size_label = dims[size_name]
    pal = PALETTES.get(brief["palette"], PALETTES["warm_linen"])
    ptype = brief["product_type"]

    if ptype == "wall_art":
        return _render_wall_art_triptych_pdf(brief, pal, w, h)

    if ptype == "spreadsheet":
        return _render_spreadsheet_guide_pdf(brief, blueprint, pal, w, h, size_label)

    pages = blueprint.get("pages") or []
    streams = [
        _render_structured_page(brief, page, idx + 1, len(pages), pal, w, h, size_label)
        for idx, page in enumerate(pages)
    ]
    return _assemble_pdf(streams, w, h)


def _render_structured_page(
    brief: dict[str, Any],
    page: dict[str, Any],
    page_num: int,
    total_pages: int,
    pal: dict[str, str],
    w: float,
    h: float,
    size_label: str,
) -> str:
    pr, pg, pb = _hex_to_rgb(pal["paper"])
    ir, ig, ib = _hex_to_rgb(pal["ink"])
    mr, mg, mb = _hex_to_rgb(pal["muted"])
    ar, ag, ab = _hex_to_rgb(pal["accent"])
    rr, rg, rb = _hex_to_rgb(pal["rule"])

    m = 44.0
    cw = w - m * 2
    edition = _pdf_esc(brief["edition_code"])
    kicker = _pdf_esc(page.get("kicker") or f"PAGE 0{page_num} / {edition}")
    title = _pdf_esc(page.get("title") or brief["title_concept"])

    lines = [
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 {h - 88:.2f} {w:.2f} 88 re f",
        f"BT /F2 8 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {h - 32:.2f} Td ({kicker}) Tj ET",
        f"BT /F4 7.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {w - m - 96:.2f} {h - 32:.2f} Td ({edition}  |  0{page_num}/0{total_pages}) Tj ET",
        f"BT /F3 21 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {m:.2f} {h - 64:.2f} Td ({title[:62]}) Tj ET",
        f"{ar:.3f} {ag:.3f} {ab:.3f} RG 1.1 w {m:.2f} {h - 88:.2f} m {w - m:.2f} {h - 88:.2f} l S",
    ]

    y = h - 114.0
    blocks = (page.get("blocks") or [])[:3]
    for b_idx, block in enumerate(blocks):
        if y < 95.0:
            break
        heading = _pdf_esc(str(block.get("heading", f"SECTION 0{b_idx+1}")).upper())
        kind = block.get("kind", "notes_box")

        lines.append(f"BT /F2 8.5 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {y:.2f} Td (0{b_idx+1}  {heading}) Tj ET")
        y -= 18.0

        if kind == "field_grid":
            fields = [str(f) for f in (block.get("fields") or [])][:6]
            col_gap = 20.0
            col_w = (cw - col_gap) / 2.0
            for idx, field_label in enumerate(fields):
                col = idx % 2
                if col == 0 and idx > 0:
                    y -= 36.0
                fx = m + col * (col_w + col_gap)
                lines.append(f"BT /F1 7.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {fx:.2f} {y:.2f} Td ({_pdf_esc(field_label[:34])}) Tj ET")
                lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.65 w {fx:.2f} {y - 16:.2f} m {fx + col_w:.2f} {y - 16:.2f} l S")
            y -= 44.0

        elif kind == "table":
            cols = [str(c) for c in (block.get("columns") or ["Item", "Details", "Notes"])][:4]
            n_rows = max(3, min(7, int(block.get("rows", 5))))
            col_w = cw / len(cols)
            # Table header strip
            lines.append(f"{pr:.3f} {pg:.3f} {pb:.3f} rg {m:.2f} {y - 14:.2f} {cw:.2f} 20 re f")
            lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w {m:.2f} {y - 14:.2f} {cw:.2f} 20 re S")
            for ci, col_name in enumerate(cols):
                cx = m + ci * col_w + 6.0
                lines.append(f"BT /F2 7.5 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {cx:.2f} {y - 7:.2f} Td ({_pdf_esc(col_name[:22])}) Tj ET")
            y -= 14.0
            row_h = 24.0
            for _ in range(n_rows):
                if y - row_h < 64.0:
                    break
                y -= row_h
                lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.45 w {m:.2f} {y:.2f} {cw:.2f} {row_h:.2f} re S")
                for ci in range(1, len(cols)):
                    vx = m + ci * col_w
                    lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.35 w {vx:.2f} {y:.2f} m {vx:.2f} {y + row_h:.2f} l S")
            y -= 24.0

        elif kind == "checklist":
            items = [str(it) for it in (block.get("items") or [])][:6]
            for item in items:
                if y < 74.0:
                    break
                lines.append(f"{ar:.3f} {ag:.3f} {ab:.3f} RG 0.75 w {m:.2f} {y - 2:.2f} 9 9 re S")
                lines.append(f"BT /F1 9 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {m + 16:.2f} {y:.2f} Td ({_pdf_esc(item[:86])}) Tj ET")
                lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.35 w {m + 16:.2f} {y - 6:.2f} m {w - m:.2f} {y - 6:.2f} l S")
                y -= 22.0
            y -= 16.0

        else:  # notes_box
            prompt = _pdf_esc(str(block.get("prompt", "Notes & Additional Details"))[:92])
            lines.append(f"BT /F1 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} {y:.2f} Td ({prompt}) Tj ET")
            box_top = y - 10.0
            box_bot = max(62.0, min(box_top - 86.0, 66.0 if b_idx == len(blocks) - 1 else box_top - 96.0))
            box_h = max(60.0, box_top - box_bot)
            lines.append(f"{pr:.3f} {pg:.3f} {pb:.3f} rg {m:.2f} {box_bot:.2f} {cw:.2f} {box_h:.2f} re f")
            lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w {m:.2f} {box_bot:.2f} {cw:.2f} {box_h:.2f} re S")
            # Dot grid
            dy = box_bot + 14.0
            while dy < box_top - 8.0:
                dx = m + 14.0
                while dx < w - m - 8.0:
                    lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} rg {dx:.1f} {dy:.1f} 1.1 1.1 re f")
                    dx += 16.0
                dy += 16.0
            y = box_bot - 22.0

    # Footer colophon
    lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.5 w {m:.2f} 42 m {w - m:.2f} 42 l S")
    lines.append(
        f"BT /F4 7 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} 28 Td "
        f"({_pdf_esc(brief['title_concept'][:42])}   |   {size_label}   |   PAGE 0{page_num}) Tj ET"
    )
    return "\n".join(lines) + "\n"


def _render_wall_art_triptych_pdf(
    brief: dict[str, Any], pal: dict[str, str], w: float, h: float
) -> bytes:
    pr, pg, pb = _hex_to_rgb(pal["paper"])
    ir, ig, ib = _hex_to_rgb(pal["ink"])
    mr, mg, mb = _hex_to_rgb(pal["muted"])
    ar, ag, ab = _hex_to_rgb(pal["accent"])
    rr, rg, rb = _hex_to_rgb(pal["rule"])

    pad_x, pad_top, pad_bot = w * 0.13, h * 0.12, h * 0.18
    fw, fh = w - pad_x * 2, h - pad_top - pad_bot
    title = _pdf_esc(brief["title_concept"])
    edition = _pdf_esc(brief["edition_code"])

    # Plate I: Architectural Focal + Sun Circle
    cx, cy, r = pad_x + fw * 0.64, pad_bot + fh * 0.62, fw * 0.24
    k = r * 0.55228475
    p1 = "\n".join([
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 0 {w:.2f} {h:.2f} re f",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.7 w {pad_x:.2f} {pad_bot:.2f} {fw:.2f} {fh:.2f} re S",
        f"{ir:.3f} {ig:.3f} {ib:.3f} rg {pad_x + fw*0.08:.2f} {pad_bot + fh*0.12:.2f} {fw*0.54:.2f} {fh*0.68:.2f} re f",
        f"{ar:.3f} {ag:.3f} {ab:.3f} rg {cx+r:.2f} {cy:.2f} m {cx+r:.2f} {cy+k:.2f} {cx+k:.2f} {cy+r:.2f} {cx:.2f} {cy+r:.2f} c "
        f"{cx-k:.2f} {cy+r:.2f} {cx-r:.2f} {cy+k:.2f} {cx-r:.2f} {cy:.2f} c "
        f"{cx-r:.2f} {cy-k:.2f} {cx-k:.2f} {cy-r:.2f} {cx:.2f} {cy-r:.2f} c "
        f"{cx+k:.2f} {cy-r:.2f} {cx+r:.2f} {cy-k:.2f} {cx+r:.2f} {cy:.2f} c f",
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg {pad_x + fw*0.36:.2f} {pad_bot + fh*0.22:.2f} {fw*0.54:.2f} {fh*0.14:.2f} re f",
        f"BT /F3 15 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {pad_x:.2f} {pad_bot - 30:.2f} Td ({title}) Tj ET",
        f"BT /F4 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {pad_x:.2f} {pad_bot - 46:.2f} Td (PLATE I   /   ARCHITECTURAL FOCAL   /   {edition}) Tj ET",
    ]) + "\n"

    # Plate II: Counter-Balance Monoliths
    p2_lines = [
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 0 {w:.2f} {h:.2f} re f",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.7 w {pad_x:.2f} {pad_bot:.2f} {fw:.2f} {fh:.2f} re S",
    ]
    for idx, frac in enumerate((0.74, 0.52, 0.64, 0.38)):
        bx = pad_x + fw * (0.12 + idx * 0.20)
        col = f"{ar:.3f} {ag:.3f} {ab:.3f}" if idx == 1 else f"{ir:.3f} {ig:.3f} {ib:.3f}"
        p2_lines.append(f"{col} rg {bx:.2f} {pad_bot + fh*0.12:.2f} {fw*0.14:.2f} {fh*frac:.2f} re f")
    p2_lines.append(f"{ir:.3f} {ig:.3f} {ib:.3f} RG 1.4 w {pad_x + fw*0.08:.2f} {pad_bot + fh*0.12:.2f} m {pad_x + fw*0.92:.2f} {pad_bot + fh*0.12:.2f} l S")
    p2_lines.append(f"BT /F3 15 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {pad_x:.2f} {pad_bot - 30:.2f} Td ({title}) Tj ET")
    p2_lines.append(f"BT /F4 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {pad_x:.2f} {pad_bot - 46:.2f} Td (PLATE II   /   MONOLITH RHYTHM   /   {edition}) Tj ET")
    p2 = "\n".join(p2_lines) + "\n"

    # Plate III: Minimalist Horizon & Arch Study
    ax, ay, arad = pad_x + fw * 0.50, pad_bot + fh * 0.44, fw * 0.32
    ak = arad * 0.55228475
    p3 = "\n".join([
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 0 {w:.2f} {h:.2f} re f",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.7 w {pad_x:.2f} {pad_bot:.2f} {fw:.2f} {fh:.2f} re S",
        f"{ar:.3f} {ag:.3f} {ab:.3f} rg {ax - arad:.2f} {ay:.2f} m "
        f"{ax - arad:.2f} {ay + ak:.2f} {ax - ak:.2f} {ay + arad:.2f} {ax:.2f} {ay + arad:.2f} c "
        f"{ax + ak:.2f} {ay + arad:.2f} {ax + arad:.2f} {ay + ak:.2f} {ax + arad:.2f} {ay:.2f} c "
        f"{ax + arad:.2f} {pad_bot + fh*0.12:.2f} l {ax - arad:.2f} {pad_bot + fh*0.12:.2f} l f",
        f"{ir:.3f} {ig:.3f} {ib:.3f} rg {pad_x + fw*0.14:.2f} {pad_bot + fh*0.36:.2f} {fw*0.72:.2f} {fh*0.03:.2f} re f",
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg {pad_x + fw*0.38:.2f} {pad_bot + fh*0.12:.2f} {fw*0.24:.2f} {fh*0.24:.2f} re f",
        f"BT /F3 15 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {pad_x:.2f} {pad_bot - 30:.2f} Td ({title}) Tj ET",
        f"BT /F4 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {pad_x:.2f} {pad_bot - 46:.2f} Td (PLATE III   /   HORIZON & ARCH STUDY   /   {edition}) Tj ET",
    ]) + "\n"

    return _assemble_pdf([p1, p2, p3], w, h)


def _render_spreadsheet_guide_pdf(
    brief: dict[str, Any],
    blueprint: dict[str, Any],
    pal: dict[str, str],
    w: float,
    h: float,
    size_label: str,
) -> bytes:
    pr, pg, pb = _hex_to_rgb(pal["paper"])
    ir, ig, ib = _hex_to_rgb(pal["ink"])
    mr, mg, mb = _hex_to_rgb(pal["muted"])
    ar, ag, ab = _hex_to_rgb(pal["accent"])
    rr, rg, rb = _hex_to_rgb(pal["rule"])

    m = 48.0
    title = _pdf_esc(brief["title_concept"])
    edition = _pdf_esc(brief["edition_code"])
    steps = blueprint.get("setup_steps") or [
        "Open the included .xlsx workbook in Microsoft Excel or Google Sheets.",
        "Review Categories tab to match your business income & deductible expenses.",
        "Log transactions with 3-letter Month (Jan..Dec) for automatic Monthly_PL updates.",
        "Review Dashboard for Net Profit, Profit Margin, and 25% Tax Reserve.",
    ]

    p1 = [
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 {h - 116:.2f} {w:.2f} 116 re f",
        f"BT /F2 8.5 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {h - 40:.2f} Td (QUICK-START GUIDE   /   {edition}) Tj ET",
        f"BT /F3 22 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {m:.2f} {h - 74:.2f} Td ({title[:54]}) Tj ET",
        f"BT /F1 10 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} {h - 96:.2f} Td (5-Tab Automated Workbook for Microsoft Excel & Google Sheets) Tj ET",
    ]
    y = h - 158.0
    for idx, step in enumerate(steps[:4], start=1):
        p1.append(f"BT /F2 10 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {y:.2f} Td (STEP 0{idx}) Tj ET")
        p1.append(f"BT /F1 9.5 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {m:.2f} {y - 18:.2f} Td ({_pdf_esc(step[:92])}) Tj ET")
        p1.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.5 w {m:.2f} {y - 34:.2f} m {w - m:.2f} {y - 34:.2f} l S")
        y -= 66.0

    # List included categories right in the guide
    cats = blueprint.get("expense_categories") or []
    p1.append(f"BT /F2 9 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {y - 12:.2f} Td (PRE-CONFIGURED DEDUCTIBLE EXPENSE CATEGORIES) Tj ET")
    cy = y - 34.0
    for idx, cat in enumerate(cats[:8]):
        cx = m if idx % 2 == 0 else w / 2.0 + 10.0
        if idx % 2 == 0 and idx > 0:
            cy -= 20.0
        p1.append(f"BT /F1 9 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {cx:.2f} {cy:.2f} Td (- {_pdf_esc(cat[:36])}) Tj ET")
    p1.append(f"BT /F4 7.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} 32 Td ({edition}   |   {size_label}   |   QUICK-START GUIDE) Tj ET")
    return _assemble_pdf(["\n".join(p1) + "\n"], w, h)


def render_canva_access_pdf(brief: dict[str, Any], canva_url: str) -> bytes:
    """Renders a high-craft customer PDF with a REAL clickable URI link button to the Canva template."""
    w, h = 612.0, 792.0
    pal = PALETTES.get(brief["palette"], PALETTES["warm_linen"])
    pr, pg, pb = _hex_to_rgb(pal["paper"])
    ir, ig, ib = _hex_to_rgb(pal["ink"])
    mr, mg, mb = _hex_to_rgb(pal["muted"])
    ar, ag, ab = _hex_to_rgb(pal["accent"])
    rr, rg, rb = _hex_to_rgb(pal["rule"])

    m = 56.0
    title = _pdf_esc(brief["title_concept"])
    edition = _pdf_esc(brief["edition_code"])
    target_url = canva_url.strip() or "https://www.canva.com/"

    # Clickable button coordinates (PDF bottom-left origin)
    bx1, by1, bx2, by2 = 156.0, 356.0, 456.0, 412.0

    lines = [
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 0 {w:.2f} {h:.2f} re f",
        f"1 1 1 rg {m:.2f} {m:.2f} {w - m*2:.2f} {h - m*2:.2f} re f",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 1.0 w {m:.2f} {m:.2f} {w - m*2:.2f} {h - m*2:.2f} re S",
        f"BT /F2 9 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg 192 672 Td (THANK YOU FOR YOUR PURCHASE  /  {edition}) Tj ET",
        f"BT /F3 26 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg 94 616 Td ({title[:38]}) Tj ET",
        f"BT /F1 11 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 584 Td (Your editable Canva template is ready. Customize fonts, colors, and text free in Canva.) Tj ET",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w 94 552 m 518 552 l S",
        f"BT /F2 10 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg 94 516 Td (HOW TO ACCESS YOUR TEMPLATE) Tj ET",
        f"BT /F1 10 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg 94 492 Td (1. Sign in or create a free account at canva.com.) Tj ET",
        f"BT /F1 10 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg 94 470 Td (2. Click the button below to open your private template copy.) Tj ET",
        f"BT /F1 10 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg 94 448 Td (3. Edit freely, then click Share -> Download -> PDF Print for crisp 300 DPI output.) Tj ET",
        # Clickable Button
        f"{ar:.3f} {ag:.3f} {ab:.3f} rg {bx1:.2f} {by1:.2f} {bx2 - bx1:.2f} {by2 - by1:.2f} re f",
        f"BT /F2 12 Tf 1 1 1 rg 202 379 Td (OPEN TEMPLATE IN CANVA ->) Tj ET",
        f"BT /F4 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 316 Td (Direct link: {_pdf_esc(target_url[:76])}) Tj ET",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w 94 282 m 518 282 l S",
        f"BT /F2 9 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg 94 252 Td (PRINTING TIPS FOR STUDIO QUALITY) Tj ET",
        f"BT /F1 9.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 228 Td (- Download as PDF Print with CMYK or Best for Printing selected.) Tj ET",
        f"BT /F1 9.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 208 Td (- Print on 110 lb / 300 gsm uncoated matte cardstock for archival warmth.) Tj ET",
        f"BT /F1 9.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 188 Td (- Need help resizing? Message our Etsy shop anytime for quick support.) Tj ET",
    ]
    return _assemble_pdf(["\n".join(lines) + "\n"], w, h, page_links={0: [(bx1, by1, bx2, by2, target_url)]})


# ---------- 3. 5-Tab Live-Formula Excel & Google Sheets .xlsx Generator ----------
def build_rich_xlsx(brief: dict[str, Any], blueprint: dict[str, Any]) -> bytes:
    def sc(ref: str, txt: str, st: int = 0) -> str:
        return f'<c r="{ref}" t="inlineStr" s="{st}"><is><t>{html_esc(str(txt))}</t></is></c>'

    def nc(ref: str, val: float, st: int = 3) -> str:
        return f'<c r="{ref}" s="{st}"><v>{float(val):.2f}</v></c>'

    def fc(ref: str, formula: str, st: int = 3) -> str:
        return f'<c r="{ref}" s="{st}"><f>{html_esc(formula)}</f></c>'

    inc_cats = blueprint.get("income_categories") or ["Primary Revenue", "Digital Sales", "Other Income"]
    exp_cats = blueprint.get("expense_categories") or ["Supplies", "Software", "Marketing", "Fees", "Overhead"]
    txns = blueprint.get("sample_transactions") or []
    setup_steps = blueprint.get("setup_steps") or ["Replace sample rows in Transactions tab with your own entries."]

    # Sheet 1: Dashboard (KPIs + Live SUMIF Expense Breakdown by Category)
    cat_rows = []
    for idx, cat in enumerate(exp_cats[:10], start=11):
        cat_rows.append(
            f'<row r="{idx}">{sc(f"A{idx}", cat)}{fc(f"B{idx}", f"SUMIF(Transactions!$C$2:$C$500,A{idx},Transactions!$E$2:$E$500)")}'
            f'{fc(f"C{idx}", f"IF($B$5>0,B{idx}/$B$5,0)", 4)}</row>'
        )
    sheet1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="1" width="34" customWidth="1"/><col min="2" max="2" width="20" customWidth="1"/>'
        '<col min="3" max="3" width="32" customWidth="1"/></cols><sheetData>'
        f'<row r="1">{sc("A1", brief["title_concept"] + " — Executive Dashboard", 1)}</row>'
        f'<row r="3">{sc("A3", "Annual Metric", 2)}{sc("B3", "Amount (USD)", 2)}{sc("C3", "Formula Notes", 2)}</row>'
        f'<row r="4">{sc("A4", "Total Revenue")}{fc("B4", "SUM(Transactions!D2:D500)")}{sc("C4", "Auto-summed from Transactions")}</row>'
        f'<row r="5">{sc("A5", "Total Operating Expenses")}{fc("B5", "SUM(Transactions!E2:E500)")}{sc("C5", "Auto-summed deductible expenses")}</row>'
        f'<row r="6">{sc("A6", "Net Operating Profit")}{fc("B6", "B4-B5")}{sc("C6", "Total Revenue minus Expenses")}</row>'
        f'<row r="7">{sc("A7", "Net Profit Margin")}{fc("B7", "IF(B4>0,B6/B4,0)", 4)}{sc("C7", "Share of revenue kept as profit")}</row>'
        f'<row r="8">{sc("A8", "Estimated Tax Reserve (25%)")}{fc("B8", "MAX(0,B6*0.25)")}{sc("C8", "Suggested quarterly set-aside")}</row>'
        f'<row r="10">{sc("A10", "Expense Category Breakdown", 2)}{sc("B10", "Total Spent", 2)}{sc("C10", "% of Expenses", 2)}</row>'
        + "".join(cat_rows)
        + "</sheetData></worksheet>"
    )

    # Sheet 2: Monthly_PL (12-Month Live SUMIFS)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    m_rows = [
        f'<row r="1">{sc("A1", brief["title_concept"] + " — 12-Month Profit & Loss", 1)}</row>',
        f'<row r="3">{sc("A3", "Month", 2)}{sc("B3", "Revenue", 2)}{sc("C3", "Expenses", 2)}{sc("D3", "Net Profit", 2)}{sc("E3", "Margin %", 2)}</row>',
    ]
    for i, mon in enumerate(months, start=4):
        m_rows.append(
            f'<row r="{i}">{sc(f"A{i}", mon)}'
            f'{fc(f"B{i}", f"SUMIFS(Transactions!$D$2:$D$500,Transactions!$B$2:$B$500,A{i})")}'
            f'{fc(f"C{i}", f"SUMIFS(Transactions!$E$2:$E$500,Transactions!$B$2:$B$500,A{i})")}'
            f'{fc(f"D{i}", f"B{i}-C{i}")}'
            f'{fc(f"E{i}", f"IF(B{i}>0,D{i}/B{i},0)", 4)}</row>'
        )
    m_rows.append(
        f'<row r="16">{sc("A16", "ANNUAL TOTAL", 2)}{fc("B16", "SUM(B4:B15)")}{fc("C16", "SUM(C4:C15)")}'
        f'{fc("D16", "SUM(D4:D15)")}{fc("E16", "IF(B16>0,D16/B16,0)", 4)}</row>'
    )
    sheet2 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="1" width="16" customWidth="1"/><col min="2" max="5" width="18" customWidth="1"/></cols>'
        f"<sheetData>{''.join(m_rows)}</sheetData></worksheet>"
    )

    # Sheet 3: Transactions
    t_rows = [
        f'<row r="1">{sc("A1","Date",2)}{sc("B1","Month",2)}{sc("C1","Category",2)}{sc("D1","Income (USD)",2)}{sc("E1","Expense (USD)",2)}{sc("F1","Description",2)}{sc("G1","Notes",2)}</row>'
    ]
    for idx, row in enumerate(txns, start=2):
        t_rows.append(
            f'<row r="{idx}">'
            f'{sc(f"A{idx}", row.get("date", "2026-01-01"))}'
            f'{sc(f"B{idx}", row.get("month", "Jan"))}'
            f'{sc(f"C{idx}", row.get("category", "General"))}'
            f'{nc(f"D{idx}", float(row.get("income", 0.0)))}'
            f'{nc(f"E{idx}", float(row.get("expense", 0.0)))}'
            f'{sc(f"F{idx}", row.get("description", ""))}'
            f'{sc(f"G{idx}", row.get("notes", ""))}</row>'
        )
    sheet3 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="2" width="13" customWidth="1"/><col min="3" max="3" width="28" customWidth="1"/>'
        '<col min="4" max="5" width="16" customWidth="1"/><col min="6" max="6" width="34" customWidth="1"/><col min="7" max="7" width="22" customWidth="1"/></cols>'
        f"<sheetData>{''.join(t_rows)}</sheetData></worksheet>"
    )

    # Sheet 4: Categories
    c_rows = [
        f'<row r="1">{sc("A1", "Custom Categories Reference", 1)}</row>',
        f'<row r="3">{sc("A3", "Income Categories", 2)}{sc("B3", "Deductible Expense Categories", 2)}</row>',
    ]
    max_len = max(len(inc_cats), len(exp_cats))
    for i in range(max_len):
        r = i + 4
        ic = inc_cats[i] if i < len(inc_cats) else ""
        ec = exp_cats[i] if i < len(exp_cats) else ""
        c_rows.append(f'<row r="{r}">{sc(f"A{r}", ic)}{sc(f"B{r}", ec)}</row>')
    sheet4 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="2" width="34" customWidth="1"/></cols>'
        f"<sheetData>{''.join(c_rows)}</sheetData></worksheet>"
    )

    # Sheet 5: Setup_Guide
    g_rows = [f'<row r="1">{sc("A1", brief["title_concept"] + " — Setup Guide", 1)}</row>']
    for idx, step in enumerate(setup_steps, start=3):
        g_rows.append(f'<row r="{idx}">{sc(f"A{idx}", f"{idx - 2}. {step}")}</row>')
    sheet5 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="1" width="84" customWidth="1"/></cols>'
        f"<sheetData>{''.join(g_rows)}</sheetData></worksheet>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet4.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet5.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Dashboard" sheetId="1" r:id="rId1"/><sheet name="Monthly_PL" sheetId="2" r:id="rId2"/><sheet name="Transactions" sheetId="3" r:id="rId3"/><sheet name="Categories" sheetId="4" r:id="rId4"/><sheet name="Setup_Guide" sheetId="5" r:id="rId5"/></sheets></workbook>')
        zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/><Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet4.xml"/><Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet5.xml"/><Relationship Id="rId6" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        zf.writestr("xl/styles.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="3"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="14"/><color rgb="FF1E1D1A"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts><fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF2F5D46"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFF6F2EA"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="0" fontId="2" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="44" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="10" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs></styleSheet>')
        zf.writestr("xl/worksheets/sheet1.xml", sheet1)
        zf.writestr("xl/worksheets/sheet2.xml", sheet2)
        zf.writestr("xl/worksheets/sheet3.xml", sheet3)
        zf.writestr("xl/worksheets/sheet4.xml", sheet4)
        zf.writestr("xl/worksheets/sheet5.xml", sheet5)
    return buf.getvalue()


# ---------- 4. 5-Slide Etsy Listing Carousel (SVG + High-Res 2400x1800 PNG via Edge) ----------
def _find_headless_browser() -> str | None:
    for candidate in (
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ):
        if os.path.exists(candidate):
            return candidate
    return None


def _rasterize_svg_to_png(
    browser: str, svg_text: str, out_png: Path, width: int = 2400, height: int = 1800
) -> bool:
    """Uses signed headless Edge/Chrome to rasterize a crisp Etsy/Pinterest PNG photo."""
    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        f"<style>html,body{{margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;background:#F5F1E9;}}"
        f"svg{{width:{width}px;height:{height}px;display:block;}}</style></head><body>"
        f"{svg_text}</body></html>"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(html)
        tmp_path = Path(tmp.name)
    try:
        file_url = tmp_path.resolve().as_uri()
        res = subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                f"--window-size={width},{height}",
                f"--screenshot={out_png}",
                file_url,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
        )
        return res.returncode == 0 and out_png.exists() and out_png.stat().st_size > 4000
    except Exception:
        return False
    finally:
        tmp_path.unlink(missing_ok=True)


def render_etsy_carousel(
    brief: dict[str, Any],
    blueprint: dict[str, Any],
    mockups_dir: Path,
    bundle_slug: str,
) -> list[dict[str, Any]]:
    pal = PALETTES.get(brief["palette"], PALETTES["warm_linen"])
    slides = [
        (f"{brief['slug']}-01-hero-cover", _svg_hero_slide(brief, blueprint, pal), 2400, 1800),
        (f"{brief['slug']}-02-inside-look", _svg_inside_look_slide(brief, blueprint, pal), 2400, 1800),
        (f"{brief['slug']}-03-key-features", _svg_features_slide(brief, blueprint, pal), 2400, 1800),
        (f"{brief['slug']}-04-sizes-formats", _svg_formats_slide(brief, pal), 2400, 1800),
        (f"{brief['slug']}-05-how-it-works", _svg_how_it_works_slide(brief, pal), 2400, 1800),
        (f"{brief['slug']}-06-pinterest-pin-1000x1500", _svg_pinterest_pin(brief, blueprint, pal), 1000, 1500),
    ]

    browser = _find_headless_browser()
    assets: list[dict[str, Any]] = []

    for base_name, svg_text, w_px, h_px in slides:
        if browser:
            png_name = f"{base_name}.png"
            png_path = mockups_dir / png_name
            if _rasterize_svg_to_png(browser, svg_text, png_path, width=w_px, height=h_px):
                assets.append(
                    {
                        "name": png_name,
                        "kind": "mockup",
                        "mime_type": "image/png",
                        "relative_path": f"{bundle_slug}/mockups/{png_name}",
                        "bytes": png_path.stat().st_size,
                    }
                )
                continue

        svg_name = f"{base_name}.svg"
        svg_path = mockups_dir / svg_name
        svg_path.write_text(svg_text, encoding="utf-8")
        assets.append(
            {
                "name": svg_name,
                "kind": "mockup",
                "mime_type": "image/svg+xml",
                "relative_path": f"{bundle_slug}/mockups/{svg_name}",
                "bytes": svg_path.stat().st_size,
            }
        )

    return assets


def _svg_hero_slide(brief: dict[str, Any], blueprint: dict[str, Any], pal: dict[str, str]) -> str:
    title = html_esc(brief["title_concept"])
    subtitle = html_esc(blueprint.get("subtitle") or brief["subtitle"])
    edition = html_esc(brief["edition_code"])
    ptype = brief["product_type"]

    if ptype == "wall_art":
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<defs><filter id="sh" x="-15%" y="-15%" width="140%" height="140%"><feDropShadow dx="10" dy="22" stdDeviation="20" flood-color="#1E1914" flood-opacity="0.22"/></filter></defs>
<rect width="1600" height="1200" fill="#EFE8DC"/><rect y="980" width="1600" height="220" fill="#DDD3C2"/><line y1="980" x2="1600" y2="980" stroke="#C5B9A5" stroke-width="2"/>
<g transform="translate(115,155)" filter="url(#sh)"><rect width="410" height="560" fill="#B99164"/><rect x="16" y="16" width="378" height="528" fill="#FAF7F2"/><rect x="52" y="52" width="306" height="428" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect x="78" y="114" width="150" height="266" fill="{pal['ink']}"/><circle cx="250" cy="196" r="70" fill="{pal['accent']}"/><rect x="158" y="308" width="170" height="48" fill="{pal['paper']}"/><text x="52" y="510" font-family="Georgia,serif" font-size="12" fill="{pal['ink']}">PLATE I — {edition}</text></g>
<g transform="translate(595,155)" filter="url(#sh)"><rect width="410" height="560" fill="#B99164"/><rect x="16" y="16" width="378" height="528" fill="#FAF7F2"/><rect x="52" y="52" width="306" height="428" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect x="86" y="128" width="42" height="280" fill="{pal['ink']}"/><rect x="148" y="200" width="42" height="208" fill="{pal['accent']}"/><rect x="210" y="160" width="42" height="248" fill="{pal['ink']}"/><rect x="272" y="256" width="42" height="152" fill="{pal['ink']}"/><text x="52" y="510" font-family="Georgia,serif" font-size="12" fill="{pal['ink']}">PLATE II — {edition}</text></g>
<g transform="translate(1075,155)" filter="url(#sh)"><rect width="410" height="560" fill="#B99164"/><rect x="16" y="16" width="378" height="528" fill="#FAF7F2"/><rect x="52" y="52" width="306" height="428" fill="{pal['paper']}" stroke="{pal['rule']}"/><path d="M110,410 L110,235 A95,95 0 0,1 300,235 L300,410 Z" fill="{pal['accent']}"/><rect x="86" y="280" width="238" height="14" fill="{pal['ink']}"/><rect x="164" y="324" width="82" height="86" fill="{pal['paper']}"/><text x="52" y="510" font-family="Georgia,serif" font-size="12" fill="{pal['ink']}">PLATE III — {edition}</text></g>
<text x="115" y="1062" font-family="Georgia,serif" font-size="38" fill="{pal['ink']}">{title}</text>
<text x="115" y="1112" font-family="Arial,sans-serif" font-size="18" letter-spacing="2" fill="{pal['muted']}">SET OF 3 ARCHIVAL VECTOR PRINTS · 2:3 / 3:4 / 4:5 / A4 · INSTANT DOWNLOAD</text></svg>'''

    if ptype == "spreadsheet":
        cats = blueprint.get("expense_categories") or ["Supplies", "Software", "Marketing", "Fees"]
        cat_preview = "   ·   ".join(html_esc(c) for c in cats[:3])
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<defs><filter id="sh" x="-10%" y="-10%" width="125%" height="130%"><feDropShadow dx="0" dy="24" stdDeviation="24" flood-color="#1A1917" flood-opacity="0.18"/></filter></defs>
<rect width="1600" height="1200" fill="#EAE5DC"/>
<text x="110" y="106" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3" fill="{pal['accent']}">{edition}  /  5-TAB EXCEL &amp; GOOGLE SHEETS WORKBOOK</text>
<text x="110" y="164" font-family="Georgia,serif" font-size="44" fill="{pal['ink']}">{title}</text>
<g transform="translate(110,214)" filter="url(#sh)"><rect width="1380" height="830" rx="18" fill="#1C1C1A"/><rect x="24" y="24" width="1332" height="760" rx="6" fill="#FFF"/>
<rect x="24" y="24" width="1332" height="68" fill="{pal['paper']}"/><text x="58" y="66" font-family="Georgia,serif" font-size="22" fill="{pal['ink']}">{subtitle}</text><text x="1040" y="64" font-family="monospace" font-size="14" fill="{pal['accent']}">LIVE SUMIFS  ·  12-MONTH P&amp;L</text>
<g transform="translate(58,126)"><rect width="290" height="122" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="22" y="34" font-family="Arial,sans-serif" font-size="12" fill="{pal['muted']}">TOTAL REVENUE</text><text x="22" y="88" font-family="monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$48,920.00</text>
<rect x="318" width="290" height="122" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="340" y="34" font-family="Arial,sans-serif" font-size="12" fill="{pal['muted']}">EXPENSES</text><text x="340" y="88" font-family="monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$11,480.50</text>
<rect x="636" width="290" height="122" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="658" y="34" font-family="Arial,sans-serif" font-size="12" fill="{pal['accent']}">NET PROFIT</text><text x="658" y="88" font-family="monospace" font-size="32" font-weight="700" fill="{pal['accent']}">$37,439.50</text>
<rect x="954" width="310" height="122" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="976" y="34" font-family="Arial,sans-serif" font-size="12" fill="{pal['muted']}">TAX RESERVE (25%)</text><text x="976" y="88" font-family="monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$9,359.88</text></g>
<text x="58" y="294" font-family="Arial,sans-serif" font-size="14" font-weight="700" letter-spacing="1.5" fill="{pal['muted']}">TAILORED CATEGORIES:  {cat_preview}</text>
<g transform="translate(58,322)"><rect width="1264" height="44" fill="{pal['accent']}"/><text x="20" y="28" font-family="Arial,sans-serif" font-size="13" font-weight="700" fill="#FFF">MONTH       REVENUE          EXPENSES         NET PROFIT        MARGIN %</text>
<rect y="44" width="1264" height="54" fill="#FFF" stroke="{pal['rule']}"/><text x="20" y="78" font-family="monospace" font-size="15" fill="{pal['ink']}">Jan         $4,215.00        $940.50          $3,274.50         77.7%</text>
<rect y="98" width="1264" height="54" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="20" y="132" font-family="monospace" font-size="15" fill="{pal['ink']}">Feb         $4,680.00        $1,012.00        $3,668.00         78.4%</text>
<rect y="152" width="1264" height="54" fill="#FFF" stroke="{pal['rule']}"/><text x="20" y="186" font-family="monospace" font-size="15" fill="{pal['ink']}">Mar         $5,120.00        $1,105.00        $4,015.00         78.4%</text></g>
<g transform="translate(58,724)" font-family="Arial,sans-serif" font-size="13">
<rect width="136" height="36" fill="{pal['accent']}"/><text x="68" y="23" text-anchor="middle" fill="#FFF" font-weight="700">Dashboard</text>
<rect x="144" width="136" height="36" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="212" y="23" text-anchor="middle" fill="{pal['ink']}">Monthly_PL</text>
<rect x="288" width="144" height="36" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="360" y="23" text-anchor="middle" fill="{pal['ink']}">Transactions</text>
<rect x="440" width="130" height="36" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="505" y="23" text-anchor="middle" fill="{pal['ink']}">Categories</text>
<rect x="578" width="136" height="36" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="646" y="23" text-anchor="middle" fill="{pal['ink']}">Setup_Guide</text></g></g></svg>'''

    pages = blueprint.get("pages") or []
    p1_title = html_esc(pages[0].get("title", title) if pages else title)
    p2_title = html_esc(pages[1].get("title", "Page 2") if len(pages) > 1 else "Page 2")
    p1_b1 = html_esc((pages[0].get("blocks") or [{}])[0].get("heading", "SECTION 01") if pages else "SECTION 01")
    p1_b2 = html_esc((pages[0].get("blocks") or [{}, {}])[1].get("heading", "SECTION 02") if pages and len(pages[0].get("blocks", [])) > 1 else "SECTION 02")
    badge = "EDITABLE IN CANVA + PDF" if ptype == "canva_template" else "4-PAGE PRINTABLE BUNDLE"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<defs><filter id="sh" x="-12%" y="-12%" width="130%" height="130%"><feDropShadow dx="0" dy="22" stdDeviation="24" flood-color="#1E1B16" flood-opacity="0.16"/></filter></defs>
<rect width="1600" height="1200" fill="#E6DFD2"/>
<g transform="translate(88,128)">
<text y="0" font-family="Arial,sans-serif" font-size="14" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">{edition}  /  INSTANT DOWNLOAD</text>
<line y1="24" x2="72" y2="24" stroke="{pal['accent']}" stroke-width="2"/>
<text y="100" font-family="Georgia,serif" font-size="46" fill="{pal['ink']}">{title[:26]}</text>
<text y="156" font-family="Georgia,serif" font-size="46" fill="{pal['ink']}">{title[26:52]}</text>
<text y="216" font-family="Arial,sans-serif" font-size="21" fill="{pal['muted']}">{subtitle}</text>
<rect y="280" width="380" height="1" fill="{pal['rule']}"/>
<text y="324" font-family="Arial,sans-serif" font-size="18" fill="{pal['ink']}">4 Custom-Designed Pages Included</text>
<text y="358" font-family="Arial,sans-serif" font-size="18" fill="{pal['ink']}">US Letter (8.5 × 11 in) + ISO A4</text>
<text y="392" font-family="Arial,sans-serif" font-size="18" fill="{pal['ink']}">Razor-Sharp Vector PDF Print Files</text>
<rect y="476" width="290" height="48" rx="2" fill="{pal['ink']}"/>
<text x="145" y="506" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2" fill="#FFF">{badge}</text></g>
<g transform="translate(940,175) rotate(5)" filter="url(#sh)"><rect width="500" height="670" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect width="500" height="74" fill="#FFF"/><text x="34" y="46" font-family="Georgia,serif" font-size="20" fill="{pal['ink']}">{p2_title[:30]}</text><line x1="34" y1="74" x2="466" y2="74" stroke="{pal['accent']}" stroke-width="1.5"/>
<rect x="34" y="102" width="432" height="140" fill="#FFF" stroke="{pal['rule']}"/><rect x="34" y="262" width="432" height="180" fill="#FFF" stroke="{pal['rule']}"/><rect x="34" y="462" width="432" height="160" fill="#FFF" stroke="{pal['rule']}"/></g>
<g transform="translate(565,112)" filter="url(#sh)"><rect width="580" height="770" fill="#FFF"/><rect width="580" height="106" fill="{pal['paper']}"/><rect x="262" y="-14" width="56" height="28" rx="3" fill="#B5925B"/>
<text x="42" y="40" font-family="Arial,sans-serif" font-size="10" font-weight="700" letter-spacing="2" fill="{pal['accent']}">PAGE 01  /  {edition}</text>
<text x="42" y="76" font-family="Georgia,serif" font-size="24" fill="{pal['ink']}">{p1_title[:32]}</text>
<line x1="42" y1="106" x2="538" y2="106" stroke="{pal['accent']}" stroke-width="1.5"/>
<text x="42" y="144" font-family="Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="1.5" fill="{pal['accent']}">01  {p1_b1[:30]}</text>
<line x1="42" y1="184" x2="274" y2="184" stroke="{pal['rule']}"/><line x1="304" y1="184" x2="538" y2="184" stroke="{pal['rule']}"/>
<line x1="42" y1="226" x2="274" y2="226" stroke="{pal['rule']}"/><line x1="304" y1="226" x2="538" y2="226" stroke="{pal['rule']}"/>
<line x1="42" y1="268" x2="274" y2="268" stroke="{pal['rule']}"/><line x1="304" y1="268" x2="538" y2="268" stroke="{pal['rule']}"/>
<text x="42" y="324" font-family="Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="1.5" fill="{pal['accent']}">02  {p1_b2[:30]}</text>
<rect x="42" y="344" width="496" height="186" fill="{pal['paper']}" stroke="{pal['rule']}"/>
<line x1="42" y1="390" x2="538" y2="390" stroke="{pal['rule']}"/><line x1="42" y1="436" x2="538" y2="436" stroke="{pal['rule']}"/><line x1="42" y1="482" x2="538" y2="482" stroke="{pal['rule']}"/>
<rect x="42" y="564" width="496" height="154" fill="{pal['paper']}" stroke="{pal['rule']}"/></g></svg>'''


def _svg_inside_look_slide(brief: dict[str, Any], blueprint: dict[str, Any], pal: dict[str, str]) -> str:
    """Slide 2: Full Inside-Look Multi-Page or 5-Tab Spread Preview."""
    title = html_esc(brief["title_concept"])
    ptype = brief["product_type"]

    if ptype == "spreadsheet":
        tabs = [
            ("01  DASHBOARD", "Annual KPIs, Net Profit, Margin %, 25% Tax Reserve & Live SUMIF Categories"),
            ("02  MONTHLY P&L", "Full 12-Month Jan-Dec Revenue, Expenses & Profit via Live SUMIFS"),
            ("03  TRANSACTIONS", "Pre-formatted Ledger for up to 500 Annual Entries with Sample Data"),
            ("04  CATEGORIES", "Tailored Income & Deductible Tax Categories for Your Niche"),
        ]
        cards = []
        for idx, (heading, desc) in enumerate(tabs):
            cx = 100 + (idx % 2) * 715
            cy = 320 + (idx // 2) * 380
            cards.append(
                f'<g transform="translate({cx},{cy})"><rect width="685" height="340" fill="#FFF" stroke="{pal["rule"]}" stroke-width="1.5"/>'
                f'<rect width="685" height="58" fill="{pal["accent"]}"/><text x="28" y="37" font-family="monospace" font-size="16" font-weight="700" fill="#FFF">{heading}</text>'
                f'<text x="28" y="114" font-family="Georgia,serif" font-size="24" fill="{pal["ink"]}">{html_esc(desc[:44])}</text>'
                f'<text x="28" y="148" font-family="Georgia,serif" font-size="24" fill="{pal["ink"]}">{html_esc(desc[44:])}</text>'
                f'<rect x="28" y="190" width="629" height="114" fill="{pal["paper"]}" stroke="{pal["rule"]}"/></g>'
            )
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/>
<text x="100" y="132" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">INSIDE LOOK  /  ALL WORKBOOK TABS INCLUDED</text>
<text x="100" y="206" font-family="Georgia,serif" font-size="48" fill="{pal['ink']}">Every Tab Built &amp; Formula-Linked</text>
<text x="100" y="256" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">{title}  (+ Setup Guide Tab &amp; Quick-Start PDF)</text>
{"".join(cards)}</svg>'''

    pages = blueprint.get("pages") or [
        {"title": "Plate I — Focal Study", "blocks": [{"heading": "ARCHITECTURAL FORM"}]},
        {"title": "Plate II — Monoliths", "blocks": [{"heading": "COUNTER-BALANCE"}]},
        {"title": "Plate III — Horizon", "blocks": [{"heading": "ARCH & PROPORTION"}]},
        {"title": "Archival Print Guide", "blocks": [{"heading": "PAPER & FRAMING"}]},
    ]
    cards = []
    for idx, p in enumerate(pages[:4]):
        px = 92 + idx * 362
        pt = html_esc(str(p.get("title", f"Page {idx+1}"))[:24])
        blocks = p.get("blocks") or []
        b_lines = "".join(
            f'<text x="22" y="{130 + bi*128}" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="{pal["accent"]}">{html_esc(str(b.get("heading","SECTION"))[:26])}</text>'
            f'<rect x="22" y="{142 + bi*128}" width="286" height="86" fill="{pal["paper"]}" stroke="{pal["rule"]}"/>'
            for bi, b in enumerate(blocks[:3])
        )
        cards.append(
            f'<g transform="translate({px},315)"><rect width="330" height="690" fill="#FFF" stroke="{pal["rule"]}" stroke-width="1.5"/>'
            f'<rect width="330" height="82" fill="{pal["paper"]}"/>'
            f'<text x="22" y="32" font-family="monospace" font-size="11" fill="{pal["accent"]}">PAGE 0{idx+1}</text>'
            f'<text x="22" y="62" font-family="Georgia,serif" font-size="18" fill="{pal["ink"]}">{pt}</text>'
            f'<line x1="22" y1="82" x2="308" y2="82" stroke="{pal["accent"]}" stroke-width="1.2"/>{b_lines}</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/>
<text x="92" y="132" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">INSIDE LOOK  /  FULL BUNDLE PREVIEW</text>
<text x="92" y="206" font-family="Georgia,serif" font-size="48" fill="{pal['ink']}">Every Page Included in Your Download</text>
<text x="92" y="254" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">{title}</text>
{"".join(cards)}
<text x="92" y="1090" font-family="monospace" font-size="15" letter-spacing="2" fill="{pal['muted']}">CLEAN SWISS TYPOGRAPHY  ·  ZERO CLUTTER  ·  PRINT AS MANY COPIES AS YOU NEED</text></svg>'''


def _svg_features_slide(brief: dict[str, Any], blueprint: dict[str, Any], pal: dict[str, str]) -> str:
    callouts = blueprint.get("feature_callouts") or [
        "Custom-Tailored for This Exact Niche",
        "Crisp Vector Print Files (No Blurry Text)",
        "Instant Digital Download — Use Today",
        "Clean Editorial Layout with Generous Margins",
    ]
    cards = []
    for idx, feat in enumerate(callouts[:4]):
        cx = 120 + (idx % 2) * 696
        cy = 360 + (idx // 2) * 300
        cards.append(
            f'<g transform="translate({cx},{cy})"><rect width="664" height="260" fill="{pal["paper"]}" stroke="{pal["rule"]}" stroke-width="1.5"/>'
            f'<text x="42" y="76" font-family="Georgia,serif" font-size="46" fill="{pal["accent"]}">0{idx+1}</text>'
            f'<text x="42" y="156" font-family="Georgia,serif" font-size="29" fill="{pal["ink"]}">{html_esc(str(feat)[:34])}</text>'
            f'<text x="42" y="196" font-family="Georgia,serif" font-size="29" fill="{pal["ink"]}">{html_esc(str(feat)[34:])}</text></g>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/><rect x="56" y="56" width="1488" height="1088" fill="#FFF" stroke="{pal['rule']}" stroke-width="1.5"/>
<text x="120" y="156" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">WHY BUYERS CHOOSE THIS EDITION</text>
<text x="120" y="232" font-family="Georgia,serif" font-size="48" fill="{pal['ink']}">Designed for Real Daily Use</text>
<text x="120" y="282" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">{html_esc(brief['title_concept'])}</text>
{"".join(cards)}</svg>'''


def _svg_formats_slide(brief: dict[str, Any], pal: dict[str, str]) -> str:
    rows = "".join(
        f'<g transform="translate(120,{360 + i*116})"><text font-family="monospace" font-size="18" fill="{pal["accent"]}">0{i+1}</text>'
        f'<text x="72" font-family="Georgia,serif" font-size="30" fill="{pal["ink"]}">{html_esc(d)}</text>'
        f'<line y1="36" x2="1360" y2="36" stroke="{pal["rule"]}" stroke-width="1.2"/></g>'
        for i, d in enumerate(brief["dimensions"])
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/><rect x="56" y="56" width="1488" height="1088" fill="#FFF" stroke="{pal['rule']}" stroke-width="1.5"/>
<text x="120" y="156" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">SPECIFICATIONS &amp; INCLUDED FILES</text>
<text x="120" y="230" font-family="Georgia,serif" font-size="48" fill="{pal['ink']}">What's Inside Your Download</text>
<text x="120" y="278" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">{html_esc(brief['title_concept'])}</text>{rows}
<text x="120" y="1060" font-family="monospace" font-size="15" letter-spacing="2" fill="{pal['muted']}">INSTANT DIGITAL DOWNLOAD  ·  PRINT AT 100% SCALE FOR EXACT MARGINS</text></svg>'''


def _svg_how_it_works_slide(brief: dict[str, Any], pal: dict[str, str]) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/><rect x="56" y="56" width="1488" height="1088" fill="#FFF" stroke="{pal['rule']}" stroke-width="1.5"/>
<text x="120" y="156" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">HOW IT WORKS  /  {html_esc(brief['edition_code'])}</text>
<text x="120" y="232" font-family="Georgia,serif" font-size="50" fill="{pal['ink']}">Three Simple Steps</text>
<g transform="translate(120,340)">
<rect width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="40" y="76" font-family="Georgia,serif" font-size="54" fill="{pal['accent']}">01</text><text x="40" y="154" font-family="Georgia,serif" font-size="30" fill="{pal['ink']}">Purchase</text><text x="40" y="214" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">Complete checkout securely</text><text x="40" y="248" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">on Etsy. Zero shipping wait.</text>
<rect x="470" width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="510" y="76" font-family="Georgia,serif" font-size="54" fill="{pal['accent']}">02</text><text x="510" y="154" font-family="Georgia,serif" font-size="30" fill="{pal['ink']}">Download</text><text x="510" y="214" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">Open You → Purchases &amp;</text><text x="510" y="248" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">Reviews to save your ZIP.</text>
<rect x="940" width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="980" y="76" font-family="Georgia,serif" font-size="54" fill="{pal['accent']}">03</text><text x="980" y="154" font-family="Georgia,serif" font-size="30" fill="{pal['ink']}">Print or Edit</text><text x="980" y="214" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">Print crisp vector sheets or</text><text x="980" y="248" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">open directly in your app.</text></g>
<text x="120" y="1040" font-family="monospace" font-size="15" letter-spacing="2" fill="{pal['muted']}">DIGITAL DOWNLOAD ONLY  ·  NO PHYSICAL ITEM WILL BE SHIPPED</text></svg>'''


def _svg_pinterest_pin(brief: dict[str, Any], blueprint: dict[str, Any], pal: dict[str, str]) -> str:
    """Vertical 2:3 (1000x1500) Pinterest Pin optimized for mobile feed click-throughs."""
    title = brief["title_concept"]
    words = title.split()
    mid = max(1, len(words) // 2)
    line1 = html_esc(" ".join(words[:mid]))
    line2 = html_esc(" ".join(words[mid:]))
    subtitle = html_esc(blueprint.get("subtitle") or brief["subtitle"])
    callouts = blueprint.get("feature_callouts") or [
        "Instant Digital Download",
        "Clean Minimalist Layout",
        "Print-Ready Vector Quality",
    ]
    c1 = html_esc(str(callouts[0])[:42])
    c2 = html_esc(str(callouts[1] if len(callouts) > 1 else "Print at Home or Use Digitally")[:42])
    c3 = html_esc(str(callouts[2] if len(callouts) > 2 else "US Letter & ISO A4 Included")[:42])
    edition = html_esc(brief["edition_code"])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1500">
<defs><filter id="psh" x="-12%" y="-12%" width="130%" height="130%"><feDropShadow dx="0" dy="20" stdDeviation="22" flood-color="#1A1815" flood-opacity="0.18"/></filter></defs>
<rect width="1000" height="1500" fill="{pal['paper']}"/>
<rect x="44" y="44" width="912" height="1412" fill="none" stroke="{pal['rule']}" stroke-width="2"/>

<!-- Top Editorial Header -->
<rect x="260" y="96" width="480" height="44" rx="2" fill="{pal['accent']}"/>
<text x="500" y="124" text-anchor="middle" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3" fill="#FFF">INSTANT DIGITAL DOWNLOAD</text>

<text x="500" y="232" text-anchor="middle" font-family="Georgia,serif" font-size="56" fill="{pal['ink']}">{line1}</text>
<text x="500" y="298" text-anchor="middle" font-family="Georgia,serif" font-size="56" fill="{pal['ink']}">{line2}</text>
<text x="500" y="352" text-anchor="middle" font-family="Arial,sans-serif" font-size="22" fill="{pal['muted']}">{subtitle}</text>

<!-- Central Framed Proof Sheet -->
<g transform="translate(150,415)" filter="url(#psh)">
  <rect width="700" height="670" fill="#FFF"/>
  <rect width="700" height="110" fill="{pal['paper']}"/>
  <rect x="315" y="-16" width="70" height="32" rx="3" fill="#B5925B"/>
  <text x="48" y="46" font-family="monospace" font-size="13" letter-spacing="2" fill="{pal['accent']}">EDITION {edition}</text>
  <text x="48" y="84" font-family="Georgia,serif" font-size="26" fill="{pal['ink']}">{html_esc(title[:36])}</text>
  <line x1="48" y1="110" x2="652" y2="110" stroke="{pal['accent']}" stroke-width="1.8"/>

  <g transform="translate(48,158)">
    <rect width="604" height="118" fill="{pal['paper']}" stroke="{pal['rule']}"/>
    <text x="26" y="44" font-family="Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2" fill="{pal['accent']}">01  HIGHLIGHT</text>
    <text x="26" y="84" font-family="Georgia,serif" font-size="24" fill="{pal['ink']}">{c1}</text>

    <rect y="144" width="604" height="118" fill="{pal['paper']}" stroke="{pal['rule']}"/>
    <text x="26" y="188" font-family="Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2" fill="{pal['accent']}">02  INCLUDED</text>
    <text x="26" y="228" font-family="Georgia,serif" font-size="24" fill="{pal['ink']}">{c2}</text>

    <rect y="288" width="604" height="118" fill="{pal['paper']}" stroke="{pal['rule']}"/>
    <text x="26" y="332" font-family="Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2" fill="{pal['accent']}">03  QUALITY</text>
    <text x="26" y="372" font-family="Georgia,serif" font-size="24" fill="{pal['ink']}">{c3}</text>
  </g>
</g>

<!-- Bottom Call-To-Action -->
<rect x="210" y="1175" width="580" height="76" rx="3" fill="{pal['ink']}"/>
<text x="500" y="1222" text-anchor="middle" font-family="Arial,sans-serif" font-size="20" font-weight="700" letter-spacing="3" fill="#FFF">TAP TO SHOP ON ETSY  →</text>
<text x="500" y="1310" text-anchor="middle" font-family="monospace" font-size="16" letter-spacing="2" fill="{pal['muted']}">SAVE THIS PIN FOR LATER  ·  INSTANT DOWNLOAD</text>
</svg>'''


def build_pinterest_copy(brief: dict[str, Any], tags: list[str]) -> dict[str, str]:
    pin_title = f"{brief['title_concept']} | {brief['subtitle']}"[:100]
    hashtags = " ".join("#" + t.replace(" ", "") for t in tags[:6])
    pin_desc = (
        f"Looking for a clean, distraction-free {brief['title_concept'].lower()}? "
        f"Designed specifically for {brief['target_audience']}. "
        f"Includes {', '.join(brief['dimensions'][:2])}. "
        f"Instant digital download — print at home or use digitally today.\n\n{hashtags}"
    )
    board_map = {
        "spreadsheet": "Small Business Spreadsheets & Finance Templates",
        "wall_art": "Minimalist Gallery Wall Art & Printables",
        "canva_template": "Editable Canva Templates & Business Branding",
        "printable_planner": "Minimalist Planners, Forms & Organization Printables",
    }
    return {
        "pin_title": pin_title,
        "pin_description": pin_desc,
        "suggested_board": board_map.get(brief["product_type"], "Etsy Digital Downloads"),
    }
