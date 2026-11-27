"""High-craft Etsy digital product engine for Atelier (100% Python stdlib).

Upgraded Boutique Studio Edition:
- Editorial HTML/CSS-to-Vector-PDF press via signed headless Edge (`--print-to-pdf`) using
  real boutique Google Fonts (Newsreader + DM Sans + JetBrains Mono), thin-stroke SVG
  niche icons, generous archival margins, and a boutique Thank-You / Review card — with
  automatic fallback to pure-Python vector PDF 1.4 when headless Edge isn't available.
- Visual 5-tab live-formula Excel & Google Sheets `.xlsx` workbooks featuring:
  * Styled KPI summary cards, hairline borders, alternating row shading, and frozen headers
  * Live SUMIF category breakdown + 12-month SUMIFS Profit & Loss
  * Native embedded OpenXML Bar Chart (Monthly Revenue vs. Expenses) on `Monthly_PL`
  * Bonus 2-page printable Quick-Start & Quarterly Tax Prep Checklist PDF in every bundle
- 3-Plate coordinated Gallery Wall Art triptychs across 4 print ratios (2:3, 3:4, 4:5, A4).
- Clickable Canva Template Access PDFs with genuine PDF URI link annotations.
- 5-slide Etsy Listing Carousel (2400x1800 PNG) + Vertical 1000x1500 Pinterest Pin PNG.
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
        "accent_hex": "9C523B",
        "paper_hex": "F6F2EA",
        "ink_hex": "1E1D1A",
        "rule_hex": "DDD5C7",
    },
    "forest_sage": {
        "name": "Forest Sage",
        "paper": "#F3F5F1",
        "surface": "#FFFFFF",
        "ink": "#1A2420",
        "muted": "#586860",
        "accent": "#2F5D46",
        "rule": "#CFD9D1",
        "accent_hex": "2F5D46",
        "paper_hex": "F3F5F1",
        "ink_hex": "1A2420",
        "rule_hex": "CFD9D1",
    },
    "terracotta_clay": {
        "name": "Terracotta Clay",
        "paper": "#F7EFE8",
        "surface": "#FFFDFB",
        "ink": "#261B17",
        "muted": "#765B50",
        "accent": "#B84A2E",
        "rule": "#E2CFC2",
        "accent_hex": "B84A2E",
        "paper_hex": "F7EFE8",
        "ink_hex": "261B17",
        "rule_hex": "E2CFC2",
    },
    "charcoal_editorial": {
        "name": "Charcoal Editorial",
        "paper": "#F4F3F0",
        "surface": "#FFFFFF",
        "ink": "#141414",
        "muted": "#5D5D5A",
        "accent": "#3C4650",
        "rule": "#D4D2CC",
        "accent_hex": "3C4650",
        "paper_hex": "F4F3F0",
        "ink_hex": "141414",
        "rule_hex": "D4D2CC",
    },
}


def get_brand_kit() -> dict[str, str]:
    return {
        "shop_name": os.getenv("SHOP_NAME", "").strip() or "Atelier Press Studio",
        "shop_tagline": os.getenv("SHOP_TAGLINE", "").strip() or "Independent Digital Stationery & Templates",
        "shop_url": os.getenv("SHOP_URL", "").strip() or "etsy.com/shop/yourshop",
        "shop_email": os.getenv("SHOP_EMAIL", "").strip() or "Message us anytime on Etsy",
        "shop_coupon": os.getenv("SHOP_COUPON", "").strip() or "THANKYOU15",
    }


# ---------- Thin-Stroke Editorial SVG Niche Icons ----------
def _niche_svg_icon(keyword: str, color: str) -> str:
    kw = keyword.lower()
    if any(w in kw for w in ("salon", "hair", "barber", "booth", "beauty")):
        # Minimalist shears icon
        path = '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/><line x1="8.12" y1="8.12" x2="12" y2="12"/>'
    elif any(w in kw for w in ("pet", "dog", "cat", "groom", "sitter")):
        # Minimalist paw icon
        path = '<circle cx="11" cy="5.5" r="1.7"/><circle cx="15.5" cy="7.5" r="1.5"/><circle cx="6.5" cy="7.5" r="1.5"/><circle cx="18" cy="12" r="1.4"/><path d="M12 11.5c-3.2 0-5.2 2.4-5.2 4.7 0 1.6 1.2 2.3 2.7 2.3 1 0 1.7-.4 2.5-.4s1.5.4 2.5.4c1.5 0 2.7-.7 2.7-2.3 0-2.3-2-4.7-5.2-4.7z"/>'
    elif any(w in kw for w in ("nurs", "clinic", "shift", "patient", "med")):
        # Minimalist clinical cross / pulse
        path = '<path d="M12 5v14M5 12h14"/><rect x="3" y="3" width="18" height="18" rx="3"/>'
    elif any(w in kw for w in ("airbnb", "rental", "guest", "welcome", "host")):
        # Minimalist house key icon
        path = '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/><path d="M9.5 20v-6h5v6"/>'
    elif any(w in kw for w in ("sheet", "excel", "bookkeep", "budget", "tax", "cash")):
        # Minimalist ledger bars
        path = '<rect x="3" y="3" width="18" height="18" rx="2"/><line x1="8" y1="16" x2="8" y2="11"/><line x1="12" y1="16" x2="12" y2="8"/><line x1="16" y1="16" x2="16" y2="13"/>'
    else:
        # Editorial compass / studio grid mark
        path = '<rect x="3" y="4" width="18" height="17" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="9" y1="4" x2="9" y2="21"/>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">{path}</svg>'
    )


# ---------- 1. Niche-Aware Blueprint Resolution ----------
def resolve_blueprint(
    niche: dict[str, Any],
    title_concept: str,
    product_type: str,
    use_ai: bool = True,
) -> tuple[dict[str, Any], str]:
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
                    "Live 12-Month P&L + Embedded Bar Chart",
                    "Pre-Built Salon & Booth Tax Categories",
                    "Automatic 25% Quarterly Tax Reserve",
                    "Bonus Printable Tax Prep Checklist PDF",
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
                    {"date": "2026-04-06", "month": "Apr", "description": "Weekly Booth Rent - Studio Chair #4", "category": "Weekly Booth / Chair Rent", "income": 0.0, "expense": 275.0, "notes": "Recurring Monday"},
                    {"date": "2026-04-15", "month": "Apr", "description": "Spring Color & Extensions Payouts", "category": "Color & Balayage Services", "income": 1760.0, "expense": 0.0, "notes": "Square deposit"},
                ],
                "setup_steps": [
                    "Open the .xlsx file in Microsoft Excel or upload to Google Drive -> Open with Google Sheets.",
                    "Customize your chair rent and service categories on the Categories tab if needed.",
                    "Log weekly payouts and supply receipts in Transactions (use 3-letter Month: Jan, Feb, Mar...).",
                    "Review Dashboard and Monthly_PL anytime for automatic Net Profit, visual chart, and 25% Tax Reserve.",
                ],
            }

        return {
            "subtitle": "5-Tab Automated Financial Workbook",
            "feature_callouts": [
                "Auto-Calculating 12-Month P&L + Bar Chart",
                "Live SUMIF Category Expense Breakdown",
                "Built-In Quarterly Tax Reserve Tracker",
                "Bonus Printable Tax Prep Guide PDF",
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
                "Check Dashboard and Monthly_PL for automatic annual totals, chart, margins, and tax reserve.",
            ],
        }

    if any(w in kw for w in ("pet", "dog", "cat", "groom", "sitter", "board")):
        return {
            "subtitle": "4-Page Client Intake & Care Binder",
            "feature_callouts": [
                "4 Complete Client & Pet Care Forms",
                "Emergency Vet & Medication Chart Included",
                "Home Access & Daily Routine Checklist",
                "Boutique US Letter + ISO A4 Vector PDFs",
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
                "Boutique US Letter & ISO A4 Vector PDFs",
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
                "Boutique US Letter + ISO A4 Print Files",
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

    return {
        "subtitle": "4-Page Swiss-Grid Editorial Bundle",
        "feature_callouts": [
            "4 Coordinated Minimalist Print Layouts",
            "Daily Focus, Weekly Reset & Habit Cadence",
            "Distraction-Free Boutique Typography",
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


# ---------- 2. Boutique Editorial HTML/CSS -> Vector PDF Press (+ Pure-Python Fallback) ----------
def _find_headless_browser() -> str | None:
    for candidate in (
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ):
        if os.path.exists(candidate):
            return candidate
    return None


def _html_to_vector_pdf(browser: str, html_doc: str) -> bytes | None:
    """Uses signed headless Edge `--print-to-pdf` for true boutique typography & CSS Grid vector PDFs."""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp_html:
        tmp_html.write(html_doc)
        html_path = Path(tmp_html.name)
    pdf_path = html_path.with_suffix(".pdf")
    try:
        res = subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path}",
                html_path.resolve().as_uri(),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=25,
        )
        if res.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 2000:
            return pdf_path.read_bytes()
        return None
    except Exception:
        return None
    finally:
        html_path.unlink(missing_ok=True)
        pdf_path.unlink(missing_ok=True)


def _render_editorial_print_html(
    brief: dict[str, Any], blueprint: dict[str, Any], size_name: str
) -> str:
    pal = PALETTES.get(brief["palette"], PALETTES["warm_linen"])
    brand = get_brand_kit()
    shop_name = html_esc(brand["shop_name"])
    shop_url = html_esc(brand["shop_url"])
    shop_coupon = html_esc(brand["shop_coupon"])
    css_page = "8.5in 11in" if size_name == "us_letter" else "210mm 297mm"
    size_label = "US LETTER · 8.5 × 11 IN" if size_name == "us_letter" else "ISO A4 · 210 × 297 MM"
    icon_svg = _niche_svg_icon(f"{brief['title_concept']} {brief['product_type']}", pal["accent"])
    edition = html_esc(brief["edition_code"])

    ptype = brief["product_type"]
    pages_html: list[str] = []

    if ptype == "spreadsheet":
        steps = blueprint.get("setup_steps") or []
        exp_cats = blueprint.get("expense_categories") or []
        inc_cats = blueprint.get("income_categories") or []
        step_items = "".join(
            f'<div class="step-card"><div class="step-num">0{i}</div><div class="step-body">{html_esc(st)}</div></div>'
            for i, st in enumerate(steps[:4], start=1)
        )
        cat_chips = "".join(f'<span class="cat-chip">{html_esc(c)}</span>' for c in exp_cats[:8])
        inc_chips = "".join(f'<span class="cat-chip soft">{html_esc(c)}</span>' for c in inc_cats[:5])
        pages_html.append(
            f"""<section class="page">
              <div class="band">
                <div class="band-top"><span class="kicker">QUICK-START GUIDE &amp; SETUP  ·  {edition}</span><span class="folio">PAGE 01 / 02</span></div>
                <div class="title-row">{icon_svg}<h1>{html_esc(brief['title_concept'])}</h1></div>
                <p class="sub">{html_esc(blueprint.get('subtitle', '5-Tab Automated Financial Workbook'))} · Microsoft Excel &amp; Google Sheets</p>
              </div>
              <div class="body">
                <div class="sec-head">01  FOUR-STEP SETUP</div>
                <div class="steps-grid">{step_items}</div>
                <div class="sec-head" style="margin-top:24px">02  PRE-BUILT INCOME STREAMS</div>
                <div class="chip-wrap">{inc_chips}</div>
                <div class="sec-head" style="margin-top:22px">03  PRE-BUILT DEDUCTIBLE EXPENSE CATEGORIES</div>
                <div class="chip-wrap">{cat_chips}</div>
              </div>
              <footer><span>{edition}  ·  {size_label}</span><span>5-TAB LIVE FORMULA EDITION</span></footer>
            </section>"""
        )
        # Page 2: Printable Quarterly Tax Prep & Monthly Close Checklist (high-value bundle bonus!)
        pages_html.append(
            f"""<section class="page">
              <div class="band">
                <div class="band-top"><span class="kicker">BONUS PRINTABLE  ·  QUARTERLY TAX &amp; CLOSE CHECKLIST</span><span class="folio">PAGE 02 / 02</span></div>
                <div class="title-row">{icon_svg}<h1>Monthly Close &amp; Tax Prep Sheet</h1></div>
                <p class="sub">Keep printed beside your desk to stay audit-ready in 15 minutes a month.</p>
              </div>
              <div class="body">
                <div class="sec-head">01  END-OF-MONTH BOOKKEEPING CADENCE</div>
                <ul class="checklist">
                  <li><span class="cb"></span>Export monthly payouts &amp; bank statements into the Transactions tab</li>
                  <li><span class="cb"></span>Photograph and file every supply, software, and rent receipt</li>
                  <li><span class="cb"></span>Verify all Month labels use 3-letter codes (Jan–Dec) for Monthly_PL formulas</li>
                  <li><span class="cb"></span>Transfer 25% of Net Operating Profit into your dedicated Tax Savings account</li>
                  <li><span class="cb"></span>Review Dashboard Expense Breakdown to spot rising supply or fee ratios</li>
                </ul>
                <div class="sec-head" style="margin-top:22px">02  QUARTERLY ESTIMATED TAX LOG</div>
                <table><thead><tr><th>Quarter</th><th>Due Date</th><th>Net Profit</th><th>25% Reserve Paid</th><th>Conf. #</th></tr></thead>
                <tbody>
                  <tr><td>Q1 (Jan–Mar)</td><td>Apr 15</td><td></td><td></td><td></td></tr>
                  <tr><td>Q2 (Apr–May)</td><td>Jun 15</td><td></td><td></td><td></td></tr>
                  <tr><td>Q3 (Jun–Aug)</td><td>Sep 15</td><td></td><td></td><td></td></tr>
                  <tr><td>Q4 (Sep–Dec)</td><td>Jan 15</td><td></td><td></td><td></td></tr>
                </tbody></table>
                <div class="thankyou">
                  <strong>Thank you for supporting {shop_name}.</strong> Enjoy 15% off your next download with code <strong>{shop_coupon}</strong> at {shop_url}. If this workbook saves you hours, a quick Etsy review means the world to an independent studio.
                </div>
              </div>
              <footer><span>{shop_name}  ·  {edition}  ·  {size_label}</span><span>QUARTERLY TAX PREP BONUS</span></footer>
            </section>"""
        )
    else:
        pages = blueprint.get("pages") or []
        total = len(pages)
        for idx, page in enumerate(pages, start=1):
            blocks_html = []
            for b_idx, block in enumerate((page.get("blocks") or [])[:3], start=1):
                heading = html_esc(str(block.get("heading", f"SECTION 0{b_idx}")).upper())
                kind = block.get("kind", "notes_box")
                if kind == "field_grid":
                    f_items = "".join(
                        f'<div class="fg-item"><div class="fg-label">{html_esc(str(f))}</div><div class="fg-line"></div></div>'
                        for f in (block.get("fields") or [])[:6]
                    )
                    blocks_html.append(f'<div class="block"><div class="sec-head">0{b_idx}  {heading}</div><div class="fg">{f_items}</div></div>')
                elif kind == "table":
                    cols = [str(c) for c in (block.get("columns") or ["Item", "Details", "Notes"])][:4]
                    n_rows = max(3, min(7, int(block.get("rows", 5))))
                    ths = "".join(f"<th>{html_esc(c)}</th>" for c in cols)
                    trs = "".join("<tr>" + "".join("<td></td>" for _ in cols) + "</tr>" for _ in range(n_rows))
                    blocks_html.append(f'<div class="block"><div class="sec-head">0{b_idx}  {heading}</div><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>')
                elif kind == "checklist":
                    lis = "".join(
                        f'<li><span class="cb"></span>{html_esc(str(it))}</li>'
                        for it in (block.get("items") or [])[:6]
                    )
                    blocks_html.append(f'<div class="block"><div class="sec-head">0{b_idx}  {heading}</div><ul class="checklist">{lis}</ul></div>')
                else:
                    prompt = html_esc(str(block.get("prompt", "Notes & Additional Details")))
                    blocks_html.append(f'<div class="block"><div class="sec-head">0{b_idx}  {heading}</div><div class="notes-prompt">{prompt}</div><div class="notes-box"></div></div>')

            kicker = html_esc(str(page.get("kicker") or f"PAGE 0{idx} / {edition}"))
            ptitle = html_esc(str(page.get("title") or brief["title_concept"]))
            pages_html.append(
                f"""<section class="page">
                  <div class="band">
                    <div class="band-top"><span class="kicker">{kicker}</span><span class="folio">{edition}  ·  0{idx} / 0{total}</span></div>
                    <div class="title-row">{icon_svg}<h1>{ptitle}</h1></div>
                  </div>
                  <div class="body">{"".join(blocks_html)}</div>
                  <footer><span>{shop_name}  ·  {html_esc(brief['title_concept'])}  ·  {size_label}</span><span>CODE {shop_coupon} · PAGE 0{idx}</span></footer>
                </section>"""
            )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&display=swap" rel="stylesheet" />
<style>
  @page {{ size: {css_page}; margin: 0; }}
  * {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  html, body {{ margin: 0; padding: 0; background: #FFF; color: {pal['ink']}; font-family: 'DM Sans', 'Segoe UI', sans-serif; }}
  .page {{
    width: 100%; height: 100vh; display: flex; flex-direction: column;
    page-break-after: always; break-after: page; background: #FFFFFF;
  }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}
  .band {{
    background: {pal['paper']}; padding: 34px 48px 22px; border-bottom: 1.5px solid {pal['accent']};
  }}
  .band-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }}
  .kicker {{ font-family: 'JetBrains Mono', monospace; font-size: 9px; letter-spacing: 0.14em; text-transform: uppercase; color: {pal['accent']}; font-weight: 500; }}
  .folio {{ font-family: 'JetBrains Mono', monospace; font-size: 8.5px; color: {pal['muted']}; letter-spacing: 0.08em; }}
  .title-row {{ display: flex; align-items: center; gap: 12px; }}
  h1 {{ font-family: 'Newsreader', Georgia, serif; font-size: 25px; font-weight: 500; margin: 0; letter-spacing: -0.015em; color: {pal['ink']}; }}
  .sub {{ margin: 6px 0 0; font-size: 11px; color: {pal['muted']}; }}
  .body {{ flex: 1; padding: 26px 48px 18px; display: flex; flex-direction: column; gap: 20px; }}
  .sec-head {{
    font-family: 'JetBrains Mono', monospace; font-size: 9.5px; font-weight: 600;
    letter-spacing: 0.12em; color: {pal['accent']}; margin-bottom: 10px; text-transform: uppercase;
  }}
  .fg {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px 24px; }}
  .fg-label {{ font-size: 9px; color: {pal['muted']}; margin-bottom: 14px; text-transform: uppercase; letter-spacing: 0.05em; }}
  .fg-line {{ border-bottom: 0.8px solid {pal['rule']}; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 10px; }}
  th {{
    text-align: left; background: {pal['paper']}; color: {pal['ink']};
    font-family: 'JetBrains Mono', monospace; font-size: 8.5px; letter-spacing: 0.06em; text-transform: uppercase;
    padding: 7px 9px; border: 0.7px solid {pal['rule']}; font-weight: 600;
  }}
  td {{ height: 27px; padding: 6px 9px; border: 0.6px solid {pal['rule']}; font-size: 10px; color: {pal['ink']}; }}
  .checklist {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 9px; }}
  .checklist li {{
    display: flex; align-items: center; gap: 11px; font-size: 11px;
    padding-bottom: 7px; border-bottom: 0.5px solid {pal['rule']};
  }}
  .cb {{ width: 12px; height: 12px; border: 1.1px solid {pal['accent']}; border-radius: 1.5px; flex-shrink: 0; display: inline-block; }}
  .notes-prompt {{ font-size: 9.5px; color: {pal['muted']}; margin-bottom: 8px; }}
  .notes-box {{
    min-height: 110px; flex: 1; background-color: {pal['paper']}; border: 0.8px solid {pal['rule']}; border-radius: 2px;
    background-image: radial-gradient({pal['rule']} 1px, transparent 1px); background-size: 16px 16px;
  }}
  .steps-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  .step-card {{ background: {pal['paper']}; border: 0.8px solid {pal['rule']}; padding: 14px; border-radius: 2px; }}
  .step-num {{ font-family: 'Newsreader', Georgia, serif; font-size: 20px; color: {pal['accent']}; margin-bottom: 4px; }}
  .step-body {{ font-size: 10.5px; line-height: 1.45; }}
  .chip-wrap {{ display: flex; flex-wrap: wrap; gap: 7px; }}
  .cat-chip {{
    font-family: 'JetBrains Mono', monospace; font-size: 9px; padding: 5px 9px;
    background: {pal['paper']}; border: 0.7px solid {pal['rule']}; border-radius: 2px;
  }}
  .cat-chip.soft {{ background: #FFF; border-color: {pal['accent']}; color: {pal['accent']}; }}
  .thankyou {{
    margin-top: auto; padding: 14px 16px; background: {pal['paper']};
    border-left: 2.5px solid {pal['accent']}; font-size: 10px; line-height: 1.5; color: {pal['muted']};
  }}
  .thankyou strong {{ color: {pal['ink']}; }}
  footer {{
    padding: 12px 48px 18px; border-top: 0.6px solid {pal['rule']};
    display: flex; justify-content: space-between;
    font-family: 'JetBrains Mono', monospace; font-size: 8px; color: {pal['muted']}; letter-spacing: 0.08em;
  }}
</style>
</head>
<body>{"".join(pages_html)}</body>
</html>"""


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
    page_links = page_links or {}
    objects: list[str] = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "",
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

    # Prefer boutique HTML/CSS -> Vector PDF via signed headless Edge on Windows (real Google Fonts + SVG icons!)
    browser = _find_headless_browser()
    if browser and size_name in ("us_letter", "a4"):
        html_doc = _render_editorial_print_html(brief, blueprint, size_name)
        edge_pdf = _html_to_vector_pdf(browser, html_doc)
        if edge_pdf is not None:
            return edge_pdf

    # Pure-Python Vector PDF 1.4 fallback (always works offline / Linux)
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

        else:
            prompt = _pdf_esc(str(block.get("prompt", "Notes & Additional Details"))[:92])
            lines.append(f"BT /F1 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} {y:.2f} Td ({prompt}) Tj ET")
            box_top = y - 10.0
            box_bot = max(62.0, min(box_top - 86.0, 66.0 if b_idx == len(blocks) - 1 else box_top - 96.0))
            box_h = max(60.0, box_top - box_bot)
            lines.append(f"{pr:.3f} {pg:.3f} {pb:.3f} rg {m:.2f} {box_bot:.2f} {cw:.2f} {box_h:.2f} re f")
            lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w {m:.2f} {box_bot:.2f} {cw:.2f} {box_h:.2f} re S")
            dy = box_bot + 14.0
            while dy < box_top - 8.0:
                dx = m + 14.0
                while dx < w - m - 8.0:
                    lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} rg {dx:.1f} {dy:.1f} 1.1 1.1 re f")
                    dx += 16.0
                dy += 16.0
            y = box_bot - 22.0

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

    cats = blueprint.get("expense_categories") or []
    p1.append(f"BT /F2 9 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {y - 12:.2f} Td (PRE-CONFIGURED DEDUCTIBLE EXPENSE CATEGORIES) Tj ET")
    cy = y - 34.0
    for idx, cat in enumerate(cats[:8]):
        cx = m if idx % 2 == 0 else w / 2.0 + 10.0
        if idx % 2 == 0 and idx > 0:
            cy -= 20.0
        p1.append(f"BT /F1 9 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {cx:.2f} {cy:.2f} Td (- {_pdf_esc(cat[:36])}) Tj ET")
    p1.append(f"BT /F4 7.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} 32 Td ({edition}   |   {size_label}   |   PAGE 01 / 02) Tj ET")

    # Page 2: Quarterly Tax Prep Bonus Checklist
    p2 = [
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 {h - 104:.2f} {w:.2f} 104 re f",
        f"BT /F2 8.5 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {h - 38:.2f} Td (BONUS PRINTABLE   /   QUARTERLY TAX PREP) Tj ET",
        f"BT /F3 21 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {m:.2f} {h - 72:.2f} Td (Monthly Close & Quarterly Tax Checklist) Tj ET",
    ]
    checks = [
        "Export monthly payouts & bank statements into Transactions tab",
        "Save and organize all deductible supply, software, and rent receipts",
        "Verify all Month cells use 3-letter codes (Jan-Dec) for Monthly_PL",
        "Transfer 25% of Net Profit into dedicated Tax Reserve savings account",
        "Review Dashboard Expense Breakdown & Monthly Revenue vs Expense chart",
    ]
    qy = h - 146.0
    for chk in checks:
        p2.append(f"{ar:.3f} {ag:.3f} {ab:.3f} RG 0.8 w {m:.2f} {qy - 2:.2f} 10 10 re S")
        p2.append(f"BT /F1 10 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {m + 18:.2f} {qy:.2f} Td ({_pdf_esc(chk)}) Tj ET")
        p2.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.4 w {m + 18:.2f} {qy - 8:.2f} m {w - m:.2f} {qy - 8:.2f} l S")
        qy -= 30.0
    p2.append(f"BT /F4 7.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} 32 Td ({edition}   |   {size_label}   |   PAGE 02 / 02) Tj ET")

    return _assemble_pdf(["\n".join(p1) + "\n", "\n".join(p2) + "\n"], w, h)


