"""Signed-runtime local desktop engine for Atelier (100% Python stdlib).

Implements the exact same REST API, vector PDF 1.4 generator, live-formula .xlsx
workbook generator, studio SVG mockup renderer, Etsy Open API v3 draft publisher,
Canva Connect API client, and native Windows Explorer actions as the Rust `atelier`
binary, so Atelier runs immediately on Windows machines where Smart App Control
blocks locally compiled unsigned Rust executables (os error 4551).
"""

from __future__ import annotations

import csv
import io
import json
import math
import mimetypes
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from datetime import datetime, timezone
from html import escape as html_esc
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import ai_router
import product_engine

ATELIER_DIR = Path(__file__).resolve().parent
WEB_DIR = ATELIER_DIR / "web"
DATA_DIR = ATELIER_DIR / "data"
OUTPUT_DIR = ATELIER_DIR / "output"
DB_PATH = DATA_DIR / "atelier_db.json"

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


def load_dotenv() -> None:
    for candidate in (ATELIER_DIR / ".env", ATELIER_DIR.parent / ".env"):
        if not candidate.exists():
            continue
        for raw in candidate.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "studio-edition"


def title_case(text: str) -> str:
    upper_words = {"adhd", "pdf", "diy", "us", "a4"}
    return " ".join(
        w.upper() if w.lower() in upper_words else w.capitalize()
        for w in text.split()
    )


def infer_product_type(keyword: str) -> str:
    low = keyword.lower()
    if "art" in low or "poster" in low or ("print" in low and "planner" not in low):
        return "wall_art"
    if any(k in low for k in ("sheet", "excel", "bookkeep", "budget")):
        return "spreadsheet"
    if any(k in low for k in ("canva", "invite", "sign")):
        return "canva_template"
    return "printable_planner"


def compute_score(b: dict[str, float]) -> float:
    low_comp = max(0.0, min(10.0, 10.0 - b["competition"]))
    raw = (
        b["demand"] * 0.34
        + low_comp * 0.28
        + b["price_margin"] * 0.16
        + b["buyer_intent"] * 0.14
        + b["seasonal_fit"] * 0.08
    )
    return round(raw, 2)


def curated_seed_niches() -> list[dict[str, Any]]:
    seeds = [
        (
            "salon booth renter bookkeeping spreadsheet",
            "spreadsheet",
            "Independent hairstylists, estheticians & barbers tracking booth rent and tax deductions",
            16.50,
            2900,
            1450,
            "Evergreen (Q1 tax peak)",
            {"demand": 7.6, "competition": 2.4, "price_margin": 9.1, "buyer_intent": 9.5, "seasonal_fit": 8.6},
            "Strong 0-review starter: ultra-specific profession utility with very low Etsy competition and $16+ margin.",
            ["hairstylist income expense excel", "booth rent tax tracker sheet", "esthetician bookkeeping template"],
        ),
        (
            "pet sitter client intake form printable",
            "printable_planner",
            "Independent pet sitters, dog walkers & home boarders onboarding new clients",
            9.50,
            3400,
            2100,
            "Evergreen (Summer + Holiday travel)",
            {"demand": 7.8, "competition": 2.9, "price_margin": 7.6, "buyer_intent": 9.2, "seasonal_fit": 8.4},
            "Strong 0-review starter: buyers need a clean vet-release + feeding checklist immediately and rarely care about review count.",
            ["dog walker intake sheet pdf", "pet care emergency form bundle", "dog boarding questionnaire template"],
        ),
        (
            "nursing clinical shift brain sheet pdf",
            "printable_planner",
            "RN students & ICU/Med-Surg nurses organizing 12-hour patient handoffs",
            8.90,
            5100,
            3600,
            "Evergreen (Fall/Spring semester spikes)",
            {"demand": 8.3, "competition": 3.5, "price_margin": 7.4, "buyer_intent": 9.4, "seasonal_fit": 8.5},
            "Strong 0-review starter: crisp Swiss grid beats cluttered pastel sheets for 4-patient & 6-patient clinical shifts.",
            ["med surg nurse report sheet", "nursing student clinical organizer", "12 hour shift handoff pdf"],
        ),
        (
            "airbnb host house rules welcome book template",
            "canva_template",
            "New short-term rental & cabin hosts setting up guest binders",
            14.00,
            6200,
            4400,
            "Evergreen (Spring-Summer peak)",
            {"demand": 8.5, "competition": 4.2, "price_margin": 8.6, "buyer_intent": 9.1, "seasonal_fit": 8.1},
            "Strong 0-review starter: clean editorial hospitality typography stands out against generic templates.",
            ["short term rental welcome guide canva", "vrbo guest binder minimalist", "vacation rental checkout checklist"],
        ),
        (
            "ADHD minimalist daily focus planner",
            "printable_planner",
            "Neurodivergent professionals & students seeking calm, low-friction daily structure",
            7.50,
            18400,
            14200,
            "Evergreen (Q1 + Back-to-School peaks)",
            {"demand": 8.9, "competition": 5.6, "price_margin": 6.8, "buyer_intent": 9.1, "seasonal_fit": 8.4},
            "Higher search volume but more crowded — narrow to a sub-audience (e.g., ADHD college student or work-from-home).",
            ["adhd daily planner printable", "minimalist time block sheet", "executive function checklist pdf"],
        ),
        (
            "mid-century bauhaus archival wall art set",
            "wall_art",
            "Design-conscious apartment renters and home office decorators",
            11.00,
            14600,
            16900,
            "Evergreen",
            {"demand": 8.1, "competition": 6.0, "price_margin": 7.8, "buyer_intent": 8.4, "seasonal_fit": 7.9},
            "Crowded broad category — pair with a specific room or theme (e.g., coffee bar, dental office, listening room).",
            ["bauhaus geometric print set", "neutral mid century poster pdf", "minimalist gallery wall download"],
        ),
    ]
    out = []
    for kw, ptype, aud, price, searches, comp, seas, brk, notes, rel in seeds:
        out.append(
            {
                "id": uuid.uuid4().hex[:8],
                "keyword": kw,
                "product_type": ptype,
                "target_audience": aud,
                "avg_price_usd": price,
                "monthly_searches_est": searches,
                "competing_listings_est": comp,
                "seasonality": seas,
                "source": "curated_baseline",
                "related_queries": rel,
                "breakdown": brk,
                "opportunity_score": compute_score(brk),
                "notes": notes,
                "discovered_at": now_iso(),
            }
        )
    return out


