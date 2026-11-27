use std::path::PathBuf;
use std::process::Command;
use std::sync::Arc;

use axum::extract::{Path, Query, State};
use axum::http::{header, StatusCode};
use axum::response::{Html, IntoResponse};
use axum::routing::{delete, get, post, put};
use axum::{Json, Router};
use chrono::Utc;
use serde::{Deserialize, Serialize};
use tower_http::cors::CorsLayer;
use tower_http::services::ServeDir;
use uuid::Uuid;

use crate::canva;
use crate::config::AppConfig;
use crate::design;
use crate::etsy;
use crate::models::{ListingDraft, PaletteId, ProductType, RunStatus, StudioRun};
use crate::research;
use crate::seo;
use crate::store::AtelierStore;

const EMBEDDED_INDEX_HTML: &str = include_str!("../web/index.html");
const EMBEDDED_STYLES_CSS: &str = include_str!("../web/styles.css");
const EMBEDDED_APP_JS: &str = include_str!("../web/app.js");
const EMBEDDED_ICON_PNG: &[u8] = include_bytes!("../assets/icon.png");
const EMBEDDED_FAVICON_ICO: &[u8] = include_bytes!("../assets/atelier.ico");

pub struct AppState {
    pub config: AppConfig,
    pub store: AtelierStore,
}

#[derive(Debug, Serialize)]
struct ApiError {
    error: String,
}

fn err_resp(status: StatusCode, msg: impl Into<String>) -> (StatusCode, Json<ApiError>) {
    (status, Json(ApiError { error: msg.into() }))
}

pub fn build_router(state: Arc<AppState>) -> Router {
    let output_service = ServeDir::new(&state.config.output_dir);

    Router::new()
        .route("/", get(serve_index_html))
        .route("/styles.css", get(serve_styles_css))
        .route("/app.js", get(serve_app_js))
        .route("/icon.png", get(serve_icon_png))
        .route("/favicon.ico", get(serve_favicon_ico))
        .route("/api/health", get(health_handler))
        .route("/api/niches", get(list_niches_handler).delete(clear_niches_handler))
        .route("/api/niches/{id}", delete(delete_niche_handler))
        .route("/api/niches/research", post(research_niche_handler))
        .route("/api/niches/import-csv", post(import_csv_handler))
        .route("/api/runs", get(list_runs_handler))
        .route("/api/runs/generate", post(generate_run_handler))
        .route("/api/runs/{id}", get(get_run_handler).delete(delete_run_handler))
        .route("/api/runs/{id}/assets", delete(delete_run_asset_handler))
        .route("/api/runs/{id}/listing", put(update_listing_handler))
        .route("/api/runs/{id}/status", post(update_status_handler))
        .route("/api/runs/{id}/push-etsy", post(push_etsy_handler))
        .route("/api/runs/{id}/create-canva", post(create_canva_handler))
        .route("/api/etsy/auth-url", get(etsy_auth_url_handler))
        .route("/api/desktop/open-folder", post(open_folder_handler))
        .route("/api/desktop/open-file", post(open_file_handler))
        .nest_service("/files", output_service)
        .layer(CorsLayer::permissive())
        .with_state(state)
}

async fn serve_index_html() -> Html<&'static str> {
    Html(EMBEDDED_INDEX_HTML)
}

async fn serve_styles_css() -> impl IntoResponse {
    ([(header::CONTENT_TYPE, "text/css; charset=utf-8")], EMBEDDED_STYLES_CSS)
}

async fn serve_app_js() -> impl IntoResponse {
    (
        [(header::CONTENT_TYPE, "application/javascript; charset=utf-8")],
        EMBEDDED_APP_JS,
    )
}

async fn serve_icon_png() -> impl IntoResponse {
    ([(header::CONTENT_TYPE, "image/png")], EMBEDDED_ICON_PNG)
}

async fn serve_favicon_ico() -> impl IntoResponse {
    ([(header::CONTENT_TYPE, "image/x-icon")], EMBEDDED_FAVICON_ICO)
}

async fn health_handler(State(state): State<Arc<AppState>>) -> Json<serde_json::Value> {
    let niches = state.store.list_niches();
    let runs = state.store.list_runs();
    Json(serde_json::json!({
        "status": "ok",
        "app": "Atelier — Etsy Digital Press",
        "mode": "desktop",
        "output_dir": state.config.output_dir.to_string_lossy(),
        "etsy_configured": state.config.etsy_configured(),
        "canva_configured": state.config.canva_configured(),
        "niche_count": niches.len(),
        "run_count": runs.len(),
        "pending_review": runs.iter().filter(|r| r.status == RunStatus::PendingReview).count(),
        "approved": runs.iter().filter(|r| r.status == RunStatus::Approved).count(),
        "draft_pushed": runs.iter().filter(|r| r.status == RunStatus::DraftPushed).count(),
    }))
}