def render_canva_access_pdf(brief: dict[str, Any], canva_url: str) -> bytes:
    w, h = 612.0, 792.0
    pal = PALETTES.get(brief["palette"], PALETTES["warm_linen"])
    brand = get_brand_kit()
    pr, pg, pb = _hex_to_rgb(pal["paper"])
    ir, ig, ib = _hex_to_rgb(pal["ink"])
    mr, mg, mb = _hex_to_rgb(pal["muted"])
    ar, ag, ab = _hex_to_rgb(pal["accent"])
    rr, rg, rb = _hex_to_rgb(pal["rule"])

    m = 56.0
    title = _pdf_esc(brief["title_concept"])
    edition = _pdf_esc(brief["edition_code"])
    shop_name = _pdf_esc(brand["shop_name"])
    shop_coupon = _pdf_esc(brand["shop_coupon"])
    shop_url = _pdf_esc(brand["shop_url"])
    target_url = canva_url.strip() or "https://www.canva.com/"
    bx1, by1, bx2, by2 = 156.0, 356.0, 456.0, 412.0

    lines = [
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 0 {w:.2f} {h:.2f} re f",
        f"1 1 1 rg {m:.2f} {m:.2f} {w - m*2:.2f} {h - m*2:.2f} re f",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 1.0 w {m:.2f} {m:.2f} {w - m*2:.2f} {h - m*2:.2f} re S",
        f"BT /F2 9 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg 94 672 Td ({shop_name.upper()}  /  THANK YOU  /  {edition}) Tj ET",
        f"BT /F3 26 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg 94 616 Td ({title[:38]}) Tj ET",
        f"BT /F1 11 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 584 Td (Your editable Canva template is ready. Customize fonts, colors, and text free in Canva.) Tj ET",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w 94 552 m 518 552 l S",
        f"BT /F2 10 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg 94 516 Td (HOW TO ACCESS YOUR TEMPLATE) Tj ET",
        f"BT /F1 10 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg 94 492 Td (1. Sign in or create a free account at canva.com.) Tj ET",
        f"BT /F1 10 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg 94 470 Td (2. Click the button below to open your private template copy.) Tj ET",
        f"BT /F1 10 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg 94 448 Td (3. Edit freely, then click Share -> Download -> PDF Print for crisp 300 DPI output.) Tj ET",
        f"{ar:.3f} {ag:.3f} {ab:.3f} rg {bx1:.2f} {by1:.2f} {bx2 - bx1:.2f} {by2 - by1:.2f} re f",
        f"BT /F2 12 Tf 1 1 1 rg 202 379 Td (OPEN TEMPLATE IN CANVA ->) Tj ET",
        f"BT /F4 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 316 Td (Direct link: {_pdf_esc(target_url[:76])}) Tj ET",
        f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w 94 282 m 518 282 l S",
        f"BT /F2 9 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg 94 252 Td (PRINTING TIPS & VIP REPEAT-BUYER CODE) Tj ET",
        f"BT /F1 9.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 228 Td (- Download as PDF Print on 110 lb / 300 gsm uncoated matte cardstock for archival warmth.) Tj ET",
        f"BT /F1 9.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 206 Td (- Enjoy 15% off your next template at {shop_url} with code: {shop_coupon}) Tj ET",
        f"BT /F1 9.5 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg 94 184 Td (- Questions or custom sizing? Message {shop_name} on Etsy anytime.) Tj ET",
    ]
    return _assemble_pdf(["\n".join(lines) + "\n"], w, h, page_links={0: [(bx1, by1, bx2, by2, target_url)]})


