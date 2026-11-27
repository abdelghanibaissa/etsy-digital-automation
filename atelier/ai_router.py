"""Unified OpenRouter AI router for Atelier (100% Python stdlib, zero pip installs).

Routes all three specialized tasks through a single `OPENROUTER_API_KEY`:
- Niche Discovery, Scoring & Bulk 13-Tag SEO:  deepseek/deepseek-chat
- Product Positioning & Human-Sounding Copy:   anthropic/claude-sonnet-5.5
- Wall Art Illustrations & Styled Room Mockups: google/gemini-2.5-flash-image-preview
  (or any OpenRouter image-generation model via `modalities: ["image", "text"]`)
"""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

DEFAULT_MODELS = {
    "niche_model": "deepseek/deepseek-chat",
    "copy_model": "anthropic/claude-sonnet-5.5",
    "image_model": "google/gemini-2.5-flash-image-preview",
}


def get_model_config() -> dict[str, Any]:
    configured = bool(os.getenv("OPENROUTER_API_KEY", "").strip())
    return {
        "provider": "openrouter",
        "openrouter_configured": configured,
        "niche_model": os.getenv("OPENROUTER_NICHE_MODEL", DEFAULT_MODELS["niche_model"]),
        "copy_model": os.getenv("OPENROUTER_COPY_MODEL", DEFAULT_MODELS["copy_model"]),
        "image_model": os.getenv("OPENROUTER_IMAGE_MODEL", DEFAULT_MODELS["image_model"]),
    }


def _openrouter_headers() -> dict[str, str]:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not configured. Click 'Models & API Keys' in the left rail to add your OpenRouter key."
        )
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "HTTP-Referer": "http://127.0.0.1:3456",
        "X-Title": "Atelier - Etsy Digital Press",
    }


def _post_openrouter(payload: dict[str, Any], timeout: int = 60) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        OPENROUTER_URL,
        data=data,
        method="POST",
        headers=_openrouter_headers(),
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"OpenRouter HTTP {exc.code}: {detail}") from exc


def _extract_json_block(text: str) -> Any:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _chat_json(model: str, system_prompt: str, user_prompt: str, temperature: float = 0.4) -> Any:
    res = _post_openrouter(
        {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        },
        timeout=50,
    )
    content = res["choices"][0]["message"]["content"]
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    return _extract_json_block(str(content))


# ---------- 1. DeepSeek via OpenRouter: Niche Ideation, Scoring & Bulk SEO Tags ----------
def brainstorm_niches_with_openrouter(
    topic: str,
    product_type: str | None = None,
    count: int = 5,
    new_shop_mode: bool = True,
    shop_winners: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], str]:
    model = os.getenv("OPENROUTER_NICHE_MODEL", DEFAULT_MODELS["niche_model"])
    format_hint = (
        f"Focus on product_type='{product_type}'."
        if product_type
        else "Mix across printable_planner, spreadsheet, canva_template, and wall_art (prioritizing utility templates)."
    )
    winners_hint = ""
    if shop_winners:
        lines = [
            f"  - '{w['title']}' ({w['orders']} orders, {w['views']} views, ${w['revenue_usd']:.2f} rev, {w['conversion_pct']}% conv)"
            for w in shop_winners[:4]
        ]
        winners_hint = (
            "\nREAL SHOP PERFORMANCE FEEDBACK (prioritize adjacent sub-niches & formats similar to what actually converts in this shop):\n"
            + "\n".join(lines)
            + "\n"
        )
    new_shop_rules = (
        "\nCRITICAL NEW-SHOP (0-REVIEW) CONSTRAINTS:\n"
        "- The seller has 0 products and 0 reviews and CANNOT beat 10,000-review mega-shops.\n"
        "- STRICTLY REJECT broad saturated keywords (e.g., 'daily planner', 'budget spreadsheet', 'botanical wall art', 'wedding sign').\n"
        "- Target hyper-specific profession, hobby, or life-event micro-niches (4-6 words) with < 4,500 competing Etsy listings.\n"
        "- Prefer problem-solving utility templates (client intake forms, niche bookkeeping spreadsheets, clinical/trade trackers, host welcome books, niche checklists) priced $8.50-$22.00 where buyers care about utility over review count.\n"
        "- Keep competing_listings_est realistic and under 5000 for viable micro-niches.\n"
        if new_shop_mode
        else ""
    )
    system_prompt = (
        "You are an Etsy digital product market analyst. Return STRICT JSON only with top-level key `niches` "
        "(an array of objects). Avoid saturated generic phrases; propose specific, underserved, "
        "high-buyer-intent sub-niches with realistic Etsy metrics." + new_shop_rules + winners_hint
    )
    user_prompt = (
        f"Generate {count} profitable Etsy digital product niche ideas around theme: '{topic}'. {format_hint}\n"
        "For each item return JSON keys:\n"
        "- keyword (string, 4-6 words, real Etsy buyer search query)\n"
        "- product_type (one of: printable_planner, wall_art, spreadsheet, canva_template)\n"
        "- target_audience (string)\n"
        "- avg_price_usd (number between 8.50 and 24.00 if utility/spreadsheet, or 6.50-14.00 for printables)\n"
        "- monthly_searches_est (integer)\n"
        "- competing_listings_est (integer)\n"
        "- seasonality (string)\n"
        "- demand (0-10 float), competition (0-10 float, higher=more crowded), price_margin (0-10), buyer_intent (0-10), seasonal_fit (0-10)\n"
        "- related_queries (array of 3 long-tail strings)\n"
        "- notes (1 concise sentence explaining why a 0-review shop can win this micro-niche)"
    )
    parsed = _chat_json(model, system_prompt, user_prompt, temperature=0.45)
    niches = parsed.get("niches", []) if isinstance(parsed, dict) else []
    return niches, model


