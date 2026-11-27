use chrono::Utc;
use uuid::Uuid;

use crate::http_client::{http_request, url_encode};
use crate::models::{NicheIdea, ProductType, ScoreBreakdown};

pub fn curated_seed_niches() -> Vec<NicheIdea> {
    let seeds = vec![
        (
            "ADHD minimalist daily focus planner",
            ProductType::PrintablePlanner,
            "Neurodivergent professionals & students seeking calm, low-friction daily structure",
            7.50,
            18400,
            14200,
            "Evergreen (Q1 + Back-to-School peaks)",
            8.9,
            5.6,
            6.8,
            9.1,
            8.4,
            "Clean Swiss typography and generous white space strongly outperform cluttered rainbow planners.",
            vec![
                "adhd daily planner printable".into(),
                "minimalist time block sheet".into(),
                "executive function checklist pdf".into(),
            ],
        ),
        (
            "small business bookkeeping spreadsheet",
            ProductType::Spreadsheet,
            "Etsy sellers, freelancers, and independent studio owners",
            16.90,
            22100,
            11800,
            "Evergreen (Jan–Apr tax peak)",
            8.8,
            5.1,
            9.2,
            9.3,
            8.7,
            "High perceived ROI justifies $14–$24 pricing when paired with an automatic P&L dashboard.",
            vec![
                "etsy seller bookkeeping excel".into(),
                "freelance income expense tracker".into(),
                "small business tax spreadsheet".into(),
            ],
        ),
        (
            "mid-century bauhaus archival wall art set",
            ProductType::WallArt,
            "Design-conscious apartment renters and home office decorators",
            11.00,
            14600,
            16900,
            "Evergreen",
            8.1,
            6.0,
            7.8,
            8.4,
            7.9,
            "Crisp vector geometry prints sharply at 24x36 without raster artifacts; bundle 2:3, 3:4, and 4:5 ratios.",
            vec![
                "bauhaus geometric print set".into(),
                "neutral mid century poster pdf".into(),
                "minimalist gallery wall download".into(),
            ],
        ),
        (
            "weekly home reset & cleaning checklist",
            ProductType::PrintablePlanner,
            "Busy households and minimalist homemakers",
            6.50,
            12800,
            8900,
            "Evergreen (Spring peak)",
            7.9,
            4.3,
            6.4,
            8.6,
            8.2,
            "Lower-competition sub-niche; room-by-room cadence sells strongly as a 3-page bundle.",
            vec![
                "weekly cleaning schedule printable".into(),
                "sunday reset checklist pdf".into(),
                "declutter tracker minimalist".into(),
            ],
        ),
        (
            "modern editorial wedding welcome sign template",
            ProductType::CanvaTemplate,
            "DIY modern brides and boutique wedding coordinators",
            12.50,
            26400,
            21500,
            "Spring–Autumn wedding peak",
            9.2,
            6.7,
            8.1,
            9.4,
            7.6,
            "Editorial serif typography with clean 18x24 and 24x36 Canva templates converts well.",
            vec![
                "minimalist wedding welcome sign canva".into(),
                "editorial serif wedding signage".into(),
                "modern reception poster template".into(),
            ],
        ),
        (
            "quarterly cash flow & savings tracker workbook",
            ProductType::Spreadsheet,
            "Young families and solo consultants managing irregular income",
            14.50,
            11200,
            6700,
            "Evergreen (Q1 + Q4 peaks)",
            7.7,
            3.9,
            8.7,
            8.8,
            8.3,
            "Underserved angle compared to generic monthly budgets; clear visual summary tabs win reviews.",
            vec![
                "quarterly budget spreadsheet excel".into(),
                "irregular income tracker template".into(),
                "savings goal workbook download".into(),
            ],
        ),
    ];

    seeds
        .into_iter()
        .map(
            |(
                keyword,
                product_type,
                audience,
                price,
                searches,
                competing,
                seasonality,
                demand,
                competition,
                price_margin,
                buyer_intent,
                seasonal_fit,
                notes,
                related,
            )| {
                let breakdown = ScoreBreakdown {
                    demand,
                    competition,
                    price_margin,
                    buyer_intent,
                    seasonal_fit,
                };
                NicheIdea {
                    id: Uuid::new_v4().to_string()[..8].to_string(),
                    keyword: keyword.to_string(),
                    product_type,
                    target_audience: audience.to_string(),
                    avg_price_usd: price,
                    monthly_searches_est: searches,
                    competing_listings_est: competing,
                    seasonality: seasonality.to_string(),
                    source: "curated_baseline".to_string(),
                    related_queries: related,
                    opportunity_score: NicheIdea::compute_score(&breakdown),
                    notes: notes.to_string(),
                    discovered_at: Utc::now(),
                }
            },
        )
        .collect()
}

