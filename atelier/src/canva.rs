use serde::Serialize;
use serde_json::json;

use crate::config::AppConfig;
use crate::http_client::http_request;
use crate::models::{ProductType, StudioRun};

const CANVA_API_BASE: &str = "https://api.canva.com/rest/v1";

#[derive(Debug, Serialize)]
pub struct CanvaDesignOutcome {
    pub mode: String, // "live" | "dry_run"
    pub design_id: Option<String>,
    pub edit_url: Option<String>,
    pub message: String,
    pub payload: serde_json::Value,
}

fn dimensions_px(product_type: ProductType) -> (u32, u32) {
    match product_type {
        ProductType::PrintablePlanner => (2550, 3300), // US Letter 300 DPI
        ProductType::WallArt => (2400, 3600),          // 2:3 Poster Ratio
        ProductType::Spreadsheet => (1920, 1080),      // Listing showcase slide
        ProductType::CanvaTemplate => (2400, 3200),    // 18x24 / 3:4 signage
    }
}

/// Creates a matching editable document in the user's Canva account via Canva Connect API v1.
pub async fn create_canva_design(
    config: &AppConfig,
    run: &StudioRun,
) -> Result<CanvaDesignOutcome, String> {
    let (width, height) = dimensions_px(run.brief.product_type);
    let payload = json!({
        "design_type": {
            "type": "custom",
            "width": width,
            "height": height
        },
        "title": format!("{} ({})", run.brief.title_concept, run.brief.edition_code)
    });

    if !config.canva_configured() {
        return Ok(CanvaDesignOutcome {
            mode: "dry_run".into(),
            design_id: None,
            edit_url: None,
            message: "CANVA_ACCESS_TOKEN not set in .env — previewing Canva Connect API v1 payload."
                .into(),
            payload,
        });
    }

    let endpoint = format!("{CANVA_API_BASE}/designs");
    let body = serde_json::to_string(&payload).map_err(|e| format!("Serialize Canva payload: {e}"))?;
    let headers = [
        ("Authorization", format!("Bearer {}", config.canva_access_token)),
        ("Accept", "application/json".to_string()),
    ];

    let resp = http_request("POST", &endpoint, &headers, Some(&body), 20).await?;
    if resp.status < 200 || resp.status >= 300 {
        return Err(format!(
            "Canva API returned HTTP {}: {}",
            resp.status,
            resp.body.chars().take(320).collect::<String>()
        ));
    }

    let data: serde_json::Value =
        serde_json::from_str(&resp.body).map_err(|e| format!("Invalid Canva response: {e}"))?;
    let design_id = data
        .pointer("/design/id")
        .and_then(|v| v.as_str())
        .map(String::from);
    let edit_url = data
        .pointer("/design/urls/edit_url")
        .and_then(|v| v.as_str())
        .map(String::from);

    Ok(CanvaDesignOutcome {
        mode: "live".into(),
        design_id,
        edit_url,
        message: "Created editable Canva design linked to this studio run.".into(),
        payload,
    })
}