# ---------- 3. Visual 5-Tab Live-Formula .xlsx Workbook with Native Embedded Bar Chart ----------
def build_rich_xlsx(brief: dict[str, Any], blueprint: dict[str, Any]) -> bytes:
    """Produces a studio-polished 5-tab Excel & Google Sheets workbook with:
    - Hairline borders, alternating zebra row fills, bold totals, and palette-matched headers
    - Frozen header panes on Monthly_PL and Transactions
    - Native OpenXML Bar Chart (Monthly Revenue vs Expenses) embedded on Monthly_PL!
    """
    pal = PALETTES.get(brief["palette"], PALETTES["warm_linen"])
    accent_hex = pal["accent_hex"]
    paper_hex = pal["paper_hex"]
    ink_hex = pal["ink_hex"]
    rule_hex = pal["rule_hex"]

    # Style indices in xl/styles.xml:
    # 0 = default text + thin border
    # 1 = title banner (bold 14pt on warm paper)
    # 2 = table header (bold white on accent fill)
    # 3 = currency ($#,##0.00) + white fill + border
    # 4 = percent (0.0%) + white fill + border
    # 5 = zebra text + paper fill + border
    # 6 = zebra currency + paper fill + border
    # 7 = zebra percent + paper fill + border
    # 8 = KPI bold currency on paper fill + border
    # 9 = KPI bold percent on paper fill + border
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

    # Sheet 1: Dashboard (Styled KPI Summary + Live SUMIF Category Breakdown)
    cat_rows = []
    for idx, cat in enumerate(exp_cats[:10], start=11):
        z = idx % 2 == 1
        cat_rows.append(
            f'<row r="{idx}" ht="21" customHeight="1">'
            f'{sc(f"A{idx}", cat, 5 if z else 0)}'
            f'{fc(f"B{idx}", f"SUMIF(Transactions!$C$2:$C$500,A{idx},Transactions!$E$2:$E$500)", 6 if z else 3)}'
            f'{fc(f"C{idx}", f"IF($B$5>0,B{idx}/$B$5,0)", 7 if z else 4)}</row>'
        )
    sheet1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView tabSelected="1" workbookViewId="0"/></sheetViews>'
        '<cols><col min="1" max="1" width="34" customWidth="1"/><col min="2" max="2" width="22" customWidth="1"/>'
        '<col min="3" max="3" width="36" customWidth="1"/></cols><sheetData>'
        f'<row r="1" ht="30" customHeight="1">{sc("A1", brief["title_concept"] + " — Executive Dashboard", 1)}{sc("B1", "", 1)}{sc("C1", brief["edition_code"], 1)}</row>'
        f'<row r="3" ht="24" customHeight="1">{sc("A3", "Annual Metric", 2)}{sc("B3", "Amount (USD)", 2)}{sc("C3", "Formula Notes", 2)}</row>'
        f'<row r="4" ht="22" customHeight="1">{sc("A4", "Total Revenue", 0)}{fc("B4", "SUM(Transactions!D2:D500)", 8)}{sc("C4", "Auto-summed from Transactions", 0)}</row>'
        f'<row r="5" ht="22" customHeight="1">{sc("A5", "Total Operating Expenses", 5)}{fc("B5", "SUM(Transactions!E2:E500)", 6)}{sc("C5", "Auto-summed deductible expenses", 5)}</row>'
        f'<row r="6" ht="24" customHeight="1">{sc("A6", "Net Operating Profit", 0)}{fc("B6", "B4-B5", 8)}{sc("C6", "Total Revenue minus Expenses", 0)}</row>'
        f'<row r="7" ht="22" customHeight="1">{sc("A7", "Net Profit Margin", 5)}{fc("B7", "IF(B4>0,B6/B4,0)", 9)}{sc("C7", "Share of revenue kept as profit", 5)}</row>'
        f'<row r="8" ht="22" customHeight="1">{sc("A8", "Estimated Tax Reserve (25%)", 0)}{fc("B8", "MAX(0,B6*0.25)", 8)}{sc("C8", "Suggested quarterly set-aside", 0)}</row>'
        f'<row r="10" ht="24" customHeight="1">{sc("A10", "Expense Category Breakdown", 2)}{sc("B10", "Total Spent", 2)}{sc("C10", "% of Expenses", 2)}</row>'
        + "".join(cat_rows)
        + "</sheetData></worksheet>"
    )

    # Sheet 2: Monthly_PL (12-Month Live SUMIFS + Frozen Header + Embedded Native Bar Chart!)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    m_rows = [
        f'<row r="1" ht="30" customHeight="1">{sc("A1", brief["title_concept"] + " — 12-Month Profit & Loss", 1)}{sc("B1","",1)}{sc("C1","",1)}{sc("D1","",1)}{sc("E1","",1)}</row>',
        f'<row r="3" ht="24" customHeight="1">{sc("A3", "Month", 2)}{sc("B3", "Revenue", 2)}{sc("C3", "Expenses", 2)}{sc("D3", "Net Profit", 2)}{sc("E3", "Margin %", 2)}</row>',
    ]
    for i, mon in enumerate(months, start=4):
        z = i % 2 == 1
        m_rows.append(
            f'<row r="{i}" ht="21" customHeight="1">'
            f'{sc(f"A{i}", mon, 5 if z else 0)}'
            f'{fc(f"B{i}", f"SUMIFS(Transactions!$D$2:$D$500,Transactions!$B$2:$B$500,A{i})", 6 if z else 3)}'
            f'{fc(f"C{i}", f"SUMIFS(Transactions!$E$2:$E$500,Transactions!$B$2:$B$500,A{i})", 6 if z else 3)}'
            f'{fc(f"D{i}", f"B{i}-C{i}", 6 if z else 3)}'
            f'{fc(f"E{i}", f"IF(B{i}>0,D{i}/B{i},0)", 7 if z else 4)}</row>'
        )
    m_rows.append(
        f'<row r="16" ht="24" customHeight="1">{sc("A16", "ANNUAL TOTAL", 2)}{fc("B16", "SUM(B4:B15)", 8)}{fc("C16", "SUM(C4:C15)", 8)}'
        f'{fc("D16", "SUM(D4:D15)", 8)}{fc("E16", "IF(B16>0,D16/B16,0)", 9)}</row>'
    )
    sheet2 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheetViews><sheetView workbookViewId="0"><pane ySplit="3" topLeftCell="A4" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
        '<cols><col min="1" max="1" width="16" customWidth="1"/><col min="2" max="5" width="18" customWidth="1"/></cols>'
        f"<sheetData>{''.join(m_rows)}</sheetData>"
        '<drawing r:id="rId1"/></worksheet>'
    )

    # Sheet 3: Transactions (Frozen Row 1 Header + Zebra Shading)
    t_rows = [
        f'<row r="1" ht="24" customHeight="1">{sc("A1","Date",2)}{sc("B1","Month",2)}{sc("C1","Category",2)}{sc("D1","Income (USD)",2)}{sc("E1","Expense (USD)",2)}{sc("F1","Description",2)}{sc("G1","Notes",2)}</row>'
    ]
    for idx, row in enumerate(txns, start=2):
        z = idx % 2 == 1
        st_txt = 5 if z else 0
        st_num = 6 if z else 3
        t_rows.append(
            f'<row r="{idx}" ht="21" customHeight="1">'
            f'{sc(f"A{idx}", row.get("date", "2026-01-01"), st_txt)}'
            f'{sc(f"B{idx}", row.get("month", "Jan"), st_txt)}'
            f'{sc(f"C{idx}", row.get("category", "General"), st_txt)}'
            f'{nc(f"D{idx}", float(row.get("income", 0.0)), st_num)}'
            f'{nc(f"E{idx}", float(row.get("expense", 0.0)), st_num)}'
            f'{sc(f"F{idx}", row.get("description", ""), st_txt)}'
            f'{sc(f"G{idx}", row.get("notes", ""), st_txt)}</row>'
        )
    sheet3 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
        '<cols><col min="1" max="2" width="13" customWidth="1"/><col min="3" max="3" width="28" customWidth="1"/>'
        '<col min="4" max="5" width="16" customWidth="1"/><col min="6" max="6" width="36" customWidth="1"/><col min="7" max="7" width="22" customWidth="1"/></cols>'
        f"<sheetData>{''.join(t_rows)}</sheetData></worksheet>"
    )

    # Sheet 4: Categories
    c_rows = [
        f'<row r="1" ht="28" customHeight="1">{sc("A1", "Custom Categories Reference", 1)}{sc("B1", "", 1)}</row>',
        f'<row r="3" ht="24" customHeight="1">{sc("A3", "Income Categories", 2)}{sc("B3", "Deductible Expense Categories", 2)}</row>',
    ]
    max_len = max(len(inc_cats), len(exp_cats))
    for i in range(max_len):
        r = i + 4
        st = 5 if r % 2 == 1 else 0
        ic = inc_cats[i] if i < len(inc_cats) else ""
        ec = exp_cats[i] if i < len(exp_cats) else ""
        c_rows.append(f'<row r="{r}" ht="21" customHeight="1">{sc(f"A{r}", ic, st)}{sc(f"B{r}", ec, st)}</row>')
    sheet4 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="2" width="36" customWidth="1"/></cols>'
        f"<sheetData>{''.join(c_rows)}</sheetData></worksheet>"
    )

    # Sheet 5: Setup_Guide
    g_rows = [f'<row r="1" ht="28" customHeight="1">{sc("A1", brief["title_concept"] + " — Setup Guide", 1)}</row>']
    for idx, step in enumerate(setup_steps, start=3):
        g_rows.append(f'<row r="{idx}" ht="24" customHeight="1">{sc(f"A{idx}", f"{idx - 2}. {step}", 0)}</row>')
    sheet5 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="1" width="90" customWidth="1"/></cols>'
        f"<sheetData>{''.join(g_rows)}</sheetData></worksheet>"
    )

    # Native Embedded OpenXML Bar Chart (Monthly Revenue vs Expenses anchored at G3:O18 on Monthly_PL)
    chart1_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"
              xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
              xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <c:chart>
    <c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="1300" b="1"/><a:t>Monthly Revenue vs. Expenses</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>
    <c:plotArea>
      <c:layout/>
      <c:barChart>
        <c:barDir val="col"/><c:grouping val="clustered"/>
        <c:ser><c:idx val="0"/><c:order val="0"/>
          <c:tx><c:strRef><c:f>Monthly_PL!$B$3</c:f></c:strRef></c:tx>
          <c:spPr><a:solidFill><a:srgbClr val="{accent_hex}"/></a:solidFill></c:spPr>
          <c:cat><c:strRef><c:f>Monthly_PL!$A$4:$A$15</c:f></c:strRef></c:cat>
          <c:val><c:numRef><c:f>Monthly_PL!$B$4:$B$15</c:f></c:numRef></c:val>
        </c:ser>
        <c:ser><c:idx val="1"/><c:order val="1"/>
          <c:tx><c:strRef><c:f>Monthly_PL!$C$3</c:f></c:strRef></c:tx>
          <c:spPr><a:solidFill><a:srgbClr val="A89F91"/></a:solidFill></c:spPr>
          <c:cat><c:strRef><c:f>Monthly_PL!$A$4:$A$15</c:f></c:strRef></c:cat>
          <c:val><c:numRef><c:f>Monthly_PL!$C$4:$C$15</c:f></c:numRef></c:val>
        </c:ser>
        <c:axId val="1001"/><c:axId val="1002"/>
      </c:barChart>
      <c:catAx><c:axId val="1001"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="b"/><c:crossAx val="1002"/></c:catAx>
      <c:valAx><c:axId val="1002"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="l"/><c:majorGridlines/><c:crossAx val="1001"/></c:valAx>
    </c:plotArea>
    <c:legend><c:legendPos val="b"/><c:overlay val="0"/></c:legend>
  </c:chart>