def forecast_sales_with_openrouter(
    niche: dict[str, Any],
    new_shop_mode: bool = True,
) -> tuple[dict[str, Any], str]:
    """Uses DeepSeek via OpenRouter to estimate realistic Month-1 and Month-3 unit sales
    for an Etsy digital product listing (explicitly calibrated for 0-review shops)."""
    model = os.getenv("OPENROUTER_NICHE_MODEL", DEFAULT_MODELS["niche_model"])
    shop_context = (
        "BRAND-NEW Etsy shop with 0 products and 0 reviews (slow initial indexing, lower trust until first 3-5 reviews)."
        if new_shop_mode
        else "Established Etsy shop with existing reviews and search history."
    )
    system_prompt = (
        "You are a conservative, data-driven Etsy digital product financial analyst. "
        "NEVER inflate or hype sales numbers. Give realistic, grounded unit-sales forecasts "
        "for a single listing based on search volume, competing listings, price point, and shop stage. "
        "Return STRICT JSON only."
    )
    user_prompt = (
        f"Forecast realistic unit sales for this single Etsy digital listing:\n"
        f"- Keyword: {niche.get('keyword')}\n"
        f"- Format: {niche.get('product_type')}\n"
        f"- Price: ${float(niche.get('avg_price_usd', 9.0)):.2f}\n"
        f"- Est. Monthly Searches: {niche.get('monthly_searches_est')}\n"
        f"- Est. Competing Listings: {niche.get('competing_listings_est')}\n"
        f"- Seasonality: {niche.get('seasonality')}\n"
        f"- Shop Stage: {shop_context}\n\n"
        "Return STRICT JSON with exact keys:\n"
        "- month1_sales_min (integer >= 0)\n"
        "- month1_sales_max (integer >= month1_sales_min)\n"
        "- month3_sales_min (integer >= month1_sales_min)\n"
        "- month3_sales_max (integer >= month3_sales_min)\n"
        "- conversion_rate_pct (number between 0.8 and 5.5)\n"
        "- days_to_first_sale (string, e.g. '7-21 days')\n"
        "- confidence (one of: 'High', 'Medium', 'Low')\n"
        "- launch_price_usd (number — recommended intro promo price for first 5 reviews)\n"
        "- full_price_usd (number — steady-state price after 5+ reviews)\n"
        "- summary (1-2 grounded sentences explaining the demand/competition math)\n"
        "- key_risks (array of 2 concise risks to watch)\n"
        "- action_tip (1 concrete launch action to hit the upper range faster)"
    )
    return _chat_json(model, system_prompt, user_prompt, temperature=0.3), model