/// Live keyword research: queries Google Suggest for real buyer long-tail signals
/// (with graceful fallback when offline) and computes an explainable opportunity score.
pub async fn research_live_keyword(
    query: &str,
    product_type_override: Option<ProductType>,
) -> NicheIdea {
    let cleaned = query.trim();
    let product_type = product_type_override.unwrap_or_else(|| infer_product_type(cleaned));

    let (related_queries, source) = match fetch_google_suggestions(cleaned).await {
        Ok(list) if !list.is_empty() => (list, "live_suggest".to_string()),
        _ => (local_keyword_expansions(cleaned, product_type), "heuristic_offline".to_string()),
    };

    score_keyword_idea(cleaned, product_type, related_queries, source)
}

async fn fetch_google_suggestions(query: &str) -> Result<Vec<String>, String> {
    let encoded = url_encode(&format!("{query} etsy"));
    let url = format!(
        "https://suggestqueries.google.com/complete/search?client=firefox&q={encoded}"
    );
    let resp = http_request("GET", &url, &[("Accept", "application/json".into())], None, 5).await?;
    if resp.status != 200 {
        return Err(format!("Unexpected status {}", resp.status));
    }

    let parsed: serde_json::Value =
        serde_json::from_str(&resp.body).map_err(|e| format!("Invalid suggest JSON: {e}"))?;
    let suggestions = parsed
        .get(1)
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|item| item.as_str().map(|s| s.trim().to_string()))
                .filter(|s| !s.is_empty())
                .take(6)
                .collect::<Vec<_>>()
        })
        .unwrap_or_default();

    Ok(suggestions)
}

fn local_keyword_expansions(query: &str, product_type: ProductType) -> Vec<String> {
    let suffix = match product_type {
        ProductType::PrintablePlanner => ["printable pdf", "minimalist layout", "us letter a4"],
        ProductType::WallArt => ["digital print", "gallery wall set", "minimalist poster"],
        ProductType::Spreadsheet => ["excel template", "google sheets", "automatic dashboard"],
        ProductType::CanvaTemplate => ["canva template", "editable download", "modern typography"],
    };
    suffix.iter().map(|s| format!("{query} {s}")).collect()
}

pub fn infer_product_type(keyword: &str) -> ProductType {
    ProductType::from_str_loose(keyword)
}

fn score_keyword_idea(
    keyword: &str,
    product_type: ProductType,
    related_queries: Vec<String>,
    source: String,
) -> NicheIdea {
    let words: Vec<&str> = keyword.split_whitespace().collect();
    let word_count = words.len() as f64;
    let lower = keyword.to_lowercase();

    // Long-tail specificity reduces competition while preserving strong purchase intent.
    let intent_terms = [
        "printable",
        "template",
        "spreadsheet",
        "planner",
        "tracker",
        "checklist",
        "wall art",
        "poster",
        "bundle",
        "canva",
        "pdf",
        "excel",
    ];
    let intent_hits = intent_terms.iter().filter(|t| lower.contains(**t)).count() as f64;

    let demand = (6.4 + (related_queries.len().min(6) as f64) * 0.42).clamp(4.0, 9.6);
    let competition = (8.2 - (word_count - 2.0).max(0.0) * 0.75).clamp(2.8, 8.8);

    let avg_price_usd = match product_type {
        ProductType::Spreadsheet => 14.90,
        ProductType::CanvaTemplate => 11.50,
        ProductType::WallArt => 9.50,
        ProductType::PrintablePlanner => 7.00,
    };
    let price_margin = ((avg_price_usd / 18.0) * 10.0).clamp(4.5, 9.5);
    let buyer_intent = (6.6 + intent_hits * 0.85).clamp(5.5, 9.6);
    let seasonal_fit = if lower.contains("christmas") || lower.contains("halloween") {
        6.5
    } else {
        8.4
    };

    let breakdown = ScoreBreakdown {
        demand: round1(demand),
        competition: round1(competition),
        price_margin: round1(price_margin),
        buyer_intent: round1(buyer_intent),
        seasonal_fit: round1(seasonal_fit),
    };

    let monthly_searches_est = (demand * 1850.0) as u32;
    let competing_listings_est = (competition * 2600.0) as u32;

    let target_audience = match product_type {
        ProductType::PrintablePlanner => "Productivity-focused buyers looking for clean printable pages",
        ProductType::WallArt => "Home decor buyers curating minimalist framed wall prints",
        ProductType::Spreadsheet => "Small business owners and households tracking finances cleanly",
        ProductType::CanvaTemplate => "Creators and event hosts needing fast editable templates",
    };

    NicheIdea {
        id: Uuid::new_v4().to_string()[..8].to_string(),
        keyword: keyword.to_string(),
        product_type,
        target_audience: target_audience.to_string(),
        avg_price_usd,
        monthly_searches_est,
        competing_listings_est,
        seasonality: "Evergreen".to_string(),
        source,
        related_queries,
        opportunity_score: NicheIdea::compute_score(&breakdown),
        notes: format!(
            "Long-tail specificity ({} words) with {} high-intent buyer signals.",
            words.len(),
            intent_hits as u32
        ),
        discovered_at: Utc::now(),
    }
}