</c:chartSpace>'''

    drawing1_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
          xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <xdr:twoCellAnchor>
    <xdr:from><xdr:col>6</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>2</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>
    <xdr:to><xdr:col>14</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>18</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>
    <xdr:graphicFrame macro="">
      <xdr:nvGraphicFramePr><xdr:cNvPr id="2" name="Revenue vs Expenses"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>
      <xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm>
      <a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">
        <c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"
                 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rId1"/>
      </a:graphicData></a:graphic>
    </xdr:graphicFrame>
    <xdr:clientData/>
  </xdr:twoCellAnchor>
</xdr:wsDr>'''

    styles_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="4">
    <font><sz val="11"/><color rgb="FF{ink_hex}"/><name val="Calibri"/></font>
    <font><b/><sz val="14"/><color rgb="FF{ink_hex}"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><color rgb="FF{ink_hex}"/><name val="Calibri"/></font>
  </fonts>
  <fills count="4">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF{accent_hex}"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF{paper_hex}"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FF{rule_hex}"/></left>
      <right style="thin"><color rgb="FF{rule_hex}"/></right>
      <top style="thin"><color rgb="FF{rule_hex}"/></top>
      <bottom style="thin"><color rgb="FF{rule_hex}"/></bottom>
      <diagonal/>
    </border>
  </borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="10">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/>
    <xf numFmtId="0" fontId="1" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
    <xf numFmtId="0" fontId="2" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="44" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="10" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="0" fontId="0" fillId="3" borderId="1" xfId="0" applyFill="1" applyBorder="1"/>
    <xf numFmtId="44" fontId="0" fillId="3" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="10" fontId="0" fillId="3" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="44" fontId="3" fillId="3" borderId="1" xfId="0" applyFont="1" applyNumberFormat="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="10" fontId="3" fillId="3" borderId="1" xfId="0" applyFont="1" applyNumberFormat="1" applyFill="1" applyBorder="1"/>
  </cellXfs>