def extract_seo_tags_with_openrouter(brief: dict[str, Any]) -> tuple[dict[str, Any], str]:
    model = os.getenv("OPENROUTER_NICHE_MODEL", DEFAULT_MODELS["niche_model"])
    system_prompt = (
        "You are an Etsy SEO specialist. Output STRICT JSON only with keys `title` (<=140 chars) "
        "and `tags` (array of exactly 13 unique lowercase strings, EVERY tag strictly <=20 characters)."
    )
    user_prompt = (
        f"Product title concept: {brief['title_concept']}\n"
        f"Format: {brief['product_type']}\n"
        f"Audience: {brief['target_audience']}\n"
        f"Dimensions: {', '.join(brief['dimensions'])}\n"
        "Generate high-intent long-tail Etsy search tags. No single-word fluff, no tag over 20 chars."
    )
    return _chat_json(model, system_prompt, user_prompt, temperature=0.3), model


# ---------- 2. Claude Sonnet via OpenRouter: Human-Sounding Positioning & Descriptions ----------
def generate_product_blueprint_with_openrouter(
    niche: dict[str, Any],
    title_concept: str,
    product_type: str,
) -> tuple[dict[str, Any], str]:
    """Generates a niche-specific multi-page printable or 5-tab spreadsheet JSON blueprint."""
    model = os.getenv("OPENROUTER_COPY_MODEL", DEFAULT_MODELS["copy_model"])

    if product_type == "spreadsheet":
        system_prompt = (
            "You design high-value $15-$22 Etsy Excel & Google Sheets templates for specific professions and niches. "
            "Return STRICT JSON only. Every category, sample transaction, KPI, and tip must belong authentically "
            "to this exact niche (never generic placeholder text)."
        )
        user_prompt = (
            f"Create a spreadsheet blueprint for: '{title_concept}' (niche: {niche.get('keyword')}, audience: {niche.get('target_audience')}).\n"
            "Return JSON with exact keys:\n"
            "- subtitle (short 3-5 word editorial subtitle)\n"
            "- feature_callouts (array of 4 concrete benefit strings, max 48 chars each)\n"
            "- income_categories (array of 5 realistic income categories for this niche)\n"
            "- expense_categories (array of 8 realistic tax-deductible expense categories for this niche)\n"
            "- sample_transactions (array of 12 realistic rows across Jan-Jun, each object: "
            "{date: '2026-MM-DD', month: 'Jan'..'Dec', description: str, category: str, income: number, expense: number, notes: str})\n"
            "- setup_steps (array of 4 concise setup instructions tailored to this niche)"
        )
    else:
        system_prompt = (
            "You are a senior stationery & editorial product designer creating high-converting $9-$16 Etsy printable bundles. "
            "Return STRICT JSON only. Every page, form field, table column, and checklist item must be 100% tailored "
            "to this exact niche and buyer workflow — never generic daily-planner filler."
        )
        user_prompt = (
            f"Design a 4-page printable bundle blueprint for: '{title_concept}' "
            f"(format: {product_type}, niche: {niche.get('keyword')}, audience: {niche.get('target_audience')}).\n"
            "Return JSON with exact keys:\n"
            "- subtitle (short 3-5 word editorial subtitle)\n"
            "- feature_callouts (array of 4 concrete benefit strings, max 48 chars each)\n"
            "- pages (array of exactly 4 page objects). Each page object has:\n"
            "  - title (string, concise page heading)\n"
            "  - kicker (string, e.g. 'PAGE 01 / CLIENT INTAKE')\n"
            "  - blocks (array of 3 layout blocks per page). Each block has:\n"
            "    - heading (string, short uppercase section title)\n"
            "    - kind (one of: 'field_grid', 'table', 'checklist', 'notes_box')\n"
            "    - For 'field_grid': fields (array of 4 to 6 short field labels like 'Client Full Name', 'Emergency Vet Phone')\n"
            "    - For 'table': columns (array of 3 to 4 short column headers), rows (integer 4 to 6)\n"
            "    - For 'checklist': items (array of 5 to 6 real niche-specific actionable checklist items)\n"
            "    - For 'notes_box': prompt (short prompt line, e.g. 'Signature & Authorization Date' or 'Special Care Notes')"
        )

    return _chat_json(model, system_prompt, user_prompt, temperature=0.45), model


