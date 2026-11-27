use serde::Serialize;
use serde_json::json;

use crate::config::AppConfig;
use crate::http_client::{http_request, url_encode};
use crate::models::{ProductType, StudioRun};

const ETSY_API_BASE: &str = "https://openapi.etsy.com/v3/application";

#[derive(Debug, Serialize)]
pub struct EtsyPushOutcome {
    pub mode: String, // "live" | "dry_run"
    pub endpoint: String,
    pub listing_id: Option<String>,
    pub draft_url: Option<String>,
    pub message: String,
    pub payload: serde_json::Value,
}

pub fn build_oauth_authorize_url(config: &AppConfig, state: &str, code_challenge: &str) -> String {
    let client_id = if config.etsy_api_key.is_empty() {
        "YOUR_ETSY_API_KEY"
    } else {
        &config.etsy_api_key
    };
    let scope = url_encode("listings_w listings_r shops_r");
    let redirect = url_encode(&config.etsy_redirect_uri);
    format!(
        "https://www.etsy.com/oauth/connect?response_type=code&client_id={client_id}&redirect_uri={redirect}&scope={scope}&state={state}&code_challenge={code_challenge}&code_challenge_method=S256"
    )
}

fn taxonomy_for(product_type: ProductType) -> u64 {
    match product_type {
        ProductType::WallArt => 2078,          // Digital Prints
        ProductType::PrintablePlanner => 1265, // Planners & Templates
        ProductType::Spreadsheet => 2078,      // Digital Downloads / Templates
        ProductType::CanvaTemplate => 2078,    // Templates
    }
}

/// Pushes a StudioRun as an Etsy Draft listing via Open API v3.
/// Never auto-publishes directly to active inventory — listings land in Etsy Shop Manager Drafts.
pub async fn push_draft_listing(
    config: &AppConfig,
    run: &StudioRun,
    force_dry_run: bool,
) -> Result<EtsyPushOutcome, String> {
    let payload = json!({
        "quantity": 999,
        "title": run.listing.title,
        "description": run.listing.description,
        "price": run.listing.price_usd,
        "who_made": "i_did",
        "when_made": "2020_2026",
        "taxonomy_id": taxonomy_for(run.brief.product_type),
        "type": "download",
        "tags": run.listing.tags,
        "state": "draft",
        "is_supply": false
    });

    let shop_id = if config.etsy_shop_id.is_empty() {
        "<ETSY_SHOP_ID>"
    } else {
        &config.etsy_shop_id
    };
    let endpoint = format!("{ETSY_API_BASE}/shops/{shop_id}/listings");

    if force_dry_run || !config.etsy_configured() {
        return Ok(EtsyPushOutcome {
            mode: "dry_run".into(),
            endpoint,
            listing_id: None,
            draft_url: None,
            message: if config.etsy_configured() {
                "Dry-run preview generated. Uncheck dry-run to push draft to Etsy Shop Manager."
                    .into()
            } else {
                "Etsy credentials not configured in .env yet — generated validated Open API v3 draft payload."
                    .into()
            },
            payload,
        });
    }

    let body = serde_json::to_string(&payload).map_err(|e| format!("Serialize payload: {e}"))?;
    let headers = [
        ("x-api-key", config.etsy_api_key.clone()),
        ("Authorization", format!("Bearer {}", config.etsy_access_token)),
        ("Accept", "application/json".to_string()),
    ];

    let resp = http_request("POST", &endpoint, &headers, Some(&body), 20).await?;
    if resp.status < 200 || resp.status >= 300 {
        return Err(format!(
            "Etsy API returned HTTP {}: {}",
            resp.status,
            resp.body.chars().take(320).collect::<String>()
        ));
    }

    let data: serde_json::Value =
        serde_json::from_str(&resp.body).map_err(|e| format!("Invalid Etsy JSON response: {e}"))?;
    let listing_id = data
        .get("listing_id")
        .and_then(|v| v.as_u64().map(|n| n.to_string()).or_else(|| v.as_str().map(String::from)));
    let draft_url = listing_id
        .as_ref()
        .map(|id| format!("https://www.etsy.com/your/shops/me/tools/listings/{id}"));

    Ok(EtsyPushOutcome {
        mode: "live".into(),
        endpoint,
        listing_id,
        draft_url,
        message: "Draft listing created in Etsy Shop Manager. Attach your ZIP & mockups or review before publishing.".into(),
        payload,
    })
}