</styleSheet>'''

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet4.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet5.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/><Override PartName="/xl/charts/chart1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/></Types>')
        zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Dashboard" sheetId="1" r:id="rId1"/><sheet name="Monthly_PL" sheetId="2" r:id="rId2"/><sheet name="Transactions" sheetId="3" r:id="rId3"/><sheet name="Categories" sheetId="4" r:id="rId4"/><sheet name="Setup_Guide" sheetId="5" r:id="rId5"/></sheets></workbook>')
        zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/><Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet4.xml"/><Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet5.xml"/><Relationship Id="rId6" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        zf.writestr("xl/worksheets/_rels/sheet2.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing1.xml"/></Relationships>')
        zf.writestr("xl/drawings/_rels/drawing1.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="../charts/chart1.xml"/></Relationships>')
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet1)
        zf.writestr("xl/worksheets/sheet2.xml", sheet2)
        zf.writestr("xl/worksheets/sheet3.xml", sheet3)
        zf.writestr("xl/worksheets/sheet4.xml", sheet4)
        zf.writestr("xl/worksheets/sheet5.xml", sheet5)
        zf.writestr("xl/drawings/drawing1.xml", drawing1_xml)
        zf.writestr("xl/charts/chart1.xml", chart1_xml)
    return buf.getvalue()


# ---------- 4. 5-Slide Etsy Listing Carousel + Vertical 1000x1500 Pinterest Pin ----------
def _rasterize_svg_to_png(
    browser: str, svg_text: str, out_png: Path, width: int = 2400, height: int = 1800
) -> bool:
    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<link href='https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;600;700&family=JetBrains+Mono:wght@500&family=Newsreader:opsz,wght@6..72,500;6..72,600&display=swap' rel='stylesheet'/>"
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
<g transform="translate(115,155)" filter="url(#sh)"><rect width="410" height="560" fill="#B99164"/><rect x="16" y="16" width="378" height="528" fill="#FAF7F2"/><rect x="52" y="52" width="306" height="428" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect x="78" y="114" width="150" height="266" fill="{pal['ink']}"/><circle cx="250" cy="196" r="70" fill="{pal['accent']}"/><rect x="158" y="308" width="170" height="48" fill="{pal['paper']}"/><text x="52" y="510" font-family="Newsreader,Georgia,serif" font-size="12" fill="{pal['ink']}">PLATE I — {edition}</text></g>
<g transform="translate(595,155)" filter="url(#sh)"><rect width="410" height="560" fill="#B99164"/><rect x="16" y="16" width="378" height="528" fill="#FAF7F2"/><rect x="52" y="52" width="306" height="428" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect x="86" y="128" width="42" height="280" fill="{pal['ink']}"/><rect x="148" y="200" width="42" height="208" fill="{pal['accent']}"/><rect x="210" y="160" width="42" height="248" fill="{pal['ink']}"/><rect x="272" y="256" width="42" height="152" fill="{pal['ink']}"/><text x="52" y="510" font-family="Newsreader,Georgia,serif" font-size="12" fill="{pal['ink']}">PLATE II — {edition}</text></g>
<g transform="translate(1075,155)" filter="url(#sh)"><rect width="410" height="560" fill="#B99164"/><rect x="16" y="16" width="378" height="528" fill="#FAF7F2"/><rect x="52" y="52" width="306" height="428" fill="{pal['paper']}" stroke="{pal['rule']}"/><path d="M110,410 L110,235 A95,95 0 0,1 300,235 L300,410 Z" fill="{pal['accent']}"/><rect x="86" y="280" width="238" height="14" fill="{pal['ink']}"/><rect x="164" y="324" width="82" height="86" fill="{pal['paper']}"/><text x="52" y="510" font-family="Newsreader,Georgia,serif" font-size="12" fill="{pal['ink']}">PLATE III — {edition}</text></g>
<text x="115" y="1062" font-family="Newsreader,Georgia,serif" font-size="42" fill="{pal['ink']}">{title}</text>
<text x="115" y="1112" font-family="DM Sans,Arial,sans-serif" font-size="18" letter-spacing="2" fill="{pal['muted']}">SET OF 3 ARCHIVAL VECTOR PRINTS · 2:3 / 3:4 / 4:5 / A4 · INSTANT DOWNLOAD</text></svg>'''

    if ptype == "spreadsheet":
        cats = blueprint.get("expense_categories") or ["Supplies", "Software", "Marketing", "Fees"]
        cat_preview = "  ·  ".join(html_esc(c) for c in cats[:3])
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<defs>
  <filter id="sh" x="-10%" y="-10%" width="125%" height="130%"><feDropShadow dx="0" dy="26" stdDeviation="26" flood-color="#1A1917" flood-opacity="0.2"/></filter>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#EFEAE0"/><stop offset="100%" stop-color="#DDD5C6"/></linearGradient>
