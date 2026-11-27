use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ProductType {
    PrintablePlanner,
    WallArt,
    Spreadsheet,
    CanvaTemplate,
}

impl ProductType {
    pub fn as_label(&self) -> &'static str {
        match self {
            ProductType::PrintablePlanner => "Printable Planner",
            ProductType::WallArt => "Gallery Wall Art",
            ProductType::Spreadsheet => "Spreadsheet Workbook",
            ProductType::CanvaTemplate => "Canva Template",
        }
    }

    pub fn from_str_loose(s: &str) -> Self {
        let lower = s.trim().to_lowercase();
        if lower.contains("art") || lower.contains("poster") || lower.contains("print") && !lower.contains("planner") {
            ProductType::WallArt
        } else if lower.contains("sheet") || lower.contains("excel") || lower.contains("bookkeep") || lower.contains("budget") {
            ProductType::Spreadsheet
        } else if lower.contains("canva") || lower.contains("invite") || lower.contains("sign") {
            ProductType::CanvaTemplate
        } else {
            ProductType::PrintablePlanner
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum PaletteId {
    WarmLinen,
    ForestSage,
    TerracottaClay,
    CharcoalEditorial,
}

impl PaletteId {
    pub fn colors(&self) -> PaletteColors {
        match self {
            PaletteId::WarmLinen => PaletteColors {
                name: "Warm Linen",
                paper: "#F6F2EA",
                surface: "#FFFFFF",
                ink: "#1E1D1A",
                muted: "#6B655B",
                accent: "#9C523B",
                rule: "#DDD5C7",
            },
            PaletteId::ForestSage => PaletteColors {
                name: "Forest Sage",
                paper: "#F3F5F1",
                surface: "#FFFFFF",
                ink: "#1A2420",
                muted: "#586860",
                accent: "#2F5D46",
                rule: "#CFD9D1",
            },
            PaletteId::TerracottaClay => PaletteColors {
                name: "Terracotta Clay",
                paper: "#F7EFE8",
                surface: "#FFFDFB",
                ink: "#261B17",
                muted: "#765B50",
                accent: "#B84A2E",
                rule: "#E2CFC2",
            },
            PaletteId::CharcoalEditorial => PaletteColors {
                name: "Charcoal Editorial",
                paper: "#F4F3F0",
                surface: "#FFFFFF",
                ink: "#141414",
                muted: "#5D5D5A",
                accent: "#3C4650",
                rule: "#D4D2CC",
            },
        }
    }
}

#[derive(Debug, Clone, Copy, Serialize)]
pub struct PaletteColors {
    pub name: &'static str,
    pub paper: &'static str,
    pub surface: &'static str,
    pub ink: &'static str,
    pub muted: &'static str,
    pub accent: &'static str,
    pub rule: &'static str,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScoreBreakdown {
    pub demand: f64,
    pub competition: f64,
    pub price_margin: f64,
    pub buyer_intent: f64,
    pub seasonal_fit: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NicheIdea {
    pub id: String,
    pub keyword: String,
    pub product_type: ProductType,
    pub target_audience: String,
    pub avg_price_usd: f64,
    pub monthly_searches_est: u32,
    pub competing_listings_est: u32,
    pub seasonality: String,
    pub source: String,
    pub related_queries: Vec<String>,
    pub breakdown: ScoreBreakdown,
    pub opportunity_score: f64,
    pub notes: String,
    pub discovered_at: DateTime<Utc>,
}

impl NicheIdea {
    pub fn compute_score(b: &ScoreBreakdown) -> f64 {
        let low_comp = (10.0 - b.competition).clamp(0.0, 10.0);
        let raw = b.demand * 0.34
            + low_comp * 0.28
            + b.price_margin * 0.16
            + b.buyer_intent * 0.14
            + b.seasonal_fit * 0.08;
        (raw * 100.0).round() / 100.0
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProductBrief {
    pub slug: String,
    pub title_concept: String,
    pub subtitle: String,
    pub product_type: ProductType,
    pub palette: PaletteId,
    pub target_audience: String,
    pub dimensions: Vec<String>,
    pub sections: Vec<String>,
    pub suggested_price_usd: f64,
    pub edition_code: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GeneratedAsset {
    pub name: String,
    pub kind: String, // "product_file" | "mockup" | "bundle_zip"
    pub mime_type: String,
    pub relative_path: String,
    pub bytes: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ListingDraft {
    pub title: String,
    pub description: String,
    pub tags: Vec<String>,
    pub price_usd: f64,
    pub state: String,
    pub include_ai_disclosure: bool,
    pub etsy_listing_id: Option<String>,
    pub etsy_draft_url: Option<String>,
    pub canva_design_id: Option<String>,
    pub canva_edit_url: Option<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum RunStatus {
    PendingReview,
    Approved,
    DraftPushed,
    Rejected,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StudioRun {
    pub run_id: String,
    pub status: RunStatus,
    pub niche: NicheIdea,
    pub brief: ProductBrief,
    pub assets: Vec<GeneratedAsset>,
    pub listing: ListingDraft,
    pub bundle_slug: String,
    pub created_at: DateTime<Utc>,
    pub updated_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct AtelierDatabase {
    pub niches: Vec<NicheIdea>,
    pub runs: Vec<StudioRun>,
}