async fn list_niches_handler(State(state): State<Arc<AppState>>) -> Json<serde_json::Value> {
    let niches = state.store.list_niches();
    Json(serde_json::json!({ "niches": niches }))
}

async fn delete_niche_handler(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    let (removed, remaining) = state
        .store
        .delete_niche(&id)
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;
    if !removed {
        return Err(err_resp(StatusCode::NOT_FOUND, format!("Niche not found: {id}")));
    }
    Ok(Json(serde_json::json!({ "deleted": id, "niches": remaining })))
}

async fn clear_niches_handler(
    State(state): State<Arc<AppState>>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    state
        .store
        .clear_niches()
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;
    Ok(Json(serde_json::json!({ "cleared": true, "niches": [] })))
}

async fn delete_run_handler(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    let (removed, remaining) = state
        .store
        .delete_run(&id)
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;
    let Some(run) = removed else {
        return Err(err_resp(StatusCode::NOT_FOUND, format!("Run not found: {id}")));
    };
    if let Ok(bundle_dir) = resolve_safe_output_path(&state.config.output_dir, &run.bundle_slug) {
        let _ = std::fs::remove_dir_all(bundle_dir);
    }
    Ok(Json(serde_json::json!({ "deleted": id, "runs": remaining })))
}

#[derive(Debug, Deserialize)]
struct DeleteAssetQuery {
    path: String,
}

async fn delete_run_asset_handler(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
    Query(q): Query<DeleteAssetQuery>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    let updated = state
        .store
        .delete_run_asset(&id, &q.path)
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?
        .ok_or_else(|| err_resp(StatusCode::NOT_FOUND, format!("Run not found: {id}")))?;
    if let Ok(target) = resolve_safe_output_path(&state.config.output_dir, &q.path) {
        let _ = std::fs::remove_file(target);
    }
    Ok(Json(serde_json::json!({ "deleted_asset": q.path, "run": updated })))
}

#[derive(Debug, Deserialize)]
struct ResearchRequest {
    keyword: String,
    product_type: Option<ProductType>,
}

async fn research_niche_handler(
    State(state): State<Arc<AppState>>,
    Json(req): Json<ResearchRequest>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    if req.keyword.trim().is_empty() {
        return Err(err_resp(StatusCode::BAD_REQUEST, "Keyword cannot be empty."));
    }
    let idea = research::research_live_keyword(&req.keyword, req.product_type).await;
    let all = state
        .store
        .upsert_niches(vec![idea.clone()])
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;

    Ok(Json(serde_json::json!({
        "idea": idea,
        "niches": all,
    })))
}

#[derive(Debug, Deserialize)]
struct CsvImportRequest {
    csv_text: String,
}

async fn import_csv_handler(
    State(state): State<Arc<AppState>>,
    Json(req): Json<CsvImportRequest>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    let imported = research::import_niche_csv(&req.csv_text)
        .map_err(|e| err_resp(StatusCode::BAD_REQUEST, e))?;
    let count = imported.len();
    let all = state
        .store
        .upsert_niches(imported)
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;

    Ok(Json(serde_json::json!({
        "imported_count": count,
        "niches": all,
    })))
}

async fn list_runs_handler(State(state): State<Arc<AppState>>) -> Json<serde_json::Value> {
    let runs = state.store.list_runs();
    Json(serde_json::json!({ "runs": runs }))
}

async fn get_run_handler(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
) -> Result<Json<StudioRun>, (StatusCode, Json<ApiError>)> {
    state
        .store
        .get_run(&id)
        .map(Json)
        .ok_or_else(|| err_resp(StatusCode::NOT_FOUND, format!("Run not found: {id}")))
}

#[derive(Debug, Deserialize)]
struct GenerateRunRequest {
    niche_id: Option<String>,
    keyword: Option<String>,
    product_type: Option<ProductType>,
    palette: Option<PaletteId>,
    custom_title: Option<String>,
}