</defs>
<rect width="1600" height="1200" fill="url(#bg)"/>
<rect x="108" y="64" width="380" height="36" rx="2" fill="{pal['accent']}"/>
<text x="298" y="88" text-anchor="middle" font-family="DM Sans,Arial,sans-serif" font-size="14" font-weight="700" letter-spacing="2.5" fill="#FFF">EXCEL + GOOGLE SHEETS · 5 TABS</text>
<text x="108" y="162" font-family="Newsreader,Georgia,serif" font-size="52" font-weight="600" fill="{pal['ink']}">{title}</text>
<g transform="translate(108,208)" filter="url(#sh)"><rect width="1384" height="845" rx="18" fill="#1C1C1A"/><rect x="24" y="24" width="1336" height="772" rx="6" fill="#FFF"/>
<rect x="24" y="24" width="1336" height="72" fill="{pal['paper']}"/><text x="58" y="68" font-family="Newsreader,Georgia,serif" font-size="24" fill="{pal['ink']}">{subtitle}</text><text x="980" y="66" font-family="JetBrains Mono,monospace" font-size="14" fill="{pal['accent']}">LIVE SUMIFS + EMBEDDED CHART</text>
<g transform="translate(58,128)"><rect width="290" height="124" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="22" y="34" font-family="DM Sans,Arial,sans-serif" font-size="12" font-weight="700" fill="{pal['muted']}">TOTAL REVENUE</text><text x="22" y="90" font-family="JetBrains Mono,monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$48,920</text>
<rect x="318" width="290" height="124" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="340" y="34" font-family="DM Sans,Arial,sans-serif" font-size="12" font-weight="700" fill="{pal['muted']}">EXPENSES</text><text x="340" y="90" font-family="JetBrains Mono,monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$11,480</text>
<rect x="636" width="290" height="124" fill="{pal['paper']}" stroke="{pal['accent']}" stroke-width="1.5"/><text x="658" y="34" font-family="DM Sans,Arial,sans-serif" font-size="12" font-weight="700" fill="{pal['accent']}">NET PROFIT</text><text x="658" y="90" font-family="JetBrains Mono,monospace" font-size="32" font-weight="700" fill="{pal['accent']}">$37,440</text>
<rect x="954" width="314" height="124" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="976" y="34" font-family="DM Sans,Arial,sans-serif" font-size="12" font-weight="700" fill="{pal['muted']}">TAX RESERVE (25%)</text><text x="976" y="90" font-family="JetBrains Mono,monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$9,360</text></g>

<!-- Embedded Chart Preview + Monthly Table side by side -->
<g transform="translate(58,286)">
  <rect width="650" height="390" fill="#FFF" stroke="{pal['rule']}"/>
  <rect width="650" height="42" fill="{pal['accent']}"/><text x="18" y="27" font-family="DM Sans,Arial,sans-serif" font-size="13" font-weight="700" fill="#FFF">MONTH       REVENUE         EXPENSES       NET PROFIT</text>
  <rect y="42" width="650" height="52" fill="#FFF" stroke="{pal['rule']}"/><text x="18" y="74" font-family="JetBrains Mono,monospace" font-size="14" fill="{pal['ink']}">Jan         $4,215          $940           $3,275</text>
  <rect y="94" width="650" height="52" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="18" y="126" font-family="JetBrains Mono,monospace" font-size="14" fill="{pal['ink']}">Feb         $4,680          $1,012         $3,668</text>
  <rect y="146" width="650" height="52" fill="#FFF" stroke="{pal['rule']}"/><text x="18" y="178" font-family="JetBrains Mono,monospace" font-size="14" fill="{pal['ink']}">Mar         $5,120          $1,105         $4,015</text>
  <rect y="198" width="650" height="52" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="18" y="230" font-family="JetBrains Mono,monospace" font-size="14" fill="{pal['ink']}">Apr         $5,490          $1,180         $4,310</text>
  <text x="18" y="310" font-family="DM Sans,Arial,sans-serif" font-size="12" font-weight="700" fill="{pal['muted']}">PRE-BUILT CATEGORIES:</text>
  <text x="18" y="338" font-family="DM Sans,Arial,sans-serif" font-size="14" fill="{pal['ink']}">{cat_preview}</text>

  <!-- Visual Bar Chart Box -->
  <rect x="680" width="588" height="390" fill="{pal['paper']}" stroke="{pal['rule']}"/>
  <text x="712" y="42" font-family="Newsreader,Georgia,serif" font-size="20" fill="{pal['ink']}">Monthly Revenue vs. Expenses</text>
  <g transform="translate(724,84)">
    <line x1="0" y1="240" x2="500" y2="240" stroke="{pal['rule']}" stroke-width="1.5"/>
    <rect x="20" y="96" width="32" height="144" fill="{pal['accent']}"/><rect x="56" y="196" width="24" height="44" fill="#A89F91"/>
    <rect x="120" y="76" width="32" height="164" fill="{pal['accent']}"/><rect x="156" y="190" width="24" height="50" fill="#A89F91"/>
    <rect x="220" y="54" width="32" height="186" fill="{pal['accent']}"/><rect x="256" y="186" width="24" height="54" fill="#A89F91"/>
    <rect x="320" y="36" width="32" height="204" fill="{pal['accent']}"/><rect x="356" y="182" width="24" height="58" fill="#A89F91"/>
    <rect x="420" y="24" width="32" height="216" fill="{pal['accent']}"/><rect x="456" y="176" width="24" height="64" fill="#A89F91"/>
    <g font-family="JetBrains Mono,monospace" font-size="12" fill="{pal['muted']}"><text x="26" y="264">JAN</text><text x="126" y="264">FEB</text><text x="226" y="264">MAR</text><text x="326" y="264">APR</text><text x="426" y="264">MAY</text></g>
  </g>
