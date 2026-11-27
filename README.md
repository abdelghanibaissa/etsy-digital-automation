# Atelier — Etsy Digital Product Automation Studio

A tactile, editorial desktop studio for researching low-competition Etsy digital product niches, generating print-ready multi-page vector PDFs, live-formula 5-tab `.xlsx` workbooks, high-resolution `2400×1800` Etsy listing carousels, `1000×1500` Pinterest Pins, and pushing approved drafts to Etsy Open API v3.

## Highlights

- **01 / Research Desk**
  - **0-Review New Shop Mode** prioritizing low-competition (`≤ 5,000` listings) utility micro-niches with healthy `$8.50–$22` margins
  - **DeepSeek** niche ideation, bulk 13-tag SEO extraction, and conservative **Expected Selling & Net Profit Forecast** (exact Etsy fee math: `$0.20` renew + `6.5%` transaction + `3% + $0.25` payment)
  - **Recommended Next Upload** card tracking untouched niches, format diversity, and seasonality
  - **eRank / EverBee CSV importer** + one-click **Verify on Etsy ↗**
- **02 / Design Press**
  - **Claude Sonnet 5.5** niche-aware product blueprints (with offline studio presets)
  - **4-Page Printables** (US Letter + ISO A4 pure-vector PDF 1.4)
  - **5-Tab Live-Formula `.xlsx` Workbooks** (`Dashboard` with `=SUMIF`, 12-Month `Monthly_PL` with `=SUMIFS`, `Transactions`, `Categories`, `Setup_Guide`) + Quick-Start PDF
  - **3-Plate Archival Wall Art Triptychs** across 4 print ratios (`2:3`, `3:4`, `4:5`, `ISO A4`)
  - **Clickable Canva Template Access PDFs** with real PDF URI hyperlink annotations
  - **5-Slide `2400×1800` Etsy Listing Carousel + `1000×1500` Pinterest Pin** auto-rasterized to PNG on Windows via headless Microsoft Edge
- **03 / Review & Etsy Desk**
  - Tactile archival-paper Light & warm-charcoal Dark themes
  - Live Etsy SEO editor (140-char title meter, 13-tag ≤20-char chip editor, live net margin calculator, one-click Copy buttons)
  - **OpenRouter single-key routing** (`OPENROUTER_API_KEY` powers DeepSeek, Claude Sonnet 5.5, and Image Generation for AI Room Mockups / Artwork)
  - **Etsy Open API v3** Draft Listing publisher + **Canva Connect API** integration

## Quick Start

### Option A — Instant Windows Desktop App (Zero Dependencies, Works with Smart App Control ON)
```powershell
git clone https://github.com/abdelghanibaissa/etsy-digital-automation.git
cd etsy-digital-automation\atelier
.\create-desktop-shortcut.ps1
.\launch-atelier.cmd
```
*(Requires Python 3.11+ and Microsoft Edge/Chrome; uses 100% Python stdlib — no `pip install` needed.)*

### Option B — Native Rust Desktop App (`tao` + `wry` WebView2 + Axum)
```powershell
cd etsy-digital-automation\atelier
cargo test
cargo run
```

## Configuration
Copy `.env.example` to `atelier/.env` (or click **OpenRouter Key & Models →** inside the app):
- `OPENROUTER_API_KEY` — single key powering `deepseek/deepseek-chat`, `anthropic/claude-sonnet-5.5`, and `google/gemini-2.5-flash-image-preview`
- Optional: `ETSY_API_KEY`, `ETSY_SHOP_ID`, `ETSY_ACCESS_TOKEN`, `CANVA_ACCESS_TOKEN`