def rewrite_listing_with_openrouter(brief: dict[str, Any], niche: dict[str, Any]) -> tuple[dict[str, Any], str]:
    model = os.getenv("OPENROUTER_COPY_MODEL", DEFAULT_MODELS["copy_model"])
    system_prompt = (
        "You write Etsy digital product listings for an independent Scandinavian stationery & design press. "
        "CRITICAL STYLE RULES:\n"
        "- Sound like a real human studio owner, NEVER like AI copywriting.\n"
        "- BANNED words/cliches: elevate, unlock, seamlessly, game-changer, aesthetic vibes, empower, transform your life, delve, curated perfection.\n"
        "- Zero emojis. Clean line breaks, concrete dimensions, honest print/usage guidance.\n"
        "- Return STRICT JSON only with keys: `title` (<=140 chars, natural & searchable), `description` (plain text), and `suggested_price_usd` (number)."
    )
    user_prompt = (
        f"Niche keyword: {niche.get('keyword')}\n"
        f"Product concept: {brief['title_concept']} ({brief['product_type']})\n"
        f"Target buyer: {brief['target_audience']}\n"
        f"Included formats: {', '.join(brief['dimensions'])}\n"
        f"Edition code: {brief['edition_code']}\n"
        f"Current price: ${brief['suggested_price_usd']:.2f}\n"
        "Write the Etsy listing title and description now as strict JSON."
    )
    return _chat_json(model, system_prompt, user_prompt, temperature=0.55), model


# ---------- 3. Image Model via OpenRouter: Fine-Art Illustrations & Styled Room Mockups ----------
def generate_visual_asset_with_openrouter(
    brief: dict[str, Any], mode: str, out_path: Path
) -> dict[str, Any]:
    model = os.getenv("OPENROUTER_IMAGE_MODEL", DEFAULT_MODELS["image_model"])
    prompt = _build_editorial_image_prompt(brief, mode)

    res = _post_openrouter(
        {
            "model": model,
            "modalities": ["image", "text"],
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=90,
    )

    img_bytes = _extract_image_bytes(res)
    if not img_bytes:
        raise RuntimeError(
            f"Model '{model}' did not return an image payload. Try selecting 'google/gemini-2.5-flash-image-preview' or 'openai/gpt-5-image-mini' in Models & API Keys."
        )
    out_path.write_bytes(img_bytes)
    return {"provider": "openrouter", "model": model, "prompt": prompt}


def _extract_image_bytes(res: dict[str, Any]) -> bytes | None:
    msg = (res.get("choices") or [{}])[0].get("message", {})

    # Format A: OpenRouter standard `message.images` array
    for img_obj in msg.get("images") or []:
        url = (img_obj.get("image_url") or {}).get("url") or img_obj.get("url")
        if url:
            return _decode_or_download_image(url)

    # Format B: Multimodal `message.content` parts list
    content = msg.get("content")
    if isinstance(content, list):
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "image_url":
                url = (part.get("image_url") or {}).get("url")
                if url:
                    return _decode_or_download_image(url)
            if part.get("b64_json"):
                return base64.b64decode(part["b64_json"])

    # Format C: Embedded data URL inside string content
    if isinstance(content, str):
        m = re.search(r"data:image/[a-zA-Z0-9+.-]+;base64,[A-Za-z0-9+/=]+", content)
        if m:
            return _decode_or_download_image(m.group(0))
    return None


def _decode_or_download_image(url: str) -> bytes:
    if url.startswith("data:image/"):
        _, b64_part = url.split(",", 1)
        return base64.b64decode(b64_part)
    req = urllib.request.Request(url, headers={"User-Agent": "AtelierDesktop/0.2"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def _build_editorial_image_prompt(brief: dict[str, Any], mode: str) -> str:
    title = brief["title_concept"]
    palette = brief["palette"].replace("_", " ")
    if mode == "illustration":
        return (
            f"Create a fine art editorial illustration for '{title}', {palette} color palette on textured warm cotton rag paper, "
            "minimalist Scandinavian printmaking and organic linocut/gouache sensibility, balanced negative space, "
            "museum gallery quality, zero text, no watermark, no neon, no 3D gloss."
        )
    return (
        f"Create editorial daylight product photography of a minimalist {brief['product_type'].replace('_', ' ')} "
        f"for '{title}', {palette} palette, styled on a natural oak and warm linen surface with soft morning window shadows, "
        "Kinfolk magazine photography aesthetic, 50mm lens, authentic paper texture, no gibberish text, no watermarks."
    )