</g>

<g transform="translate(58,728)" font-family="DM Sans,Arial,sans-serif" font-size="13">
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
<defs>
  <filter id="sh" x="-12%" y="-12%" width="130%" height="130%"><feDropShadow dx="0" dy="22" stdDeviation="24" flood-color="#1E1B16" flood-opacity="0.18"/></filter>
  <linearGradient id="desk" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#ECE5D8"/><stop offset="100%" stop-color="#D9CEBC"/></linearGradient>
</defs>
<rect width="1600" height="1200" fill="url(#desk)"/>
<g transform="translate(86,120)">
<rect width="268" height="34" rx="2" fill="{pal['accent']}"/>
<text x="134" y="22" text-anchor="middle" font-family="DM Sans,Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2.5" fill="#FFF">INSTANT DOWNLOAD</text>
<text y="114" font-family="Newsreader,Georgia,serif" font-size="50" font-weight="600" fill="{pal['ink']}">{title[:22]}</text>
<text y="172" font-family="Newsreader,Georgia,serif" font-size="50" font-weight="600" fill="{pal['ink']}">{title[22:44]}</text>
<text y="232" font-family="DM Sans,Arial,sans-serif" font-size="21" fill="{pal['muted']}">{subtitle}</text>
<rect y="286" width="380" height="1" fill="{pal['rule']}"/>
<text y="330" font-family="DM Sans,Arial,sans-serif" font-size="19" fill="{pal['ink']}">4 Custom-Designed Editorial Pages</text>
<text y="366" font-family="DM Sans,Arial,sans-serif" font-size="19" fill="{pal['ink']}">US Letter (8.5 × 11 in) + ISO A4</text>
<text y="402" font-family="DM Sans,Arial,sans-serif" font-size="19" fill="{pal['ink']}">Crisp Boutique Vector PDF Files</text>
<rect y="486" width="310" height="52" rx="2" fill="{pal['ink']}"/>
<text x="155" y="518" text-anchor="middle" font-family="DM Sans,Arial,sans-serif" font-size="14" font-weight="700" letter-spacing="2" fill="#FFF">{badge}</text></g>
<g transform="translate(940,175) rotate(5)" filter="url(#sh)"><rect width="500" height="670" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect width="500" height="74" fill="#FFF"/><text x="34" y="46" font-family="Newsreader,Georgia,serif" font-size="20" fill="{pal['ink']}">{p2_title[:30]}</text><line x1="34" y1="74" x2="466" y2="74" stroke="{pal['accent']}" stroke-width="1.5"/>
<rect x="34" y="102" width="432" height="140" fill="#FFF" stroke="{pal['rule']}"/><rect x="34" y="262" width="432" height="180" fill="#FFF" stroke="{pal['rule']}"/><rect x="34" y="462" width="432" height="160" fill="#FFF" stroke="{pal['rule']}"/></g>
<g transform="translate(565,112)" filter="url(#sh)"><rect width="580" height="770" fill="#FFF"/><rect width="580" height="106" fill="{pal['paper']}"/><rect x="262" y="-14" width="56" height="28" rx="3" fill="#B5925B"/>
<text x="42" y="40" font-family="JetBrains Mono,monospace" font-size="10" font-weight="700" letter-spacing="2" fill="{pal['accent']}">PAGE 01  /  {edition}</text>
<text x="42" y="76" font-family="Newsreader,Georgia,serif" font-size="25" fill="{pal['ink']}">{p1_title[:32]}</text>
<line x1="42" y1="106" x2="538" y2="106" stroke="{pal['accent']}" stroke-width="1.5"/>
<text x="42" y="144" font-family="JetBrains Mono,monospace" font-size="11" font-weight="700" letter-spacing="1.5" fill="{pal['accent']}">01  {p1_b1[:30]}</text>
<line x1="42" y1="184" x2="274" y2="184" stroke="{pal['rule']}"/><line x1="304" y1="184" x2="538" y2="184" stroke="{pal['rule']}"/>
<line x1="42" y1="226" x2="274" y2="226" stroke="{pal['rule']}"/><line x1="304" y1="226" x2="538" y2="226" stroke="{pal['rule']}"/>
<line x1="42" y1="268" x2="274" y2="268" stroke="{pal['rule']}"/><line x1="304" y1="268" x2="538" y2="268" stroke="{pal['rule']}"/>
<text x="42" y="324" font-family="JetBrains Mono,monospace" font-size="11" font-weight="700" letter-spacing="1.5" fill="{pal['accent']}">02  {p1_b2[:30]}</text>
<rect x="42" y="344" width="496" height="186" fill="{pal['paper']}" stroke="{pal['rule']}"/>
<line x1="42" y1="390" x2="538" y2="390" stroke="{pal['rule']}"/><line x1="42" y1="436" x2="538" y2="436" stroke="{pal['rule']}"/><line x1="42" y1="482" x2="538" y2="482" stroke="{pal['rule']}"/>
<rect x="42" y="564" width="496" height="154" fill="{pal['paper']}" stroke="{pal['rule']}"/></g></svg>'''


def _svg_inside_look_slide(brief: dict[str, Any], blueprint: dict[str, Any], pal: dict[str, str]) -> str:
    title = html_esc(brief["title_concept"])
    ptype = brief["product_type"]

    if ptype == "spreadsheet":
        tabs = [
            ("01  DASHBOARD", "Annual KPIs, Net Profit, Margin %, 25% Tax Reserve & Live SUMIF Categories"),
            ("02  MONTHLY P&L + CHART", "12-Month Jan-Dec Live SUMIFS + Embedded Revenue vs Expense Bar Chart"),
            ("03  TRANSACTIONS", "Frozen-Header Ledger for 500 Annual Entries with Realistic Niche Samples"),
            ("04  CATEGORIES + PDF BONUS", "Tailored Tax Categories + 2-Page Printable Quarterly Tax Prep Checklist"),
        ]
        cards = []
        for idx, (heading, desc) in enumerate(tabs):
            cx = 100 + (idx % 2) * 715
            cy = 320 + (idx // 2) * 380
            cards.append(
                f'<g transform="translate({cx},{cy})"><rect width="685" height="340" fill="#FFF" stroke="{pal["rule"]}" stroke-width="1.5"/>'
                f'<rect width="685" height="58" fill="{pal["accent"]}"/><text x="28" y="37" font-family="JetBrains Mono,monospace" font-size="15" font-weight="700" fill="#FFF">{heading}</text>'
                f'<text x="28" y="114" font-family="Newsreader,Georgia,serif" font-size="24" fill="{pal["ink"]}">{html_esc(desc[:42])}</text>'
                f'<text x="28" y="148" font-family="Newsreader,Georgia,serif" font-size="24" fill="{pal["ink"]}">{html_esc(desc[42:])}</text>'
                f'<rect x="28" y="190" width="629" height="114" fill="{pal["paper"]}" stroke="{pal["rule"]}"/></g>'
            )
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/>
<text x="100" y="132" font-family="DM Sans,Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">INSIDE LOOK  /  5 WORKBOOK TABS + BONUS PDF</text>
<text x="100" y="206" font-family="Newsreader,Georgia,serif" font-size="48" fill="{pal['ink']}">Every Tab Built, Styled &amp; Formula-Linked</text>
<text x="100" y="256" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">{title}</text>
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
            f'<text x="22" y="{130 + bi*128}" font-family="JetBrains Mono,monospace" font-size="10" font-weight="700" fill="{pal["accent"]}">{html_esc(str(b.get("heading","SECTION"))[:26])}</text>'
            f'<rect x="22" y="{142 + bi*128}" width="286" height="86" fill="{pal["paper"]}" stroke="{pal["rule"]}"/>'
            for bi, b in enumerate(blocks[:3])
        )
        cards.append(
            f'<g transform="translate({px},315)"><rect width="330" height="690" fill="#FFF" stroke="{pal["rule"]}" stroke-width="1.5"/>'
            f'<rect width="330" height="82" fill="{pal["paper"]}"/>'
            f'<text x="22" y="32" font-family="JetBrains Mono,monospace" font-size="11" fill="{pal["accent"]}">PAGE 0{idx+1}</text>'
            f'<text x="22" y="62" font-family="Newsreader,Georgia,serif" font-size="18" fill="{pal["ink"]}">{pt}</text>'
            f'<line x1="22" y1="82" x2="308" y2="82" stroke="{pal["accent"]}" stroke-width="1.2"/>{b_lines}</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/>
<text x="92" y="132" font-family="DM Sans,Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">INSIDE LOOK  /  FULL BUNDLE PREVIEW</text>
<text x="92" y="206" font-family="Newsreader,Georgia,serif" font-size="48" fill="{pal['ink']}">Every Page Included in Your Download</text>
<text x="92" y="254" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">{title}</text>
{"".join(cards)}
<text x="92" y="1090" font-family="JetBrains Mono,monospace" font-size="15" letter-spacing="2" fill="{pal['muted']}">BOUTIQUE EDITORIAL TYPOGRAPHY  ·  ZERO CLUTTER  ·  UNLIMITED REPRINTS</text></svg>'''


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
            f'<text x="42" y="76" font-family="Newsreader,Georgia,serif" font-size="46" fill="{pal["accent"]}">0{idx+1}</text>'
            f'<text x="42" y="156" font-family="Newsreader,Georgia,serif" font-size="29" fill="{pal["ink"]}">{html_esc(str(feat)[:34])}</text>'
            f'<text x="42" y="196" font-family="Newsreader,Georgia,serif" font-size="29" fill="{pal["ink"]}">{html_esc(str(feat)[34:])}</text></g>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/><rect x="56" y="56" width="1488" height="1088" fill="#FFF" stroke="{pal['rule']}" stroke-width="1.5"/>