/// Imports niche rows from eRank, EverBee, or custom CSV exports.
/// Flexible header matching: `keyword`, `searches`/`volume`, `competition`/`listings`, `price`, `type`.
pub fn import_niche_csv(csv_text: &str) -> Result<Vec<NicheIdea>, String> {
    let mut reader = csv::ReaderBuilder::new()
        .flexible(true)
        .trim(csv::Trim::All)
        .from_reader(csv_text.as_bytes());

    let headers = reader
        .headers()
        .map_err(|e| format!("Invalid CSV header: {e}"))?
        .iter()
        .map(|h| h.to_lowercase())
        .collect::<Vec<_>>();

    let find_col = |names: &[&str]| -> Option<usize> {
        headers
            .iter()
            .position(|h| names.iter().any(|&n| h.contains(n)))
    };

    let kw_col = find_col(&["keyword", "niche", "query", "term"]).unwrap_or(0);
    let search_col = find_col(&["search", "volume", "demand"]);
    let comp_col = find_col(&["comp", "listing", "results"]);
    let price_col = find_col(&["price", "avg_price", "usd"]);
    let type_col = find_col(&["type", "category", "format"]);

    let mut imported = Vec::new();
    for result in reader.records() {
        let record = result.map_err(|e| format!("CSV parse error: {e}"))?;
        let keyword = record.get(kw_col).unwrap_or("").trim();
        if keyword.is_empty() {
            continue;
        }

        let searches: u32 = search_col
            .and_then(|i| record.get(i))
            .and_then(parse_num_u32)
            .unwrap_or(8500);
        let competing: u32 = comp_col
            .and_then(|i| record.get(i))
            .and_then(parse_num_u32)
            .unwrap_or(11000);
        let price: f64 = price_col
            .and_then(|i| record.get(i))
            .and_then(parse_num_f64)
            .unwrap_or(9.0);
        let product_type = type_col
            .and_then(|i| record.get(i))
            .filter(|s| !s.is_empty())
            .map(ProductType::from_str_loose)
            .unwrap_or_else(|| infer_product_type(keyword));

        let demand = ((searches as f64).log10().max(1.0) * 2.1).clamp(3.0, 9.8);
        let competition = ((competing as f64).log10().max(1.0) * 1.9).clamp(2.0, 9.6);
        let price_margin = ((price / 18.0) * 10.0).clamp(3.5, 9.6);

        let breakdown = ScoreBreakdown {
            demand: round1(demand),
            competition: round1(competition),
            price_margin: round1(price_margin),
            buyer_intent: 8.3,
            seasonal_fit: 8.0,
        };

        imported.push(NicheIdea {
            id: Uuid::new_v4().to_string()[..8].to_string(),
            keyword: keyword.to_string(),
            product_type,
            target_audience: "Imported from CSV research export".to_string(),
            avg_price_usd: (price * 100.0).round() / 100.0,
            monthly_searches_est: searches,
            competing_listings_est: competing,
            seasonality: "Imported".to_string(),
            source: "csv_import".to_string(),
            related_queries: local_keyword_expansions(keyword, product_type),
            opportunity_score: NicheIdea::compute_score(&breakdown),
            notes: format!(
                "Imported CSV metric: ~{} monthly searches vs {} competing listings.",
                searches, competing
            ),
            discovered_at: Utc::now(),
        });
    }

    if imported.is_empty() {
        return Err("No valid niche rows found in CSV.".to_string());
    }
    Ok(imported)
}

fn parse_num_u32(raw: &str) -> Option<u32> {
    let cleaned: String = raw.chars().filter(|c| c.is_ascii_digit()).collect();
    cleaned.parse::<u32>().ok()
}

fn parse_num_f64(raw: &str) -> Option<f64> {
    let cleaned: String = raw
        .chars()
        .filter(|c| c.is_ascii_digit() || *c == '.')
        .collect();
    cleaned.parse::<f64>().ok()
}

fn round1(v: f64) -> f64 {
    (v * 10.0).round() / 10.0
}
