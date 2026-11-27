use std::collections::HashSet;

use crate::models::{ListingDraft, ProductBrief, ProductType};

pub const MAX_ETSY_TITLE_LEN: usize = 140;
pub const MAX_ETSY_TAGS: usize = 13;
pub const MAX_ETSY_TAG_LEN: usize = 20;

pub fn generate_listing_draft(brief: &ProductBrief) -> ListingDraft {
    let title = build_etsy_title(brief);
    let tags = build_etsy_tags(brief);
    let description = build_etsy_description(brief, true);

    ListingDraft {
        title,
        description,
        tags,
        price_usd: brief.suggested_price_usd,
        state: "draft".to_string(),
        include_ai_disclosure: true,
        etsy_listing_id: None,
        etsy_draft_url: None,
        canva_design_id: None,
        canva_edit_url: None,
    }
}

fn build_etsy_title(brief: &ProductBrief) -> String {
    let suffix = match brief.product_type {
        ProductType::PrintablePlanner => "Minimalist Printable PDF, US Letter & A4, Instant Download",
        ProductType::WallArt => "Archival Minimalist Print Set, Multi-Ratio High-Res PDF, Digital Download",
        ProductType::Spreadsheet => "Excel & Google Sheets Workbook, Automated Dashboard, Instant Download",
        ProductType::CanvaTemplate => "Editable Canva Template, Modern Editorial Design, Instant Download",
    };

    let full = format!("{}, {}", brief.title_concept, suffix);
    if full.chars().count() <= MAX_ETSY_TITLE_LEN {
        full
    } else {
        full.chars()
            .take(MAX_ETSY_TITLE_LEN)
            .collect::<String>()
            .trim_end_matches(|c: char| c == ' ' || c == ',' || c == '|' || c == '-')
            .to_string()
    }
}

fn build_etsy_tags(brief: &ProductBrief) -> Vec<String> {
    let mut candidates: Vec<String> = match brief.product_type {
        ProductType::PrintablePlanner => vec![
            "minimalist planner".into(),
            "printable pdf".into(),
            "daily focus sheet".into(),
            "instant download".into(),
            "us letter a4".into(),
            "clean stationery".into(),
            "productivity sheet".into(),
            "home organization".into(),
        ],
        ProductType::WallArt => vec![
            "minimalist wall art".into(),
            "bauhaus poster".into(),
            "digital print set".into(),
            "modern gallery wall".into(),
            "instant download".into(),
            "living room decor".into(),
            "neutral art print".into(),
            "archival print pdf".into(),
        ],
        ProductType::Spreadsheet => vec![
            "excel template".into(),
            "google sheets".into(),
            "bookkeeping sheet".into(),
            "small business tool".into(),
            "finance tracker".into(),
            "budget workbook".into(),
            "instant download".into(),
            "expense spreadsheet".into(),
        ],
        ProductType::CanvaTemplate => vec![
            "canva template".into(),
            "editable download".into(),
            "modern signage".into(),
            "editorial design".into(),
            "instant download".into(),
            "diy event sign".into(),
            "minimalist template".into(),
            "printable poster".into(),
        ],
    };

    for word in brief.title_concept.split_whitespace() {
        let clean: String = word
            .chars()
            .filter(|c| c.is_ascii_alphanumeric())
            .collect::<String>()
            .to_lowercase();
        if clean.len() >= 3 {
            candidates.push(format!("{clean} printable"));
            candidates.push(format!("{clean} template"));
            candidates.push(clean);
        }
    }

    candidates.extend([
        "digital download".into(),
        "desk printable".into(),
        "gift idea".into(),
        "studio edition".into(),
    ]);

    let mut seen = HashSet::new();
    let mut tags = Vec::new();
    for raw in candidates {
        let trimmed: String = raw
            .trim()
            .to_lowercase()
            .chars()
            .take(MAX_ETSY_TAG_LEN)
            .collect::<String>()
            .trim()
            .to_string();
        if !trimmed.is_empty() && seen.insert(trimmed.clone()) {
            tags.push(trimmed);
        }
        if tags.len() == MAX_ETSY_TAGS {
            break;
        }
    }
    tags
}

pub fn build_etsy_description(brief: &ProductBrief, include_ai_disclosure: bool) -> String {
    let dims = brief
        .dimensions
        .iter()
        .map(|d| format!("  • {d}"))
        .collect::<Vec<_>>()
        .join("\n");
    let sections = brief
        .sections
        .iter()
        .map(|s| format!("  • {s}"))
        .collect::<Vec<_>>()
        .join("\n");

    let disclosure = if include_ai_disclosure {
        "\nPRODUCTION NOTE\n  • Layout architecture and drafting assisted with automated studio tools, manually inspected for typography, print margins, and readability."
    } else {
        ""
    };

    format!(
        "{title} — {subtitle}\n\
         Edition {edition} · Designed for {audience}\n\n\
         WHAT YOU RECEIVE\n\
         {dims}\n\n\
         INSIDE THIS EDITION\n\
         {sections}\n\n\
         HOW INSTANT DOWNLOAD WORKS\n\
         1. Complete checkout on Etsy.\n\
         2. Access your files immediately under You -> Purchases and Reviews.\n\
         3. Print at home (100% scale, no borders) or open directly in your preferred digital app.\n\n\
         PLEASE NOTE\n\
         • This is a digital product; no physical item will be mailed.\n\
         • For personal or single-business use only.{disclosure}\n",
        title = brief.title_concept,
        subtitle = brief.subtitle,
        edition = brief.edition_code,
        audience = brief.target_audience,
    )
}