<text x="120" y="156" font-family="DM Sans,Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">WHY BUYERS CHOOSE THIS EDITION</text>
<text x="120" y="232" font-family="Newsreader,Georgia,serif" font-size="48" fill="{pal['ink']}">Designed for Real Daily Use</text>
<text x="120" y="282" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">{html_esc(brief['title_concept'])}</text>
{"".join(cards)}</svg>'''


def _svg_formats_slide(brief: dict[str, Any], pal: dict[str, str]) -> str:
    rows = "".join(
        f'<g transform="translate(120,{360 + i*116})"><text font-family="JetBrains Mono,monospace" font-size="18" fill="{pal["accent"]}">0{i+1}</text>'
        f'<text x="72" font-family="Newsreader,Georgia,serif" font-size="30" fill="{pal["ink"]}">{html_esc(d)}</text>'
        f'<line y1="36" x2="1360" y2="36" stroke="{pal["rule"]}" stroke-width="1.2"/></g>'
        for i, d in enumerate(brief["dimensions"])
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/><rect x="56" y="56" width="1488" height="1088" fill="#FFF" stroke="{pal['rule']}" stroke-width="1.5"/>
<text x="120" y="156" font-family="DM Sans,Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">SPECIFICATIONS &amp; INCLUDED FILES</text>
<text x="120" y="230" font-family="Newsreader,Georgia,serif" font-size="48" fill="{pal['ink']}">What's Inside Your Download</text>
<text x="120" y="278" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">{html_esc(brief['title_concept'])}</text>{rows}
<text x="120" y="1060" font-family="JetBrains Mono,monospace" font-size="15" letter-spacing="2" fill="{pal['muted']}">INSTANT DIGITAL DOWNLOAD  ·  PRINT AT 100% SCALE FOR EXACT MARGINS</text></svg>'''


def _svg_how_it_works_slide(brief: dict[str, Any], pal: dict[str, str]) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/><rect x="56" y="56" width="1488" height="1088" fill="#FFF" stroke="{pal['rule']}" stroke-width="1.5"/>
<text x="120" y="156" font-family="DM Sans,Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">HOW IT WORKS  /  {html_esc(brief['edition_code'])}</text>
<text x="120" y="232" font-family="Newsreader,Georgia,serif" font-size="50" fill="{pal['ink']}">Three Simple Steps</text>
<g transform="translate(120,340)">
<rect width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="40" y="76" font-family="Newsreader,Georgia,serif" font-size="54" fill="{pal['accent']}">01</text><text x="40" y="154" font-family="Newsreader,Georgia,serif" font-size="30" fill="{pal['ink']}">Purchase</text><text x="40" y="214" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">Complete checkout securely</text><text x="40" y="248" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">on Etsy. Zero shipping wait.</text>
<rect x="470" width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="510" y="76" font-family="Newsreader,Georgia,serif" font-size="54" fill="{pal['accent']}">02</text><text x="510" y="154" font-family="Newsreader,Georgia,serif" font-size="30" fill="{pal['ink']}">Download</text><text x="510" y="214" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">Open You → Purchases &amp;</text><text x="510" y="248" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">Reviews to save your ZIP.</text>
<rect x="940" width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="980" y="76" font-family="Newsreader,Georgia,serif" font-size="54" fill="{pal['accent']}">03</text><text x="980" y="154" font-family="Newsreader,Georgia,serif" font-size="30" fill="{pal['ink']}">Print or Edit</text><text x="980" y="214" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">Print crisp vector sheets or</text><text x="980" y="248" font-family="DM Sans,Arial,sans-serif" font-size="20" fill="{pal['muted']}">open directly in your app.</text></g>
<text x="120" y="1040" font-family="JetBrains Mono,monospace" font-size="15" letter-spacing="2" fill="{pal['muted']}">DIGITAL DOWNLOAD ONLY  ·  NO PHYSICAL ITEM WILL BE SHIPPED</text></svg>'''


def _svg_pinterest_pin(brief: dict[str, Any], blueprint: dict[str, Any], pal: dict[str, str]) -> str:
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
    brand_label = html_esc(get_brand_kit()["shop_name"].upper()[:28])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1500">
<defs><filter id="psh" x="-12%" y="-12%" width="130%" height="130%"><feDropShadow dx="0" dy="20" stdDeviation="22" flood-color="#1A1815" flood-opacity="0.18"/></filter></defs>
<rect width="1000" height="1500" fill="{pal['paper']}"/>
<rect x="44" y="44" width="912" height="1412" fill="none" stroke="{pal['rule']}" stroke-width="2"/>
<rect x="260" y="96" width="480" height="44" rx="2" fill="{pal['accent']}"/>
<text x="500" y="124" text-anchor="middle" font-family="DM Sans,Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3" fill="#FFF">INSTANT DIGITAL DOWNLOAD</text>
<text x="500" y="232" text-anchor="middle" font-family="Newsreader,Georgia,serif" font-size="56" fill="{pal['ink']}">{line1}</text>
<text x="500" y="298" text-anchor="middle" font-family="Newsreader,Georgia,serif" font-size="56" fill="{pal['ink']}">{line2}</text>
<text x="500" y="352" text-anchor="middle" font-family="DM Sans,Arial,sans-serif" font-size="22" fill="{pal['muted']}">{subtitle}</text>
<g transform="translate(150,415)" filter="url(#psh)">
  <rect width="700" height="670" fill="#FFF"/><rect width="700" height="110" fill="{pal['paper']}"/><rect x="315" y="-16" width="70" height="32" rx="3" fill="#B5925B"/>
  <text x="48" y="46" font-family="JetBrains Mono,monospace" font-size="13" letter-spacing="2" fill="{pal['accent']}">EDITION {edition}</text>
  <text x="48" y="84" font-family="Newsreader,Georgia,serif" font-size="26" fill="{pal['ink']}">{html_esc(title[:36])}</text>
  <line x1="48" y1="110" x2="652" y2="110" stroke="{pal['accent']}" stroke-width="1.8"/>
  <g transform="translate(48,158)">
    <rect width="604" height="118" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="26" y="44" font-family="DM Sans,Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2" fill="{pal['accent']}">01  HIGHLIGHT</text><text x="26" y="84" font-family="Newsreader,Georgia,serif" font-size="24" fill="{pal['ink']}">{c1}</text>
    <rect y="144" width="604" height="118" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="26" y="188" font-family="DM Sans,Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2" fill="{pal['accent']}">02  INCLUDED</text><text x="26" y="228" font-family="Newsreader,Georgia,serif" font-size="24" fill="{pal['ink']}">{c2}</text>
    <rect y="288" width="604" height="118" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="26" y="332" font-family="DM Sans,Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2" fill="{pal['accent']}">03  QUALITY</text><text x="26" y="372" font-family="Newsreader,Georgia,serif" font-size="24" fill="{pal['ink']}">{c3}</text>
  </g>
</g>
<rect x="210" y="1175" width="580" height="76" rx="3" fill="{pal['ink']}"/>
<text x="500" y="1222" text-anchor="middle" font-family="DM Sans,Arial,sans-serif" font-size="20" font-weight="700" letter-spacing="3" fill="#FFF">TAP TO SHOP ON ETSY  →</text>
<text x="500" y="1310" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="15" letter-spacing="2" fill="{pal['muted']}">{brand_label}  ·  SAVE THIS PIN FOR LATER</text></svg>'''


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