async fn generate_run_handler(
    State(state): State<Arc<AppState>>,
    Json(req): Json<GenerateRunRequest>,
) -> Result<Json<StudioRun>, (StatusCode, Json<ApiError>)> {
    let niche = if let Some(id) = req.niche_id.as_deref().filter(|s| !s.is_empty()) {
        state
            .store
            .get_niche(id)
            .ok_or_else(|| err_resp(StatusCode::NOT_FOUND, format!("Niche not found: {id}")))?
    } else if let Some(kw) = req.keyword.as_deref().filter(|s| !s.trim().is_empty()) {
        let idea = research::research_live_keyword(kw, req.product_type).await;
        let _ = state.store.upsert_niches(vec![idea.clone()]);
        idea
    } else {
        state
            .store
            .list_niches()
            .into_iter()
            .next()
            .ok_or_else(|| err_resp(StatusCode::BAD_REQUEST, "No niches available to generate."))?
    };

    let mut effective_niche = niche.clone();
    if let Some(pt) = req.product_type {
        effective_niche.product_type = pt;
    }

    let palette = req.palette.unwrap_or(PaletteId::WarmLinen);
    let brief = design::build_brief(&effective_niche, palette, req.custom_title.as_deref());

    let run_id = Uuid::new_v4().to_string()[..10].to_string();
    let bundle_slug = format!("{}-{}", brief.slug, &run_id[..6]);
    let assets = design::generate_bundle_assets(&brief, &state.config.output_dir, &bundle_slug)
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;

    let listing = seo::generate_listing_draft(&brief);
    let now = Utc::now();

    let run = StudioRun {
        run_id,
        status: RunStatus::PendingReview,
        niche: effective_niche,
        brief,
        assets,
        listing,
        bundle_slug,
        created_at: now,
        updated_at: now,
    };

    state
        .store
        .save_run(run.clone())
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;

    Ok(Json(run))
}

#[derive(Debug, Deserialize)]
struct UpdateListingRequest {
    title: String,
    description: String,
    tags: Vec<String>,
    price_usd: f64,
    include_ai_disclosure: bool,
}

async fn update_listing_handler(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
    Json(req): Json<UpdateListingRequest>,
) -> Result<Json<StudioRun>, (StatusCode, Json<ApiError>)> {
    let existing = state
        .store
        .get_run(&id)
        .ok_or_else(|| err_resp(StatusCode::NOT_FOUND, format!("Run not found: {id}")))?;

    let clean_tags: Vec<String> = req
        .tags
        .into_iter()
        .map(|t| t.trim().to_lowercase().chars().take(seo::MAX_ETSY_TAG_LEN).collect::<String>())
        .filter(|t| !t.is_empty())
        .take(seo::MAX_ETSY_TAGS)
        .collect();

    let updated_listing = ListingDraft {
        title: req.title.trim().chars().take(seo::MAX_ETSY_TITLE_LEN).collect(),
        description: req.description,
        tags: clean_tags,
        price_usd: (req.price_usd.max(0.20) * 100.0).round() / 100.0,
        state: existing.listing.state,
        include_ai_disclosure: req.include_ai_disclosure,
        etsy_listing_id: existing.listing.etsy_listing_id,
        etsy_draft_url: existing.listing.etsy_draft_url,
        canva_design_id: existing.listing.canva_design_id,
        canva_edit_url: existing.listing.canva_edit_url,
    };

    let updated = state
        .store
        .update_run_listing(&id, updated_listing, None)
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?
        .ok_or_else(|| err_resp(StatusCode::NOT_FOUND, format!("Run not found: {id}")))?;

    Ok(Json(updated))
}

#[derive(Debug, Deserialize)]
struct UpdateStatusRequest {
    status: RunStatus,
}

async fn update_status_handler(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
    Json(req): Json<UpdateStatusRequest>,
) -> Result<Json<StudioRun>, (StatusCode, Json<ApiError>)> {
    let updated = state
        .store
        .update_run_status(&id, req.status)
        .map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?
        .ok_or_else(|| err_resp(StatusCode::NOT_FOUND, format!("Run not found: {id}")))?;
    Ok(Json(updated))
}

#[derive(Debug, Deserialize)]
struct PushEtsyRequest {
    #[serde(default = "default_true")]
    dry_run: bool,
}

fn default_true() -> bool {
    true
}

async fn push_etsy_handler(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
    Json(req): Json<PushEtsyRequest>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    let run = state
        .store
        .get_run(&id)
        .ok_or_else(|| err_resp(StatusCode::NOT_FOUND, format!("Run not found: {id}")))?;

    let outcome = etsy::push_draft_listing(&state.config, &run, req.dry_run)
        .await
        .map_err(|e| err_resp(StatusCode::BAD_GATEWAY, e))?;

    if outcome.mode == "live" {
        let mut updated_listing = run.listing.clone();
        updated_listing.etsy_listing_id = outcome.listing_id.clone();
        updated_listing.etsy_draft_url = outcome.draft_url.clone();
        let _ = state
            .store
            .update_run_listing(&id, updated_listing, Some(RunStatus::DraftPushed));
    }

    Ok(Json(serde_json::json!({
        "outcome": outcome,
        "run": state.store.get_run(&id),
    })))
}