class Store:
    def __init__(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._db: dict[str, list[dict[str, Any]]] = {"niches": [], "runs": [], "stats": []}
        if DB_PATH.exists():
            try:
                loaded = json.loads(DB_PATH.read_text(encoding="utf-8"))
                self._db["niches"] = loaded.get("niches", [])
                self._db["runs"] = loaded.get("runs", [])
                self._db["stats"] = loaded.get("stats", [])
            except Exception:
                pass
        if not self._db.get("niches"):
            self._db["niches"] = curated_seed_niches()
            self._save()

    def _save(self) -> None:
        tmp = DB_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._db, indent=2), encoding="utf-8")
        tmp.replace(DB_PATH)

    def list_niches(self) -> list[dict[str, Any]]:
        with self._lock:
            return sorted(self._db["niches"], key=lambda n: n["opportunity_score"], reverse=True)

    def upsert_niches(self, incoming: list[dict[str, Any]]) -> list[dict[str, Any]]:
        with self._lock:
            for item in incoming:
                idx = next(
                    (i for i, n in enumerate(self._db["niches"]) if n["keyword"].lower() == item["keyword"].lower()),
                    None,
                )
                if idx is not None:
                    self._db["niches"][idx] = item
                else:
                    self._db["niches"].append(item)
            self._save()
            return self.list_niches()

    def get_niche(self, niche_id: str) -> dict[str, Any] | None:
        with self._lock:
            return next((n for n in self._db["niches"] if n["id"] == niche_id), None)

    def delete_niche(self, niche_id: str) -> tuple[bool, list[dict[str, Any]]]:
        with self._lock:
            before = len(self._db["niches"])
            self._db["niches"] = [n for n in self._db["niches"] if n["id"] != niche_id]
            removed = len(self._db["niches"]) < before
            if removed:
                self._save()
            return removed, self.list_niches()

    def clear_niches(self) -> list[dict[str, Any]]:
        with self._lock:
            self._db["niches"] = []
            self._save()
            return []

    def list_runs(self) -> list[dict[str, Any]]:
        with self._lock:
            return sorted(self._db["runs"], key=lambda r: r["created_at"], reverse=True)

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            return next((r for r in self._db["runs"] if r["run_id"] == run_id), None)

    def save_run(self, run: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            idx = next((i for i, r in enumerate(self._db["runs"]) if r["run_id"] == run["run_id"]), None)
            if idx is not None:
                self._db["runs"][idx] = run
            else:
                self._db["runs"].append(run)
            self._save()
            return run

    def delete_run(self, run_id: str) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
        with self._lock:
            target = next((r for r in self._db["runs"] if r["run_id"] == run_id), None)
            if not target:
                return None, self.list_runs()
            self._db["runs"] = [r for r in self._db["runs"] if r["run_id"] != run_id]
            self._save()
            return target, self.list_runs()

    def delete_run_asset(self, run_id: str, relative_path: str) -> dict[str, Any] | None:
        with self._lock:
            run = next((r for r in self._db["runs"] if r["run_id"] == run_id), None)
            if not run:
                return None
            before = len(run.get("assets", []))
            run["assets"] = [a for a in run.get("assets", []) if a.get("relative_path") != relative_path]
            if len(run["assets"]) < before:
                run["updated_at"] = now_iso()
                self._save()
            return run

    def list_stats(self) -> list[dict[str, Any]]:
        with self._lock:
            return sorted(self._db.get("stats", []), key=lambda s: (s.get("revenue_usd", 0), s.get("views", 0)), reverse=True)

    def upsert_stats(self, incoming: list[dict[str, Any]]) -> list[dict[str, Any]]:
        with self._lock:
            stats = self._db.setdefault("stats", [])
            for item in incoming:
                idx = next((i for i, s in enumerate(stats) if s["title"].lower() == item["title"].lower()), None)
                if idx is not None:
                    stats[idx] = item
                else:
                    stats.append(item)
            self._save()
            return self.list_stats()

    def delete_stat(self, stat_id: str) -> tuple[bool, list[dict[str, Any]]]:
        with self._lock:
            before = len(self._db.get("stats", []))
            self._db["stats"] = [s for s in self._db.get("stats", []) if s["id"] != stat_id]
            removed = len(self._db["stats"]) < before
            if removed:
                self._save()
            return removed, self.list_stats()

    def clear_stats(self) -> list[dict[str, Any]]:
        with self._lock:
            self._db["stats"] = []
            self._save()
            return []


def research_live_keyword(keyword: str, product_type_override: str | None) -> dict[str, Any]:
    cleaned = keyword.strip()
    ptype = product_type_override or infer_product_type(cleaned)
    related: list[str] = []
    source = "heuristic_offline"

    try:
        q = urllib.parse.quote(f"{cleaned} etsy")
        url = f"https://suggestqueries.google.com/complete/search?client=firefox&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "AtelierDesktop/0.2"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
            if isinstance(parsed, list) and len(parsed) > 1 and isinstance(parsed[1], list):
                related = [str(x).strip() for x in parsed[1][:6] if str(x).strip()]
                if related:
                    source = "live_suggest"
    except Exception:
        pass

    if not related:
        related = [f"{cleaned} printable pdf", f"{cleaned} minimalist", f"{cleaned} instant download"]

    words = cleaned.split()
    low = cleaned.lower()
    intent_terms = ("printable", "template", "spreadsheet", "planner", "tracker", "checklist", "wall art", "poster", "bundle", "canva", "pdf", "excel")
    intent_hits = sum(1 for t in intent_terms if t in low)

    demand = round(min(9.6, max(4.0, 6.4 + min(len(related), 6) * 0.42)), 1)
    competition = round(min(8.8, max(2.8, 8.2 - max(0, len(words) - 2) * 0.75)), 1)
    avg_price = {"spreadsheet": 14.90, "canva_template": 11.50, "wall_art": 9.50}.get(ptype, 7.00)
    price_margin = round(min(9.5, max(4.5, (avg_price / 18.0) * 10.0)), 1)
    buyer_intent = round(min(9.6, max(5.5, 6.6 + intent_hits * 0.85)), 1)
    seasonal_fit = 6.5 if ("christmas" in low or "halloween" in low) else 8.4

    brk = {
        "demand": demand,
        "competition": competition,
        "price_margin": price_margin,
        "buyer_intent": buyer_intent,
        "seasonal_fit": seasonal_fit,
    }
    return {
        "id": uuid.uuid4().hex[:8],
        "keyword": cleaned,
        "product_type": ptype,
        "target_audience": "Etsy buyers looking for clean, ready-to-use digital downloads",
        "avg_price_usd": avg_price,
        "monthly_searches_est": int(demand * 1850),
        "competing_listings_est": int(competition * 2600),
        "seasonality": "Evergreen",
        "source": source,
        "related_queries": related,
        "breakdown": brk,
        "opportunity_score": compute_score(brk),
        "notes": f"Long-tail specificity ({len(words)} words) with {intent_hits} buyer intent signals.",
        "discovered_at": now_iso(),
    }


def import_niche_csv(csv_text: str) -> list[dict[str, Any]]:
    reader = csv.reader(io.StringIO(csv_text.strip()))
    rows = list(reader)
    if len(rows) < 2:
        raise ValueError("CSV must include a header row and at least one niche row.")
    headers = [h.strip().lower() for h in rows[0]]

    def find_col(names: tuple[str, ...]) -> int | None:
        for i, h in enumerate(headers):
            if any(n in h for n in names):
                return i
        return None

    kw_col = find_col(("keyword", "niche", "query", "term")) or 0
    s_col = find_col(("search", "volume", "demand"))
    c_col = find_col(("comp", "listing", "results"))
    p_col = find_col(("price", "usd"))
    t_col = find_col(("type", "category", "format"))

    def num_int(row: list[str], idx: int | None, default: int) -> int:
        if idx is None or idx >= len(row):
            return default
        digits = "".join(ch for ch in row[idx] if ch.isdigit())
        return int(digits) if digits else default

    def num_float(row: list[str], idx: int | None, default: float) -> float:
        if idx is None or idx >= len(row):
            return default
        cleaned = "".join(ch for ch in row[idx] if ch.isdigit() or ch == ".")
        try:
            return float(cleaned)
        except ValueError:
            return default

    imported = []
    for row in rows[1:]:
        if kw_col >= len(row) or not row[kw_col].strip():
            continue
        kw = row[kw_col].strip()
        searches = num_int(row, s_col, 8500)
        comp = num_int(row, c_col, 11000)
        price = round(num_float(row, p_col, 9.0), 2)
        raw_t = row[t_col].strip() if (t_col is not None and t_col < len(row)) else ""
        ptype = infer_product_type(raw_t) if raw_t else infer_product_type(kw)

        brk = {
            "demand": round(min(9.8, max(3.0, math.log10(max(10, searches)) * 2.1)), 1),
            "competition": round(min(9.6, max(2.0, math.log10(max(10, comp)) * 1.9)), 1),
            "price_margin": round(min(9.6, max(3.5, (price / 18.0) * 10.0)), 1),
            "buyer_intent": 8.3,
            "seasonal_fit": 8.0,
        }
        imported.append(
            {
                "id": uuid.uuid4().hex[:8],
                "keyword": kw,
                "product_type": ptype,
                "target_audience": "Imported from CSV research export",
                "avg_price_usd": price,
                "monthly_searches_est": searches,
                "competing_listings_est": comp,
                "seasonality": "Imported",
                "source": "csv_import",
                "related_queries": [f"{kw} printable", f"{kw} download"],
                "breakdown": brk,
                "opportunity_score": compute_score(brk),
                "notes": f"Imported CSV metric: ~{searches:,} searches vs {comp:,} competing listings.",
                "discovered_at": now_iso(),
            }
        )
    if not imported:
        raise ValueError("No valid rows found in CSV.")
    return imported


# ---------- Pure-Vector PDF 1.4 Generator ----------
def hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    c = hex_color.lstrip("#")
    return (int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0)


def pdf_esc(text: str) -> str:
    rep = text.replace("—", "-").replace("–", "-").replace("×", "x").replace("•", "-").replace("·", "-")
    ascii_only = "".join(ch if 32 <= ord(ch) < 127 else " " for ch in rep)
    return ascii_only.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def assemble_pdf(streams: list[str], w: float, h: float) -> bytes:
    kids = " ".join(f"{7 + i * 2} 0 R" for i in range(len(streams)))
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [ {kids} ] /Count {len(streams)} >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>",
    ]
    for i, st in enumerate(streams):
        cid = 8 + i * 2
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w:.2f} {h:.2f}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> /Contents {cid} 0 R >>"
        )
        objects.append(f"<< /Length {len(st.encode('latin-1'))} >>\nstream\n{st}endstream")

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


def render_product_pdf(brief: dict[str, Any], size_name: str) -> bytes:
    dims = {"us_letter": (612.0, 792.0, "US LETTER 8.5 x 11 IN"), "a4": (595.28, 841.89, "ISO A4 210 x 297 MM"), "poster_2x3": (720.0, 1080.0, "RATIO 2:3 UP TO 24 x 36 IN")}
    w, h, size_label = dims[size_name]
    pal = PALETTES.get(brief["palette"], PALETTES["warm_linen"])
    pr, pg, pb = hex_to_rgb(pal["paper"])
    ir, ig, ib = hex_to_rgb(pal["ink"])
    mr, mg, mb = hex_to_rgb(pal["muted"])
    ar, ag, ab = hex_to_rgb(pal["accent"])
    rr, rg, rb = hex_to_rgb(pal["rule"])

    ptype = brief["product_type"]
    title = pdf_esc(brief["title_concept"])
    edition = pdf_esc(brief["edition_code"])

    if ptype == "wall_art":
        # Plate I + Plate II vector art PDF
        pad_x, pad_top, pad_bot = w * 0.13, h * 0.12, h * 0.18
        fw, fh = w - pad_x * 2, h - pad_top - pad_bot
        cx, cy, r = pad_x + fw * 0.64, pad_bot + fh * 0.62, fw * 0.24
        k = r * 0.55228475
        p1 = [
            f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 0 {w:.2f} {h:.2f} re f",
            f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.7 w {pad_x:.2f} {pad_bot:.2f} {fw:.2f} {fh:.2f} re S",
            f"{ir:.3f} {ig:.3f} {ib:.3f} rg {pad_x + fw*0.08:.2f} {pad_bot + fh*0.12:.2f} {fw*0.54:.2f} {fh*0.68:.2f} re f",
            f"{ar:.3f} {ag:.3f} {ab:.3f} rg {cx+r:.2f} {cy:.2f} m {cx+r:.2f} {cy+k:.2f} {cx+k:.2f} {cy+r:.2f} {cx:.2f} {cy+r:.2f} c "
            f"{cx-k:.2f} {cy+r:.2f} {cx-r:.2f} {cy+k:.2f} {cx-r:.2f} {cy:.2f} c "
            f"{cx-r:.2f} {cy-k:.2f} {cx-k:.2f} {cy-r:.2f} {cx:.2f} {cy-r:.2f} c "
            f"{cx+k:.2f} {cy-r:.2f} {cx+r:.2f} {cy-k:.2f} {cx+r:.2f} {cy:.2f} c f",
            f"{pr:.3f} {pg:.3f} {pb:.3f} rg {pad_x + fw*0.36:.2f} {pad_bot + fh*0.22:.2f} {fw*0.54:.2f} {fh*0.14:.2f} re f",
            f"BT /F3 15 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {pad_x:.2f} {pad_bot - 30:.2f} Td ({title}) Tj ET",
            f"BT /F4 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {pad_x:.2f} {pad_bot - 46:.2f} Td (PLATE I  /  ARCHIVAL VECTOR EDITION  /  {edition}) Tj ET",
        ]
        p2 = [
            f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 0 {w:.2f} {h:.2f} re f",
            f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.7 w {pad_x:.2f} {pad_bot:.2f} {fw:.2f} {fh:.2f} re S",
        ]
        for idx, frac in enumerate((0.74, 0.52, 0.64, 0.38)):
            bx = pad_x + fw * (0.12 + idx * 0.20)
            col = f"{ar:.3f} {ag:.3f} {ab:.3f}" if idx == 1 else f"{ir:.3f} {ig:.3f} {ib:.3f}"
            p2.append(f"{col} rg {bx:.2f} {pad_bot + fh*0.12:.2f} {fw*0.14:.2f} {fh*frac:.2f} re f")
        p2.append(f"BT /F3 15 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {pad_x:.2f} {pad_bot - 30:.2f} Td ({title}) Tj ET")
        p2.append(f"BT /F4 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {pad_x:.2f} {pad_bot - 46:.2f} Td (PLATE II  /  COUNTER-BALANCE STUDY  /  {edition}) Tj ET")
        return assemble_pdf(["\n".join(p1) + "\n", "\n".join(p2) + "\n"], w, h)

    # Swiss-grid editorial planner / guide PDF
    m = 44.0
    cw = w - m * 2
    lw = cw * 0.48
    rx = m + lw + 22.0
    rw = cw - lw - 22.0
    top_y = h - 122.0
    lines = [
        f"{pr:.3f} {pg:.3f} {pb:.3f} rg 0 {h - 96:.2f} {w:.2f} 96 re f",
        f"BT /F2 8 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {h - 36:.2f} Td ({edition}   /   DAILY FOCUS SHEET) Tj ET",
        f"BT /F1 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {w - m - 148:.2f} {h - 36:.2f} Td (DATE: _______________________) Tj ET",
        f"BT /F3 22 Tf {ir:.3f} {ig:.3f} {ib:.3f} rg {m:.2f} {h - 68:.2f} Td ({title}) Tj ET",
        f"{ar:.3f} {ag:.3f} {ab:.3f} RG 1.1 w {m:.2f} {h - 96:.2f} m {w - m:.2f} {h - 96:.2f} l S",
        f"BT /F2 8.5 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {m:.2f} {top_y:.2f} Td (01  TIME BLOCKS) Tj ET",
    ]
    y = top_y - 22.0
    for hour in range(7, 21):
        lines.append(f"BT /F4 8 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} {y + 5:.2f} Td ({hour:02d}:00) Tj ET")
        lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.5 w {m + 34:.2f} {y:.2f} m {m + lw:.2f} {y:.2f} l S")
        y -= 28.0

    lines.append(f"BT /F2 8.5 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {rx:.2f} {top_y:.2f} Td (02  TOP THREE PRIORITIES) Tj ET")
    ry = top_y - 24.0
    for i in range(1, 4):
        lines.append(f"{ar:.3f} {ag:.3f} {ab:.3f} RG 0.8 w {rx:.2f} {ry + 2:.2f} 10 10 re S")
        lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w {rx + 18:.2f} {ry:.2f} m {rx + rw:.2f} {ry:.2f} l S")
        ry -= 32.0

    ry -= 14.0
    lines.append(f"BT /F2 8.5 Tf {ar:.3f} {ag:.3f} {ab:.3f} rg {rx:.2f} {ry:.2f} Td (03  TASK QUEUE) Tj ET")
    ry -= 22.0
    for _ in range(8):
        lines.append(f"{mr:.3f} {mg:.3f} {mb:.3f} RG 0.6 w {rx:.2f} {ry + 2:.2f} 8.5 8.5 re S")
        lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.45 w {rx + 15:.2f} {ry:.2f} m {rx + rw:.2f} {ry:.2f} l S")
        ry -= 24.0

    lines.append(f"{pr:.3f} {pg:.3f} {pb:.3f} rg {rx:.2f} 66.00 {rw:.2f} {max(90.0, ry - 76.0):.2f} re f")
    lines.append(f"{rr:.3f} {rg:.3f} {rb:.3f} RG 0.6 w {rx:.2f} 66.00 {rw:.2f} {max(90.0, ry - 76.0):.2f} re S")
    lines.append(f"BT /F4 7 Tf {mr:.3f} {mg:.3f} {mb:.3f} rg {m:.2f} 30 Td ({edition}   |   {size_label}   |   PAGE 01) Tj ET")
    return assemble_pdf(["\n".join(lines) + "\n"], w, h)