async fn create_canva_handler(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    let run = state
        .store
        .get_run(&id)
        .ok_or_else(|| err_resp(StatusCode::NOT_FOUND, format!("Run not found: {id}")))?;

    let outcome = canva::create_canva_design(&state.config, &run)
        .await
        .map_err(|e| err_resp(StatusCode::BAD_GATEWAY, e))?;

    if outcome.mode == "live" {
        let mut updated_listing = run.listing.clone();
        updated_listing.canva_design_id = outcome.design_id.clone();
        updated_listing.canva_edit_url = outcome.edit_url.clone();
        let _ = state.store.update_run_listing(&id, updated_listing, None);
    }

    Ok(Json(serde_json::json!({
        "outcome": outcome,
        "run": state.store.get_run(&id),
    })))
}

async fn etsy_auth_url_handler(State(state): State<Arc<AppState>>) -> Json<serde_json::Value> {
    let nonce = Uuid::new_v4().to_string()[..12].to_string();
    let url = etsy::build_oauth_authorize_url(&state.config, &nonce, "REPLACE_WITH_PKCE_CHALLENGE");
    Json(serde_json::json!({
        "authorize_url": url,
        "redirect_uri": state.config.etsy_redirect_uri,
        "configured": state.config.etsy_configured(),
    }))
}

#[derive(Debug, Deserialize)]
struct DesktopPathRequest {
    relative_path: String,
}

fn resolve_safe_output_path(root: &std::path::Path, rel: &str) -> Result<PathBuf, String> {
    if rel.contains("..") {
        return Err("Invalid path.".into());
    }
    let root_canon = root
        .canonicalize()
        .map_err(|e| format!("Output folder unavailable: {e}"))?;
    let target = root_canon.join(rel.trim_start_matches(['/', '\\']));
    let target_canon = target
        .canonicalize()
        .map_err(|e| format!("Target path not found: {e}"))?;
    if !target_canon.starts_with(&root_canon) {
        return Err("Path escapes output directory.".into());
    }
    Ok(target_canon)
}

fn spawn_os_open(path: &std::path::Path) -> Result<(), String> {
    #[cfg(target_os = "windows")]
    {
        // Strip extended-length verbatim prefix (\\?\) so Explorer and `start` handle it cleanly.
        let cleaned = path.to_string_lossy().trim_start_matches(r"\\?\").to_string();
        if path.is_dir() {
            Command::new("explorer.exe")
                .arg(&cleaned)
                .spawn()
                .map_err(|e| format!("Failed opening Explorer: {e}"))?;
        } else {
            Command::new("cmd")
                .args(["/C", "start", "", &cleaned])
                .spawn()
                .map_err(|e| format!("Failed opening file: {e}"))?;
        }
        return Ok(());
    }

    #[cfg(target_os = "macos")]
    {
        Command::new("open")
            .arg(path)
            .spawn()
            .map_err(|e| format!("Failed opening Finder: {e}"))?;
        return Ok(());
    }

    #[cfg(all(unix, not(target_os = "macos")))]
    {
        Command::new("xdg-open")
            .arg(path)
            .spawn()
            .map_err(|e| format!("Failed opening path: {e}"))?;
        Ok(())
    }
}

async fn open_folder_handler(
    State(state): State<Arc<AppState>>,
    Json(req): Json<DesktopPathRequest>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    let target = resolve_safe_output_path(&state.config.output_dir, &req.relative_path)
        .map_err(|e| err_resp(StatusCode::BAD_REQUEST, e))?;
    spawn_os_open(&target).map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;
    Ok(Json(serde_json::json!({ "opened": target.to_string_lossy() })))
}

async fn open_file_handler(
    State(state): State<Arc<AppState>>,
    Json(req): Json<DesktopPathRequest>,
) -> Result<Json<serde_json::Value>, (StatusCode, Json<ApiError>)> {
    let target = resolve_safe_output_path(&state.config.output_dir, &req.relative_path)
        .map_err(|e| err_resp(StatusCode::BAD_REQUEST, e))?;
    spawn_os_open(&target).map_err(|e| err_resp(StatusCode::INTERNAL_SERVER_ERROR, e))?;
    Ok(Json(serde_json::json!({ "opened": target.to_string_lossy() })))
}