# ---------- Pure-Python .xlsx Workbook Generator ----------
def build_xlsx(brief: dict[str, Any]) -> bytes:
    def sc(ref: str, txt: str, st: int = 0) -> str:
        return f'<c r="{ref}" t="inlineStr" s="{st}"><is><t>{html_esc(txt)}</t></is></c>'

    def nc(ref: str, val: float, st: int = 3) -> str:
        return f'<c r="{ref}" s="{st}"><v>{val:.2f}</v></c>'

    def fc(ref: str, formula: str, st: int = 3) -> str:
        return f'<c r="{ref}" s="{st}"><f>{html_esc(formula)}</f></c>'

    sheet1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="1" width="32" customWidth="1"/><col min="2" max="2" width="20" customWidth="1"/>'
        '<col min="3" max="3" width="38" customWidth="1"/></cols><sheetData>'
        f'<row r="1">{sc("A1", brief["title_concept"] + " - Executive Dashboard", 1)}</row>'
        f'<row r="3">{sc("A3", "Metric", 2)}{sc("B3", "Amount (USD)", 2)}{sc("C3", "Notes", 2)}</row>'
        f'<row r="4">{sc("A4", "Total Revenue")}{fc("B4", "SUM(Transactions!D2:D200)")}{sc("C4", "Live sum from Transactions")}</row>'
        f'<row r="5">{sc("A5", "Total Operating Expenses")}{fc("B5", "SUM(Transactions!E2:E200)")}{sc("C5", "Live sum of expenses")}</row>'
        f'<row r="6">{sc("A6", "Net Operating Profit")}{fc("B6", "B4-B5")}{sc("C6", "Revenue minus expenses")}</row>'
        f'<row r="7">{sc("A7", "Estimated Tax Reserve (25%)")}{fc("B7", "MAX(0,B6*0.25)")}{sc("C7", "Quarterly set-aside")}</row>'
        "</sheetData></worksheet>"
    )
    sample = [
        ("2026-01-04", "Etsy Digital Sales Payout", "Product Sales", 420.0, 0.0),
        ("2026-01-08", "Canva Pro Subscription", "Software", 0.0, 15.0),
        ("2026-01-19", "Digital Bundle Sales Payout", "Product Sales", 685.0, 0.0),
        ("2026-01-25", "Commercial Font License", "Design Assets", 0.0, 29.0),
    ]
    rows_xml = f'<row r="1">{sc("A1","Date",2)}{sc("B1","Description",2)}{sc("C1","Category",2)}{sc("D1","Income",2)}{sc("E1","Expense",2)}</row>'
    for idx, (dt, desc, cat, inc, exp) in enumerate(sample, start=2):
        rows_xml += f'<row r="{idx}">{sc(f"A{idx}",dt)}{sc(f"B{idx}",desc)}{sc(f"C{idx}",cat)}{nc(f"D{idx}",inc)}{nc(f"E{idx}",exp)}</row>'
    sheet2 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="1" width="14" customWidth="1"/><col min="2" max="2" width="32" customWidth="1"/>'
        '<col min="3" max="5" width="18" customWidth="1"/></cols>'
        f"<sheetData>{rows_xml}</sheetData></worksheet>"
    )
    sheet3 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
        f'<row r="1">{sc("A1", brief["title_concept"] + " - Setup Guide", 1)}</row>'
        f'<row r="3">{sc("A3", "1. Replace sample rows in Transactions tab with your own records.")}</row>'
        f'<row r="4">{sc("A4", "2. Dashboard formulas recalculate automatically.")}</row>'
        "</sheetData></worksheet>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Dashboard" sheetId="1" r:id="rId1"/><sheet name="Transactions" sheetId="2" r:id="rId2"/><sheet name="Setup_Guide" sheetId="3" r:id="rId3"/></sheets></workbook>')
        zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/><Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        zf.writestr("xl/styles.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="3"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="14"/><color rgb="FF1E1D1A"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts><fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF2F5D46"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFF6F2EA"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="0" fontId="2" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="44" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs></styleSheet>')
        zf.writestr("xl/worksheets/sheet1.xml", sheet1)
        zf.writestr("xl/worksheets/sheet2.xml", sheet2)
        zf.writestr("xl/worksheets/sheet3.xml", sheet3)
    return buf.getvalue()


# ---------- Studio SVG Mockups ----------
def render_mockups(brief: dict[str, Any], mockups_dir: Path, bundle_slug: str) -> list[dict[str, Any]]:
    pal = PALETTES.get(brief["palette"], PALETTES["warm_linen"])
    title = html_esc(brief["title_concept"])
    edition = html_esc(brief["edition_code"])
    ptype = brief["product_type"]

    if ptype == "wall_art":
        hero = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
<defs><filter id="sh" x="-15%" y="-15%" width="140%" height="140%"><feDropShadow dx="14" dy="26" stdDeviation="24" flood-color="#1E1914" flood-opacity="0.22"/></filter></defs>
<rect width="1600" height="1200" fill="#EFE8DC"/><rect x="0" y="995" width="1600" height="205" fill="#DDD3C2"/><line x1="0" y1="995" x2="1600" y2="995" stroke="#C5B9A5" stroke-width="2"/>
<g transform="translate(240,145)" filter="url(#sh)"><rect width="510" height="690" fill="#B99164"/><rect x="20" y="20" width="470" height="650" fill="#FAF7F2"/><rect x="64" y="64" width="382" height="530" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect x="96" y="138" width="188" height="332" fill="{pal['ink']}"/><circle cx="314" cy="240" r="88" fill="{pal['accent']}"/><rect x="196" y="382" width="214" height="62" fill="{pal['paper']}"/><text x="64" y="628" font-family="Georgia,serif" font-size="14" fill="{pal['ink']}">PLATE I — {edition}</text></g>
<g transform="translate(850,145)" filter="url(#sh)"><rect width="510" height="690" fill="#B99164"/><rect x="20" y="20" width="470" height="650" fill="#FAF7F2"/><rect x="64" y="64" width="382" height="530" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect x="108" y="156" width="52" height="350" fill="{pal['ink']}"/><rect x="184" y="246" width="52" height="260" fill="{pal['accent']}"/><rect x="260" y="196" width="52" height="310" fill="{pal['ink']}"/><rect x="336" y="316" width="52" height="190" fill="{pal['ink']}"/><text x="64" y="628" font-family="Georgia,serif" font-size="14" fill="{pal['ink']}">PLATE II — {edition}</text></g>
<text x="240" y="1068" font-family="Georgia,serif" font-size="34" fill="{pal['ink']}">{title}</text>
<text x="240" y="1114" font-family="Arial,sans-serif" font-size="17" letter-spacing="2" fill="{pal['muted']}">SET OF 2 ARCHIVAL VECTOR PRINTS · 2:3 / US LETTER / ISO A4 · INSTANT DOWNLOAD</text></svg>'''
    elif ptype == "spreadsheet":
        hero = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
<defs><filter id="sh" x="-10%" y="-10%" width="125%" height="130%"><feDropShadow dx="0" dy="24" stdDeviation="24" flood-color="#1A1917" flood-opacity="0.18"/></filter></defs>
<rect width="1600" height="1200" fill="#EAE5DC"/>
<text x="110" y="112" font-family="Arial,sans-serif" font-size="14" font-weight="700" letter-spacing="3" fill="{pal['accent']}">{edition} / EXCEL &amp; GOOGLE SHEETS WORKBOOK</text>
<text x="110" y="168" font-family="Georgia,serif" font-size="44" fill="{pal['ink']}">{title}</text>
<g transform="translate(110,224)" filter="url(#sh)"><rect width="1380" height="820" rx="18" fill="#1C1C1A"/><rect x="24" y="24" width="1332" height="752" rx="6" fill="#FFFFFF"/><rect x="24" y="24" width="1332" height="68" fill="{pal['paper']}"/><text x="58" y="66" font-family="Georgia,serif" font-size="22" fill="{pal['ink']}">Executive Financial Dashboard</text><text x="1120" y="64" font-family="monospace" font-size="14" fill="{pal['accent']}">LIVE FORMULAS · .XLSX</text>
<g transform="translate(58,128)"><rect width="290" height="122" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="22" y="34" font-family="Arial,sans-serif" font-size="12" fill="{pal['muted']}">TOTAL REVENUE</text><text x="22" y="88" font-family="monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$14,820.00</text>
<rect x="318" width="290" height="122" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="340" y="34" font-family="Arial,sans-serif" font-size="12" fill="{pal['muted']}">EXPENSES</text><text x="340" y="88" font-family="monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$3,190.50</text>
<rect x="636" width="290" height="122" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="658" y="34" font-family="Arial,sans-serif" font-size="12" fill="{pal['accent']}">NET PROFIT</text><text x="658" y="88" font-family="monospace" font-size="32" font-weight="700" fill="{pal['accent']}">$11,629.50</text>
<rect x="954" width="310" height="122" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="976" y="34" font-family="Arial,sans-serif" font-size="12" fill="{pal['muted']}">TAX RESERVE (25%)</text><text x="976" y="88" font-family="monospace" font-size="32" font-weight="700" fill="{pal['ink']}">$2,907.38</text></g>
<g transform="translate(58,296)"><rect width="1264" height="44" fill="{pal['accent']}"/><text x="20" y="27" font-family="Arial,sans-serif" font-size="13" font-weight="700" fill="#FFF">DATE            DESCRIPTION                                          CATEGORY              INCOME          EXPENSE</text>
<rect y="44" width="1264" height="56" fill="#FFF" stroke="{pal['rule']}"/><text x="20" y="78" font-family="monospace" font-size="15" fill="{pal['ink']}">2026-01-04      Etsy Digital Sales Payout                            Product Sales         $420.00         $0.00</text>
<rect y="100" width="1264" height="56" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="20" y="134" font-family="monospace" font-size="15" fill="{pal['ink']}">2026-01-19      Digital Bundle Sales Payout                          Product Sales         $685.00         $0.00</text></g></g></svg>'''
    else:
        hero = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
<defs><filter id="sh" x="-12%" y="-12%" width="130%" height="130%"><feDropShadow dx="0" dy="22" stdDeviation="24" flood-color="#1E1B16" flood-opacity="0.14"/></filter></defs>
<rect width="1600" height="1200" fill="#E6DFD2"/>
<g transform="translate(88,128)"><text y="0" font-family="Georgia,serif" font-size="18" letter-spacing="4" fill="{pal['accent']}">{edition} / INSTANT DOWNLOAD</text><line y1="24" x2="72" y2="24" stroke="{pal['accent']}" stroke-width="2"/><text y="96" font-family="Georgia,serif" font-size="50" fill="{pal['ink']}">Minimalist</text><text y="156" font-family="Georgia,serif" font-size="50" fill="{pal['ink']}">Print Edition</text><text y="218" font-family="Arial,sans-serif" font-size="22" fill="{pal['muted']}">{title}</text><rect y="520" width="240" height="46" rx="2" fill="{pal['ink']}"/><text x="120" y="549" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" letter-spacing="2" fill="#FFF">PRINT-READY VECTOR PDF</text></g>
<g transform="translate(910,175) rotate(5)" filter="url(#sh)"><rect width="520" height="690" fill="{pal['paper']}" stroke="{pal['rule']}"/><rect width="520" height="72" fill="#FFF"/><text x="34" y="44" font-family="Georgia,serif" font-size="22" fill="{pal['ink']}">Weekly Overview</text></g>
<g transform="translate(565,118)" filter="url(#sh)"><rect width="590" height="780" fill="#FFF"/><rect width="590" height="106" fill="{pal['paper']}"/><text x="42" y="40" font-family="Arial,sans-serif" font-size="10" font-weight="700" letter-spacing="2" fill="{pal['accent']}">{edition} / DAILY FOCUS SHEET</text><text x="42" y="76" font-family="Georgia,serif" font-size="25" fill="{pal['ink']}">{title}</text><line x1="42" y1="106" x2="548" y2="106" stroke="{pal['accent']}" stroke-width="1.5"/><rect x="268" y="-14" width="54" height="28" rx="3" fill="#B5925B"/><rect x="312" y="548" width="236" height="172" fill="{pal['paper']}" stroke="{pal['rule']}"/></g></svg>'''

    rows_svg = "".join(
        f'<g transform="translate(120,{360 + i*116})"><text font-family="monospace" font-size="18" fill="{pal["accent"]}">0{i+1}</text>'
        f'<text x="72" font-family="Georgia,serif" font-size="30" fill="{pal["ink"]}">{html_esc(d)}</text>'
        f'<line y1="36" x2="1360" y2="36" stroke="{pal["rule"]}" stroke-width="1.2"/></g>'
        for i, d in enumerate(brief["dimensions"])
    )
    formats = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/><rect x="56" y="56" width="1488" height="1088" fill="#FFF" stroke="{pal['rule']}" stroke-width="1.5"/>
<text x="120" y="156" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">SPECIFICATIONS &amp; INCLUDED FILES</text>
<text x="120" y="230" font-family="Georgia,serif" font-size="48" fill="{pal['ink']}">What's Inside Your Download</text>
<text x="120" y="278" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">{title}</text>{rows_svg}</svg>'''

    how = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
<rect width="1600" height="1200" fill="{pal['paper']}"/><rect x="56" y="56" width="1488" height="1088" fill="#FFF" stroke="{pal['rule']}" stroke-width="1.5"/>
<text x="120" y="156" font-family="Arial,sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{pal['accent']}">HOW IT WORKS / {edition}</text>
<text x="120" y="232" font-family="Georgia,serif" font-size="50" fill="{pal['ink']}">Three Simple Steps</text>
<g transform="translate(120,340)"><rect width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="40" y="76" font-family="Georgia,serif" font-size="54" fill="{pal['accent']}">01</text><text x="40" y="154" font-family="Georgia,serif" font-size="30" fill="{pal['ink']}">Purchase</text><text x="40" y="214" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">Complete checkout securely on Etsy.</text>
<rect x="470" width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="510" y="76" font-family="Georgia,serif" font-size="54" fill="{pal['accent']}">02</text><text x="510" y="154" font-family="Georgia,serif" font-size="30" fill="{pal['ink']}">Download</text><text x="510" y="214" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">Save your ZIP from Purchases &amp; Reviews.</text>
<rect x="940" width="420" height="500" fill="{pal['paper']}" stroke="{pal['rule']}"/><text x="980" y="76" font-family="Georgia,serif" font-size="54" fill="{pal['accent']}">03</text><text x="980" y="154" font-family="Georgia,serif" font-size="30" fill="{pal['ink']}">Print or Edit</text><text x="980" y="214" font-family="Arial,sans-serif" font-size="20" fill="{pal['muted']}">Print crisp vector sheets or open digitally.</text></g></svg>'''

    assets = []
    for fname, content in (
        (f"{brief['slug']}-01-hero-mockup.svg", hero),
        (f"{brief['slug']}-02-formats-guide.svg", formats),
        (f"{brief['slug']}-03-how-it-works.svg", how),
    ):
        p = mockups_dir / fname
        p.write_text(content, encoding="utf-8")
        assets.append(
            {
                "name": fname,
                "kind": "mockup",
                "mime_type": "image/svg+xml",
                "relative_path": f"{bundle_slug}/mockups/{fname}",
                "bytes": p.stat().st_size,
            }
        )
    return assets


def generate_run(store: Store, payload: dict[str, Any]) -> dict[str, Any]:
    niche = None
    if payload.get("niche_id"):
        niche = store.get_niche(payload["niche_id"])
    elif payload.get("keyword"):
        niche = research_live_keyword(payload["keyword"], payload.get("product_type"))
        store.upsert_niches([niche])
    else:
        niches = store.list_niches()
        niche = niches[0] if niches else None
    if not niche:
        raise ValueError("No niche selected.")

    niche = dict(niche)
    if payload.get("product_type"):
        niche["product_type"] = payload["product_type"]

    ptype = niche["product_type"]
    palette = payload.get("palette") or "warm_linen"
    title_concept = (payload.get("custom_title") or "").strip() or title_case(niche["keyword"])
    canva_template_url = str(payload.get("canva_template_url") or "").strip()
    use_ai_blueprint = bool(payload.get("use_ai_blueprint", True))

    slug = slugify(title_concept)
    edition_code = "AT-" + "".join(c for c in slug if c.isalnum())[:4].upper()

    # 1. Resolve niche-specific multi-page / 5-tab blueprint (via Claude 5.5 or tailored preset)
    blueprint, blueprint_source = product_engine.resolve_blueprint(
        niche, title_concept, ptype, use_ai=use_ai_blueprint
    )

    dims_map = {
        "printable_planner": [
            "4-Page Cohesive Bundle — US Letter (8.5 × 11 in) Vector PDF",
            "4-Page Cohesive Bundle — ISO A4 (210 × 297 mm) Vector PDF",
            "Print at Home or Use on iPad / GoodNotes",
        ],
        "wall_art": [
            "3-Plate Triptych — 2:3 Ratio (up to 24 × 36 in) Vector PDF",
            "3-Plate Triptych — 3:4 Ratio (up to 18 × 24 in) Vector PDF",
            "3-Plate Triptych — 4:5 Ratio (up to 16 × 20 in) Vector PDF",
            "3-Plate Triptych — ISO A4 Archival Print PDF",
        ],
        "spreadsheet": [
            "5-Tab Live-Formula Excel Workbook (.xlsx)",
            "Google Sheets Compatible (Dashboard, Monthly_PL, Transactions, Categories)",
            "Illustrated Quick-Start & Tax Category PDF Guide",
        ],
        "canva_template": [
            "Clickable Canva Access PDF (Edit Free in Canva)",
            "4-Page Print-Ready Proof Pack — US Letter & ISO A4 PDFs",
            "Typography & 300 DPI Local Print Shop Guide",
        ],
    }

    sections = [p.get("title", "Page") for p in blueprint.get("pages", [])] or [
        "Executive Dashboard (Live SUMIF)",
        "12-Month Profit & Loss (Live SUMIFS)",
        "Pre-Formatted Transactions Ledger",
        "Tailored Niche Tax Categories",
        "Quick-Start Setup Guide",
    ]
    brief = {
        "slug": slug,
        "title_concept": title_concept,
        "subtitle": blueprint.get("subtitle") or "Studio Press Edition",
        "product_type": ptype,
        "palette": palette,
        "target_audience": niche["target_audience"],
        "dimensions": dims_map.get(ptype, dims_map["printable_planner"]),
        "sections": sections,
        "suggested_price_usd": niche["avg_price_usd"],
        "edition_code": edition_code,
        "blueprint_source": blueprint_source,
        "canva_template_url": canva_template_url,
    }

    run_id = uuid.uuid4().hex[:10]
    bundle_slug = f"{slug}-{run_id[:6]}"
    bundle_dir = OUTPUT_DIR / bundle_slug
    files_dir = bundle_dir / "files"
    mockups_dir = bundle_dir / "mockups"
    files_dir.mkdir(parents=True, exist_ok=True)
    mockups_dir.mkdir(parents=True, exist_ok=True)

    assets: list[dict[str, Any]] = []

    # 2. Render niche-specific deliverables
    if ptype == "wall_art":
        for sz_key, suffix in (
            ("poster_2x3", "triptych-24x36-ratio-2x3.pdf"),
            ("poster_3x4", "triptych-18x24-ratio-3x4.pdf"),
            ("poster_4x5", "triptych-16x20-ratio-4x5.pdf"),
            ("a4", "triptych-iso-a4.pdf"),
        ):
            fname = f"{slug}-{suffix}"
            data = product_engine.render_blueprint_pdf(brief, blueprint, sz_key)
            (files_dir / fname).write_bytes(data)
            assets.append({"name": fname, "kind": "product_file", "mime_type": "application/pdf", "relative_path": f"{bundle_slug}/files/{fname}", "bytes": len(data)})
    elif ptype == "spreadsheet":
        xlsx_name = f"{slug}-5tab-workbook.xlsx"
        xlsx_data = product_engine.build_rich_xlsx(brief, blueprint)
        (files_dir / xlsx_name).write_bytes(xlsx_data)
        assets.append({"name": xlsx_name, "kind": "product_file", "mime_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "relative_path": f"{bundle_slug}/files/{xlsx_name}", "bytes": len(xlsx_data)})

        guide_name = f"{slug}-quickstart-guide.pdf"
        guide_data = product_engine.render_blueprint_pdf(brief, blueprint, "us_letter")
        (files_dir / guide_name).write_bytes(guide_data)
        assets.append({"name": guide_name, "kind": "product_file", "mime_type": "application/pdf", "relative_path": f"{bundle_slug}/files/{guide_name}", "bytes": len(guide_data)})
    else:
        for sz_key, suffix in (("us_letter", "4page-us-letter.pdf"), ("a4", "4page-iso-a4.pdf")):
            fname = f"{slug}-{suffix}"
            data = product_engine.render_blueprint_pdf(brief, blueprint, sz_key)
            (files_dir / fname).write_bytes(data)
            assets.append({"name": fname, "kind": "product_file", "mime_type": "application/pdf", "relative_path": f"{bundle_slug}/files/{fname}", "bytes": len(data)})

    # Clickable Canva Access PDF (for Canva templates OR whenever user provides a Canva link)
    if ptype == "canva_template" or canva_template_url:
        canva_pdf_name = f"ACCESS-{slug}-canva-template.pdf"
        canva_pdf_data = product_engine.render_canva_access_pdf(
            brief, canva_template_url or "https://www.canva.com/"
        )
        (files_dir / canva_pdf_name).write_bytes(canva_pdf_data)
        assets.append({"name": canva_pdf_name, "kind": "product_file", "mime_type": "application/pdf", "relative_path": f"{bundle_slug}/files/{canva_pdf_name}", "bytes": len(canva_pdf_data)})

    # 3. Render 5-Slide Etsy Listing Carousel (2400x1800 PNGs on Windows via headless Edge, SVG fallback)
    assets.extend(product_engine.render_etsy_carousel(brief, blueprint, mockups_dir, bundle_slug))

    # 4. Customer-Ready ZIP Archive
    zip_name = f"{slug}-customer-download.zip"
    zip_path = bundle_dir / zip_name
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(files_dir.iterdir()):
            if f.is_file():
                zf.write(f, f.name)
    assets.append({"name": zip_name, "kind": "bundle_zip", "mime_type": "application/zip", "relative_path": f"{bundle_slug}/{zip_name}", "bytes": zip_path.stat().st_size})

    # 5. Etsy SEO Draft + ready-to-paste copy text file inside bundle folder
    suffix_map = {
        "spreadsheet": "Excel & Google Sheets 5-Tab Workbook, 12-Month P&L, Instant Download",
        "wall_art": "Set of 3 Archival Vector Prints, 2:3 3:4 4:5 A4 PDF, Instant Download",
        "canva_template": "Editable Canva Template + 4-Page Print Bundle, Instant Download",
        "printable_planner": "4-Page Minimalist Printable PDF Bundle, US Letter & A4, Instant Download",
    }
    etsy_title = f"{title_concept}, {suffix_map.get(ptype, 'Printable PDF, Instant Download')}"[:140].rstrip(" ,|-")
    base_tags = ["digital download", "instant download", "minimalist design", ptype.replace("_", " "), "clean layout", "studio edition"]
    for w in title_concept.split():
        clean_w = "".join(ch for ch in w.lower() if ch.isalnum())
        if len(clean_w) >= 3:
            base_tags.extend([f"{clean_w} template", f"{clean_w} printable", clean_w])
    base_tags.extend(["us letter a4", "small business tool", "printable pdf", "excel template"])
    tags: list[str] = []
    for t in base_tags:
        t = t[:20].strip()
        if t and t not in tags:
            tags.append(t)
        if len(tags) == 13:
            break

    brand = product_engine.get_brand_kit()
    dims_bullets = "\n".join(f"  • {d}" for d in brief["dimensions"])
    sections_bullets = "\n".join(f"  • {s}" for s in sections)
    desc = (
        f"{title_concept} — {brief['subtitle']}\nEdition {edition_code} · By {brand['shop_name']} · Designed for {brief['target_audience']}\n\n"
        f"WHAT YOU RECEIVE\n{dims_bullets}\n\n"
        f"WHAT'S INSIDE THIS EDITION\n{sections_bullets}\n\n"
        "HOW INSTANT DOWNLOAD WORKS\n1. Complete checkout on Etsy.\n2. Download immediately under You -> Purchases & Reviews.\n"
        "3. Print at 100% scale or open directly in Excel / Google Sheets / Canva.\n\n"
        f"REPEAT-BUYER PERK\n  • Save 15% on your next download at {brand['shop_url']} with code {brand['shop_coupon']}.\n\n"
        "PRODUCTION NOTE\n  • Layout architecture assisted with studio tools and reviewed for print & formula accuracy."
    )

    copy_txt = f"TITLE:\n{etsy_title}\n\nPRICE:\n${brief['suggested_price_usd']:.2f}\n\n13 TAGS (paste into Etsy):\n{', '.join(tags)}\n\nDESCRIPTION:\n{desc}\n"
    (bundle_dir / "etsy-listing-copy.txt").write_text(copy_txt, encoding="utf-8")

    pin_copy = product_engine.build_pinterest_copy(brief, tags)
    pin_txt = (
        f"PIN TITLE (<=100 chars):\n{pin_copy['pin_title']}\n\n"
        f"SUGGESTED BOARD:\n{pin_copy['suggested_board']}\n\n"
        f"PIN DESCRIPTION:\n{pin_copy['pin_description']}\n"
    )
    (bundle_dir / "pinterest-pin-copy.txt").write_text(pin_txt, encoding="utf-8")

    run = {
        "run_id": run_id,
        "status": "pending_review",
        "niche": niche,
        "brief": brief,
        "assets": assets,
        "listing": {
            "title": etsy_title,
            "description": desc,
            "tags": tags,
            "price_usd": brief["suggested_price_usd"],
            "state": "draft",
            "include_ai_disclosure": True,
            "etsy_listing_id": None,
            "etsy_draft_url": None,
            "canva_design_id": None,
            "canva_edit_url": canva_template_url or None,
            "pinterest_title": pin_copy["pin_title"],
            "pinterest_description": pin_copy["pin_description"],
            "pinterest_board": pin_copy["suggested_board"],
        },
        "bundle_slug": bundle_slug,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    return store.save_run(run)


def safe_output_path(rel: str) -> Path:
    if ".." in rel:
        raise ValueError("Invalid path.")
    root = OUTPUT_DIR.resolve()
    target = (root / rel.lstrip("/\\")).resolve()
    if not str(target).startswith(str(root)):
        raise ValueError("Path escapes output directory.")
    if not target.exists():
        raise ValueError("Target not found.")
    return target


def os_open(target: Path) -> None:
    if sys.platform == "win32":
        os.startfile(str(target))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(target)])
    else:
        subprocess.Popen(["xdg-open", str(target)])


def save_env_updates(updates: dict[str, str]) -> None:
    env_file = ATELIER_DIR / ".env"
    existing: dict[str, str] = {}
    if env_file.exists():
        for raw in env_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            existing[k.strip()] = v.strip()

    for key, val in updates.items():
        if val is None:
            continue
        cleaned = str(val).strip()
        if cleaned:
            existing[key] = cleaned
            os.environ[key] = cleaned

    lines = [f"{k}={v}" for k, v in existing.items()]
    env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def clear_env_keys(keys: list[str]) -> None:
    env_file = ATELIER_DIR / ".env"
    for k in keys:
        os.environ.pop(k, None)
    if not env_file.exists():
        return
    kept = []
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            kept.append(raw)
            continue
        k = line.split("=", 1)[0].strip()
        if k not in keys:
            kept.append(raw)
    env_file.write_text("\n".join(kept).rstrip() + "\n", encoding="utf-8")


def compute_etsy_fees(price_usd: float) -> dict[str, float]:
    """Exact standard US Etsy digital listing fee math per sale:
    $0.20 auto-renew + 6.5% transaction + 3% + $0.25 payment processing."""
    price = max(0.20, round(float(price_usd), 2))
    tx_fee = round(price * 0.065, 2)
    pay_fee = round(price * 0.03 + 0.25, 2)
    renew_fee = 0.20
    total_fees = round(tx_fee + pay_fee + renew_fee, 2)
    net = round(max(0.0, price - total_fees), 2)
    return {
        "gross_price_usd": price,
        "etsy_fees_usd": total_fees,
        "net_per_sale_usd": net,
    }


def forecast_niche_sales(niche: dict[str, Any], new_shop_mode: bool = True) -> dict[str, Any]:
    price = float(niche.get("avg_price_usd", 9.0))
    fees = compute_etsy_fees(price)
    net_unit = fees["net_per_sale_usd"]

    raw: dict[str, Any]
    source: str
    if os.getenv("OPENROUTER_API_KEY", "").strip():
        raw, model = ai_router.forecast_sales_with_openrouter(niche, new_shop_mode=new_shop_mode)
        source = f"openrouter:{model}"
    else:
        # Conservative deterministic model when OpenRouter key isn't set yet
        searches = max(200, int(niche.get("monthly_searches_est", 3000)))
        comp = max(300, int(niche.get("competing_listings_est", 5000)))
        visibility = min(0.18, max(0.015, (1400.0 / comp) * (0.45 if new_shop_mode else 1.0)))
        est_clicks = searches * visibility * 0.08
        conv = 0.024 if price <= 12.0 else 0.019
        m3_mid = max(2, int(round(est_clicks * conv)))
        m1_mid = max(1, int(round(m3_mid * (0.32 if new_shop_mode else 0.65))))
        raw = {
            "month1_sales_min": max(0, m1_mid - 2),
            "month1_sales_max": max(2, m1_mid + 3),
            "month3_sales_min": max(2, int(m3_mid * 0.65)),
            "month3_sales_max": max(5, int(m3_mid * 1.45)),
            "conversion_rate_pct": round(conv * 100, 1),
            "days_to_first_sale": "7-21 days" if comp <= 5000 else "14-35 days",
            "confidence": "Medium" if comp <= 5000 else "Low",
            "launch_price_usd": round(price * 0.78, 2),
            "full_price_usd": round(price, 2),
            "summary": (
                f"With ~{searches:,} monthly searches against ~{comp:,} listings, a single well-SEO'd listing "
                f"in a {'0-review' if new_shop_mode else 'mature'} shop typically ramps steadily after its first 3-5 reviews."
            ),
            "key_risks": [
                "Search/listing metrics are estimates until validated with live Etsy or eRank/EverBee CSV data.",
                "Thumbnail click-through rate heavily impacts whether you land near the low or high end.",
            ],
            "action_tip": f"Launch with a 20-25% intro sale (~${round(price * 0.78, 2):.2f}) for the first 5 sales to collect reviews, then move to ${price:.2f}.",
        }
        source = "local_conservative_model"

    m1_min = max(0, int(raw.get("month1_sales_min", 1)))
    m1_max = max(m1_min, int(raw.get("month1_sales_max", m1_min + 3)))
    m3_min = max(m1_min, int(raw.get("month3_sales_min", m1_max)))
    m3_max = max(m3_min, int(raw.get("month3_sales_max", m3_min + 6)))

    return {
        "source": source,
        "new_shop_mode": new_shop_mode,
        "fees": fees,
        "month1_sales_min": m1_min,
        "month1_sales_max": m1_max,
        "month1_net_min_usd": round(m1_min * net_unit, 2),
        "month1_net_max_usd": round(m1_max * net_unit, 2),
        "month3_sales_min": m3_min,
        "month3_sales_max": m3_max,
        "month3_net_min_usd": round(m3_min * net_unit, 2),
        "month3_net_max_usd": round(m3_max * net_unit, 2),
        "conversion_rate_pct": round(float(raw.get("conversion_rate_pct", 2.2)), 1),
        "days_to_first_sale": str(raw.get("days_to_first_sale", "10-24 days")),
        "confidence": str(raw.get("confidence", "Medium")),
        "launch_price_usd": round(float(raw.get("launch_price_usd", price * 0.8)), 2),
        "full_price_usd": round(float(raw.get("full_price_usd", price)), 2),
        "summary": str(raw.get("summary", "")),
        "key_risks": [str(r) for r in raw.get("key_risks", [])[:3]],
        "action_tip": str(raw.get("action_tip", "")),
        "forecasted_at": now_iso(),
    }


def _post_multipart_file(
    url: str,
    headers: dict[str, str],
    field_name: str,
    file_path: Path,
    extra_fields: dict[str, str] | None = None,
    timeout: int = 40,
) -> dict[str, Any]:
    """Pure-stdlib multipart/form-data file uploader for Etsy Open API v3 images & digital files."""
    boundary = f"----AtelierBoundary{uuid.uuid4().hex}"
    body = bytearray()
    for k, v in (extra_fields or {}).items():
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8"))

    mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(
        f'Content-Disposition: form-data; name="{field_name}"; filename="{file_path.name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode("utf-8")
    )
    body.extend(file_path.read_bytes())
    body.extend(f"\r\n--{boundary}--\r\n".encode("utf-8"))

    req_headers = {**headers, "Content-Type": f"multipart/form-data; boundary={boundary}"}
    req = urllib.request.Request(url, data=bytes(body), method="POST", headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_stat_record(
    title: str, views: int, favorites: int, orders: int, revenue_usd: float, visits: int | None = None
) -> dict[str, Any]:
    views = max(0, int(views))
    visits = max(0, int(visits)) if visits is not None else views
    favorites = max(0, int(favorites))
    orders = max(0, int(orders))
    revenue_usd = round(max(0.0, float(revenue_usd)), 2)

    denom = max(1, visits)
    conv_pct = round((orders / denom) * 100.0, 2) if visits > 0 else 0.0
    fav_pct = round((favorites / denom) * 100.0, 2) if visits > 0 else 0.0
    net_usd = round(max(0.0, revenue_usd - (revenue_usd * 0.095 + orders * 0.45)), 2)

    if views < 40 and orders == 0:
        diag, diag_cls = "Indexing — Give 14 Days", "medium"
    elif orders >= 3 and conv_pct >= 2.0:
        diag, diag_cls = "Winner — Scale Similar", "strong"
    elif views >= 60 and orders == 0 and fav_pct < 2.0:
        diag, diag_cls = "Fix Thumbnail #1 / SEO", "crowded"
    elif views >= 40 and orders == 0:
        diag, diag_cls = "Fix Inside-Look / Price", "medium"
    else:
        diag, diag_cls = "Traction — Optimize Copy", "strong"

    return {
        "id": uuid.uuid4().hex[:8],
        "title": title.strip(),
        "views": views,
        "visits": visits,
        "favorites": favorites,
        "orders": orders,
        "revenue_usd": revenue_usd,
        "net_profit_usd": net_usd,
        "conversion_pct": conv_pct,
        "fav_rate_pct": fav_pct,
        "diagnosis": diag,
        "diagnosis_cls": diag_cls,
        "updated_at": now_iso(),
    }


def import_stats_csv(csv_text: str) -> list[dict[str, Any]]:
    reader = csv.reader(io.StringIO(csv_text.strip()))
    rows = list(reader)
    if len(rows) < 2:
        raise ValueError("Stats CSV needs a header row and at least one listing row.")
    headers = [h.strip().lower() for h in rows[0]]

    def find_col(names: tuple[str, ...]) -> int | None:
        for i, h in enumerate(headers):
            if any(n in h for n in names):
                return i
        return None

    t_col = find_col(("title", "listing", "name", "product")) or 0
    v_col = find_col(("view",))
    vis_col = find_col(("visit", "click"))
    f_col = find_col(("fav", "heart", "like"))
    o_col = find_col(("order", "sale", "sold"))
    r_col = find_col(("rev", "gross", "usd", "amount", "sales"))

    def parse_i(row: list[str], idx: int | None) -> int:
        if idx is None or idx >= len(row):
            return 0
        d = "".join(c for c in row[idx] if c.isdigit())
        return int(d) if d else 0

    def parse_f(row: list[str], idx: int | None) -> float:
        if idx is None or idx >= len(row):
            return 0.0
        d = "".join(c for c in row[idx] if c.isdigit() or c == ".")
        try:
            return float(d)
        except ValueError:
            return 0.0

    out = []
    for row in rows[1:]:
        if t_col >= len(row) or not row[t_col].strip():
            continue
        views = parse_i(row, v_col)
        visits = parse_i(row, vis_col) if vis_col is not None else views
        out.append(
            build_stat_record(
                title=row[t_col].strip(),
                views=views,
                visits=visits,
                favorites=parse_i(row, f_col),
                orders=parse_i(row, o_col),
                revenue_usd=parse_f(row, r_col),
            )
        )
    if not out:
        raise ValueError("No valid listing stat rows found in CSV.")
    return out


def brainstorm_niches(
    topic: str,
    product_type: str | None,
    count: int = 5,
    new_shop_mode: bool = True,
    shop_winners: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], str]:
    if os.getenv("OPENROUTER_API_KEY", "").strip():
        raw_items, used_model = ai_router.brainstorm_niches_with_openrouter(
            topic, product_type, count, new_shop_mode=new_shop_mode, shop_winners=shop_winners
        )
        ideas = []
        for item in raw_items:
            kw = str(item.get("keyword", "")).strip()
            if not kw:
                continue
            ptype = str(item.get("product_type") or product_type or infer_product_type(kw))
            if ptype not in ("printable_planner", "wall_art", "spreadsheet", "canva_template"):
                ptype = infer_product_type(kw)
            brk = {
                "demand": round(float(item.get("demand", 8.0)), 1),
                "competition": round(float(item.get("competition", 5.0)), 1),
                "price_margin": round(float(item.get("price_margin", 7.5)), 1),
                "buyer_intent": round(float(item.get("buyer_intent", 8.4)), 1),
                "seasonal_fit": round(float(item.get("seasonal_fit", 8.0)), 1),
            }
            ideas.append(
                {
                    "id": uuid.uuid4().hex[:8],
                    "keyword": kw,
                    "product_type": ptype,
                    "target_audience": str(item.get("target_audience", "Etsy digital buyers")),
                    "avg_price_usd": round(float(item.get("avg_price_usd", 9.0)), 2),
                    "monthly_searches_est": int(item.get("monthly_searches_est", 11500)),
                    "competing_listings_est": int(item.get("competing_listings_est", 8200)),
                    "seasonality": str(item.get("seasonality", "Evergreen")),
                    "source": f"openrouter:{used_model}",
                    "related_queries": [str(q) for q in item.get("related_queries", [])[:4]],
                    "breakdown": brk,
                    "opportunity_score": compute_score(brk),
                    "notes": str(item.get("notes", f"Generated via OpenRouter ({used_model}).")),
                    "discovered_at": now_iso(),
                }
            )
        if ideas:
            return ideas, used_model

    # Offline / no-key structured brainstorming fallback so UI always demonstrates the workflow
    base = topic.strip() or "small business"
    if new_shop_mode:
        templates = [
            (f"{base} client intake form printable", "printable_planner", 9.90, 7.6, 2.7),
            (f"{base} bookkeeping & tax spreadsheet", "spreadsheet", 16.50, 7.9, 2.5),
            (f"{base} onboarding welcome packet canva", "canva_template", 13.50, 7.7, 3.1),
            (f"{base} inventory & supplier tracker excel", "spreadsheet", 14.90, 7.4, 2.8),
            (f"{base} daily workflow checklist pdf", "printable_planner", 8.90, 7.5, 3.0),
        ]
    else:
        templates = [
            (f"{base} minimalist daily planner pdf", "printable_planner", 7.50, 8.6, 4.8),
            (f"{base} tracking & budget spreadsheet", "spreadsheet", 14.90, 8.4, 4.4),
            (f"{base} archival botanical wall art set", "wall_art", 10.50, 8.0, 5.5),
            (f"{base} editable canva template bundle", "canva_template", 12.00, 8.3, 5.8),
            (f"{base} weekly reset checklist printable", "printable_planner", 6.50, 7.9, 4.1),
        ]
    if product_type:
        templates = [
            (f"{base} micro-niche {i} {product_type.replace('_', ' ')}", product_type, 11.50, 7.8 - i * 0.15, 2.6 + i * 0.25)
            for i in range(1, count + 1)
        ]
    ideas = []
    for kw, ptype, price, dem, comp in templates[:count]:
        brk = {"demand": round(dem, 1), "competition": round(comp, 1), "price_margin": round((price / 18.0) * 10.0, 1), "buyer_intent": 9.0 if new_shop_mode else 8.5, "seasonal_fit": 8.2}
        ideas.append(
            {
                "id": uuid.uuid4().hex[:8],
                "keyword": kw,
                "product_type": ptype,
                "target_audience": f"Buyers searching for utility {base} templates",
                "avg_price_usd": price,
                "monthly_searches_est": int(dem * (420 if new_shop_mode else 1650)),
                "competing_listings_est": int(comp * (850 if new_shop_mode else 1950)),
                "seasonality": "Evergreen",
                "source": "local_brainstorm",
                "related_queries": [f"{kw} instant download", f"{base} printable bundle"],
                "breakdown": brk,
                "opportunity_score": compute_score(brk),
                "notes": "Add OPENROUTER_API_KEY in Models & API Keys to switch to live DeepSeek ideation.",
                "discovered_at": now_iso(),
            }
        )
    return ideas, "local_brainstorm"


def runtime_fingerprint() -> str:
    parts = []
    for p in (
        ATELIER_DIR / "desktop_runtime.py",
        ATELIER_DIR / "ai_router.py",
        ATELIER_DIR / "product_engine.py",
        ATELIER_DIR / ".env",
    ):
        parts.append(str(int(p.stat().st_mtime)) if p.exists() else "0")
    return "-".join(parts)


def make_handler(store: Store, shutdown_event: threading.Event, fingerprint: str) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            pass

        def _json(self, code: int, obj: Any) -> None:
            body = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b"{}"
            return json.loads(raw.decode("utf-8"))

        def _serve_file(self, path: Path, content_type: str | None = None) -> None:
            if not path.is_file():
                self.send_error(404)
                return
            data = path.read_bytes()
            ctype = content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            path = urllib.parse.urlparse(self.path).path
            if path == "/" or path == "/index.html":
                return self._serve_file(WEB_DIR / "index.html", "text/html; charset=utf-8")
            if path == "/styles.css":
                return self._serve_file(WEB_DIR / "styles.css", "text/css; charset=utf-8")
            if path == "/app.js":
                return self._serve_file(WEB_DIR / "app.js", "application/javascript; charset=utf-8")
            if path == "/icon.png":
                return self._serve_file(ATELIER_DIR / "assets" / "icon.png", "image/png")
            if path == "/favicon.ico":
                return self._serve_file(ATELIER_DIR / "assets" / "atelier.ico", "image/x-icon")
            if path.startswith("/files/"):
                try:
                    target = safe_output_path(urllib.parse.unquote(path[len("/files/"):]))
                    return self._serve_file(target)
                except ValueError:
                    return self.send_error(404)
            if path == "/api/health":
                runs = store.list_runs()
                etsy_ok = bool(os.getenv("ETSY_API_KEY") and os.getenv("ETSY_SHOP_ID") and os.getenv("ETSY_ACCESS_TOKEN"))
                canva_ok = bool(os.getenv("CANVA_ACCESS_TOKEN"))
                return self._json(200, {
                    "status": "ok",
                    "app": "Atelier — Etsy Digital Press",
                    "runtime_fingerprint": fingerprint,
                    "etsy_configured": etsy_ok,
                    "canva_configured": canva_ok,
                    "models": ai_router.get_model_config(),
                    "niche_count": len(store.list_niches()),
                    "run_count": len(runs),
                })
            if path == "/api/settings/models":
                return self._json(200, {
                    "models": ai_router.get_model_config(),
                    "etsy_configured": bool(os.getenv("ETSY_API_KEY") and os.getenv("ETSY_SHOP_ID") and os.getenv("ETSY_ACCESS_TOKEN")),
                    "canva_configured": bool(os.getenv("CANVA_ACCESS_TOKEN")),
                })
            if path == "/api/niches":
                return self._json(200, {"niches": store.list_niches()})
            if path == "/api/runs":
                return self._json(200, {"runs": store.list_runs()})
            if path == "/api/stats":
                return self._json(200, {"stats": store.list_stats()})
            if path == "/api/settings/brand":
                return self._json(200, {"brand": product_engine.get_brand_kit()})
            if path == "/api/etsy/auth-url":
                cid = os.getenv("ETSY_API_KEY") or "YOUR_ETSY_API_KEY"
                redir = urllib.parse.quote(os.getenv("ETSY_REDIRECT_URI", "http://127.0.0.1:3456/api/etsy/callback"))
                scope = urllib.parse.quote("listings_w listings_r shops_r")
                url = f"https://www.etsy.com/oauth/connect?response_type=code&client_id={cid}&redirect_uri={redir}&scope={scope}&state={uuid.uuid4().hex[:10]}&code_challenge=REPLACE_WITH_PKCE&code_challenge_method=S256"
                return self._json(200, {"authorize_url": url, "configured": bool(os.getenv("ETSY_ACCESS_TOKEN"))})
            self.send_error(404)

        def do_POST(self) -> None:
            path = urllib.parse.urlparse(self.path).path
            try:
                body = self._read_json()
                if path == "/api/niches/research":
                    kw = str(body.get("keyword", "")).strip()
                    if not kw:
                        return self._json(400, {"error": "Keyword cannot be empty."})
                    idea = research_live_keyword(kw, body.get("product_type"))
                    return self._json(200, {"idea": idea, "niches": store.upsert_niches([idea])})
                if path == "/api/niches/import-csv":
                    imported = import_niche_csv(str(body.get("csv_text", "")))
                    return self._json(200, {"imported_count": len(imported), "niches": store.upsert_niches(imported)})
                if path == "/api/niches/brainstorm":
                    topic = str(body.get("topic", "")).strip()
                    if not topic:
                        return self._json(400, {"error": "Enter a theme or niche topic to brainstorm."})
                    new_shop = bool(body.get("new_shop_mode", True))
                    winners = [s for s in store.list_stats() if s.get("orders", 0) > 0]
                    ideas, provider = brainstorm_niches(
                        topic, body.get("product_type"), int(body.get("count", 5)),
                        new_shop_mode=new_shop, shop_winners=winners or None
                    )
                    all_niches = store.upsert_niches(ideas)
                    return self._json(200, {"provider": provider, "generated_count": len(ideas), "niches": all_niches, "used_shop_feedback": bool(winners)})
                if path == "/api/settings/brand":
                    allowed_brand = {"SHOP_NAME", "SHOP_TAGLINE", "SHOP_URL", "SHOP_EMAIL", "SHOP_COUPON"}
                    updates = {k: str(v) for k, v in body.items() if k in allowed_brand and str(v).strip()}
                    save_env_updates(updates)
                    return self._json(200, {"saved": list(updates.keys()), "brand": product_engine.get_brand_kit()})
                if path == "/api/stats":
                    title = str(body.get("title", "")).strip()
                    if not title:
                        return self._json(400, {"error": "Listing title is required."})
                    rec = build_stat_record(
                        title=title,
                        views=int(body.get("views", 0)),
                        visits=int(body.get("visits", body.get("views", 0))),
                        favorites=int(body.get("favorites", 0)),
                        orders=int(body.get("orders", 0)),
                        revenue_usd=float(body.get("revenue_usd", 0.0)),
                    )
                    return self._json(200, {"record": rec, "stats": store.upsert_stats([rec])})
                if path == "/api/stats/import-csv":
                    imported = import_stats_csv(str(body.get("csv_text", "")))
                    return self._json(200, {"imported_count": len(imported), "stats": store.upsert_stats(imported)})
                m_fc = re.match(r"^/api/niches/([^/]+)/forecast$", path)
                if m_fc:
                    niche = store.get_niche(m_fc.group(1))
                    if not niche:
                        return self._json(404, {"error": "Niche not found."})
                    new_shop = bool(body.get("new_shop_mode", True))
                    forecast = forecast_niche_sales(niche, new_shop_mode=new_shop)
                    niche = dict(niche)
                    niche["sales_forecast"] = forecast
                    all_niches = store.upsert_niches([niche])
                    return self._json(200, {"forecast": forecast, "niche": niche, "niches": all_niches})
                if path == "/api/desktop/open-etsy-search":
                    kw = str(body.get("keyword", "")).strip()
                    if not kw:
                        return self._json(400, {"error": "Missing keyword."})
                    etsy_url = "https://www.etsy.com/search?q=" + urllib.parse.quote_plus(kw) + "&explicit=1&is_digital=true"
                    if sys.platform == "win32":
                        os.startfile(etsy_url)  # type: ignore[attr-defined]
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", etsy_url])
                    else:
                        subprocess.Popen(["xdg-open", etsy_url])
                    return self._json(200, {"opened": etsy_url})
                if path == "/api/settings/models":
                    allowed = {
                        "OPENROUTER_API_KEY",
                        "OPENROUTER_NICHE_MODEL",
                        "OPENROUTER_COPY_MODEL",
                        "OPENROUTER_IMAGE_MODEL",
                        "ETSY_API_KEY", "ETSY_SHOP_ID", "ETSY_ACCESS_TOKEN",
                        "CANVA_ACCESS_TOKEN",
                    }
                    updates = {k: str(v) for k, v in body.items() if k in allowed and str(v).strip()}
                    save_env_updates(updates)
                    return self._json(200, {"saved": list(updates.keys()), "models": ai_router.get_model_config()})
                if path == "/api/desktop/quit":
                    self._json(200, {"status": "shutting_down"})
                    threading.Timer(0.25, shutdown_event.set).start()
                    return
                if path == "/api/runs/generate":
                    return self._json(200, generate_run(store, body))
                if path in ("/api/desktop/open-folder", "/api/desktop/open-file"):
                    target = safe_output_path(str(body.get("relative_path", "")))
                    os_open(target)
                    return self._json(200, {"opened": str(target)})
                m = re.match(r"^/api/runs/([^/]+)/(status|push-etsy|create-canva|rewrite-copy|generate-artwork)$", path)
                if m:
                    run_id, action = m.group(1), m.group(2)
                    run = store.get_run(run_id)
                    if not run:
                        return self._json(404, {"error": f"Run not found: {run_id}"})
                    if action == "rewrite-copy":
                        if not os.getenv("OPENROUTER_API_KEY", "").strip():
                            return self._json(400, {"error": "Add your OPENROUTER_API_KEY in Models & API Keys first."})
                        used = []
                        claude_res, copy_model = ai_router.rewrite_listing_with_openrouter(run["brief"], run["niche"])
                        if claude_res.get("title"):
                            run["listing"]["title"] = str(claude_res["title"]).strip()[:140]
                        if claude_res.get("description"):
                            run["listing"]["description"] = str(claude_res["description"]).strip()
                        if claude_res.get("suggested_price_usd"):
                            run["listing"]["price_usd"] = round(float(claude_res["suggested_price_usd"]), 2)
                        used.append(copy_model)

                        ds_res, seo_model = ai_router.extract_seo_tags_with_openrouter(run["brief"])
                        tags = [str(t).strip().lower()[:20] for t in ds_res.get("tags", []) if str(t).strip()]
                        if tags:
                            run["listing"]["tags"] = list(dict.fromkeys(tags))[:13]
                        used.append(seo_model)

                        run["updated_at"] = now_iso()
                        store.save_run(run)
                        return self._json(200, {"models_used": used, "run": run})
                    if action == "generate-artwork":
                        mode = str(body.get("mode", "mockup"))
                        slug = run["brief"]["slug"]
                        fname = f"{slug}-ai-{mode}-{uuid.uuid4().hex[:4]}.png"
                        out_path = OUTPUT_DIR / run["bundle_slug"] / "mockups" / fname
                        out_path.parent.mkdir(parents=True, exist_ok=True)
                        meta = ai_router.generate_visual_asset_with_openrouter(run["brief"], mode, out_path)
                        asset = {
                            "name": fname,
                            "kind": "mockup",
                            "mime_type": "image/png",
                            "relative_path": f"{run['bundle_slug']}/mockups/{fname}",
                            "bytes": out_path.stat().st_size,
                        }
                        run["assets"].insert(0, asset)
                        run["updated_at"] = now_iso()
                        store.save_run(run)
                        return self._json(200, {"meta": meta, "asset": asset, "run": run})
                    if action == "status":
                        run["status"] = body["status"]
                        run["updated_at"] = now_iso()
                        return self._json(200, store.save_run(run))
                    if action == "push-etsy":
                        dry = bool(body.get("dry_run", True))
                        api_key, shop_id, token = os.getenv("ETSY_API_KEY", ""), os.getenv("ETSY_SHOP_ID", ""), os.getenv("ETSY_ACCESS_TOKEN", "")
                        payload = {
                            "quantity": 999,
                            "title": run["listing"]["title"],
                            "description": run["listing"]["description"],
                            "price": run["listing"]["price_usd"],
                            "who_made": "i_did",
                            "when_made": "2020_2026",
                            "taxonomy_id": 2078,
                            "type": "download",
                            "tags": run["listing"]["tags"],
                            "state": "draft",
                        }
                        # Collect Etsy-compatible listing photos (.png/.jpg, excluding vertical Pinterest pin) + customer ZIP
                        photo_assets = [
                            a for a in run.get("assets", [])
                            if a.get("kind") == "mockup"
                            and a.get("name", "").lower().endswith((".png", ".jpg", ".jpeg"))
                            and "pinterest" not in a.get("name", "").lower()
                        ][:10]
                        zip_assets = [a for a in run.get("assets", []) if a.get("kind") == "bundle_zip"][:1]

                        base_shop = f"https://openapi.etsy.com/v3/application/shops/{shop_id or '<ETSY_SHOP_ID>'}"
                        endpoint = f"{base_shop}/listings"
                        if dry or not (api_key and shop_id and token):
                            return self._json(200, {
                                "outcome": {
                                    "mode": "dry_run",
                                    "endpoint": endpoint,
                                    "message": f"Validated 3-step Etsy draft push (listing + {len(photo_assets)} PNG photos + {len(zip_assets)} digital ZIP).",
                                    "payload": payload,
                                    "queued_images": [a["name"] for a in photo_assets],
                                    "queued_digital_files": [a["name"] for a in zip_assets],
                                },
                                "run": run,
                            })

                        auth_headers = {"x-api-key": api_key, "Authorization": f"Bearer {token}"}
                        req = urllib.request.Request(
                            endpoint,
                            data=json.dumps(payload).encode("utf-8"),
                            method="POST",
                            headers={"Content-Type": "application/json", **auth_headers},
                        )
                        with urllib.request.urlopen(req, timeout=20) as resp:
                            res = json.loads(resp.read().decode("utf-8"))
                        lid = str(res.get("listing_id", ""))

                        uploaded_images = []
                        for rank, pa in enumerate(photo_assets, start=1):
                            fpath = safe_output_path(pa["relative_path"])
                            _post_multipart_file(
                                f"{base_shop}/listings/{lid}/images",
                                auth_headers,
                                field_name="image",
                                file_path=fpath,
                                extra_fields={"rank": str(rank)},
                            )
                            uploaded_images.append(pa["name"])

                        uploaded_files = []
                        for za in zip_assets:
                            zpath = safe_output_path(za["relative_path"])
                            _post_multipart_file(
                                f"{base_shop}/listings/{lid}/files",
                                auth_headers,
                                field_name="file",
                                file_path=zpath,
                                extra_fields={"name": za["name"], "rank": "1"},
                            )
                            uploaded_files.append(za["name"])

                        run["listing"]["etsy_listing_id"] = lid
                        run["listing"]["etsy_draft_url"] = f"https://www.etsy.com/your/shops/me/tools/listings/{lid}"
                        run["status"] = "draft_pushed"
                        store.save_run(run)
                        return self._json(200, {
                            "outcome": {
                                "mode": "live",
                                "listing_id": lid,
                                "draft_url": run["listing"]["etsy_draft_url"],
                                "uploaded_images": uploaded_images,
                                "uploaded_files": uploaded_files,
                                "message": f"Draft #{lid} created with {len(uploaded_images)} photos & {len(uploaded_files)} ZIP file attached!",
                            },
                            "run": run,
                        })
                    if action == "create-canva":
                        token = os.getenv("CANVA_ACCESS_TOKEN", "")
                        payload = {"design_type": {"type": "custom", "width": 2550, "height": 3300}, "title": f"{run['brief']['title_concept']} ({run['brief']['edition_code']})"}
                        if not token:
                            return self._json(200, {"outcome": {"mode": "dry_run", "message": "CANVA_ACCESS_TOKEN not set — previewing Canva Connect API v1 payload.", "payload": payload}, "run": run})
                        req = urllib.request.Request("https://api.canva.com/rest/v1/designs", data=json.dumps(payload).encode("utf-8"), method="POST", headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
                        with urllib.request.urlopen(req, timeout=20) as resp:
                            res = json.loads(resp.read().decode("utf-8"))
                        return self._json(200, {"outcome": {"mode": "live", "design_id": res.get("design", {}).get("id"), "edit_url": res.get("design", {}).get("urls", {}).get("edit_url"), "message": "Created Canva design.", "payload": payload}, "run": run})
                self.send_error(404)
            except Exception as exc:
                self._json(400, {"error": str(exc)})

        def do_DELETE(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path == "/api/niches":
                remaining = store.clear_niches()
                return self._json(200, {"cleared": True, "niches": remaining})
            if path == "/api/stats":
                remaining = store.clear_stats()
                return self._json(200, {"cleared": True, "stats": remaining})
            if path == "/api/settings/models":
                clear_env_keys(["OPENROUTER_API_KEY"])
                return self._json(200, {"cleared": True, "models": ai_router.get_model_config()})
            m_st = re.match(r"^/api/stats/([^/]+)$", path)
            if m_st:
                removed, remaining = store.delete_stat(m_st.group(1))
                if not removed:
                    return self._json(404, {"error": "Stat record not found."})
                return self._json(200, {"deleted": m_st.group(1), "stats": remaining})
            m = re.match(r"^/api/niches/([^/]+)$", path)
            if m:
                removed, remaining = store.delete_niche(m.group(1))
                if not removed:
                    return self._json(404, {"error": "Niche idea not found."})
                return self._json(200, {"deleted": m.group(1), "niches": remaining})
            m = re.match(r"^/api/runs/([^/]+)$", path)
            if m:
                removed_run, remaining = store.delete_run(m.group(1))
                if not removed_run:
                    return self._json(404, {"error": "Edition not found."})
                bundle_slug = removed_run.get("bundle_slug", "")
                if bundle_slug:
                    try:
                        bundle_dir = safe_output_path(bundle_slug)
                        if bundle_dir.is_dir():
                            shutil.rmtree(bundle_dir, ignore_errors=True)
                    except ValueError:
                        pass
                return self._json(200, {"deleted": m.group(1), "runs": remaining})
            m = re.match(r"^/api/runs/([^/]+)/assets$", path)
            if m:
                qs = urllib.parse.parse_qs(parsed.query)
                rel = (qs.get("path") or [""])[0]
                if not rel:
                    return self._json(400, {"error": "Missing asset path."})
                updated = store.delete_run_asset(m.group(1), rel)
                if not updated:
                    return self._json(404, {"error": "Edition not found."})
                try:
                    target = safe_output_path(rel)
                    if target.is_file():
                        target.unlink(missing_ok=True)
                except ValueError:
                    pass
                return self._json(200, {"deleted_asset": rel, "run": updated})
            return self.send_error(404)

        def do_PUT(self) -> None:
            path = urllib.parse.urlparse(self.path).path
            m = re.match(r"^/api/runs/([^/]+)/listing$", path)
            if not m:
                return self.send_error(404)
            run = store.get_run(m.group(1))
            if not run:
                return self._json(404, {"error": "Run not found."})
            body = self._read_json()
            run["listing"]["title"] = str(body.get("title", "")).strip()[:140]
            run["listing"]["description"] = str(body.get("description", ""))
            run["listing"]["tags"] = [str(t).strip().lower()[:20] for t in body.get("tags", []) if str(t).strip()][:13]
            run["listing"]["price_usd"] = round(max(0.20, float(body.get("price_usd", 7.0))), 2)
            run["listing"]["include_ai_disclosure"] = bool(body.get("include_ai_disclosure", True))
            run["updated_at"] = now_iso()
            self._json(200, store.save_run(run))

    return Handler


def find_edge_or_chrome() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def fetch_health(port: int) -> dict[str, Any] | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=0.6) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:
        pass
    return None


def is_server_alive(port: int) -> bool:
    return fetch_health(port) is not None


def request_server_quit(port: int) -> None:
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/desktop/quit",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=1.0).read()
    except Exception:
        pass


def launch_desktop_window(url: str) -> None:
    browser = find_edge_or_chrome()
    if browser:
        profile_dir = DATA_DIR / "desktop_profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        subprocess.Popen(
            [
                browser,
                f"--app={url}",
                "--new-window",
                "--window-size=1380,880",
                f"--user-data-dir={profile_dir}",
                "--no-first-run",
                "--no-default-browser-check",
            ]
        )
    else:
        import webbrowser
        webbrowser.open(url)


def main() -> None:
    load_dotenv()
    port = int(os.getenv("ATELIER_PORT", "3456"))
    url = f"http://127.0.0.1:{port}/"
    current_fp = runtime_fingerprint()

    # Single-instance check with automatic stale-server upgrade:
    # If an older Atelier instance is running on port 3456, gracefully stop it and start the updated one.
    existing = fetch_health(port)
    if existing is not None:
        if existing.get("runtime_fingerprint") == current_fp:
            if "--headless" not in sys.argv:
                launch_desktop_window(url)
            return
        request_server_quit(port)
        for _ in range(30):
            if not is_server_alive(port):
                break
            time.sleep(0.1)

    store = Store()
    shutdown_event = threading.Event()

    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(store, shutdown_event, current_fp))
    except OSError:
        # Fallback to any free port if 3456 is occupied by another app
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(store, shutdown_event, current_fp))
        port = server.server_address[1]
        url = f"http://127.0.0.1:{port}/"

    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    # Wait until the HTTP server is confirmed ready before opening the desktop window
    for _ in range(30):
        if is_server_alive(port):
            break
        time.sleep(0.05)

    if "--headless" in sys.argv:
        print(f"Atelier running at {url}")
    else:
        launch_desktop_window(url)

    # Stay alive until user clicks "Quit Atelier" or Ctrl+C (Edge launcher shim may exit early)
    try:
        while not shutdown_event.is_set():
            shutdown_event.wait(timeout=1.0)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
