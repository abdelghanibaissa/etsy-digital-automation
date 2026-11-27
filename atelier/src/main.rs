#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod canva;
mod config;
mod design;
mod etsy;
mod http_client;
mod models;
mod research;
mod seo;
mod server;
mod store;

use std::fs;
use std::net::SocketAddr;
use std::sync::Arc;

use tao::dpi::LogicalSize;
use tao::event::{Event, WindowEvent};
use tao::event_loop::{ControlFlow, EventLoop};
use tao::window::WindowBuilder;
use tracing::info;
use tracing_subscriber::EnvFilter;
use wry::WebViewBuilder;

use crate::config::AppConfig;
use crate::server::AppState;
use crate::store::AtelierStore;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt()
        .with_env_filter(EnvFilter::try_from_default_env().unwrap_or_else(|_| "info".into()))
        .init();

    let headless = std::env::args().any(|a| a == "--headless")
        || std::env::var("ATELIER_HEADLESS").as_deref() == Ok("1");

    let config = AppConfig::load();
    fs::create_dir_all(&config.output_dir)?;
    fs::create_dir_all(&config.data_dir)?;

    let store = AtelierStore::open(config.data_dir.clone())?;
    if store.list_niches().is_empty() {
        let _ = store.upsert_niches(research::curated_seed_niches());
    }

    let bind_addr: SocketAddr = if headless {
        format!("{}:{}", config.host, config.port).parse()?
    } else {
        // Ephemeral localhost port for the embedded desktop engine avoids port conflicts.
        SocketAddr::from(([127, 0, 0, 1], 0))
    };

    let state = Arc::new(AppState { config, store });
    let app = server::build_router(state);

    // Start the Tokio runtime + embedded Axum API engine on a dedicated background thread.
    let (addr_tx, addr_rx) = std::sync::mpsc::channel::<Result<SocketAddr, String>>();
    let server_thread = std::thread::spawn(move || {
        let rt = match tokio::runtime::Builder::new_multi_thread()
            .enable_all()
            .build()
        {
            Ok(rt) => rt,
            Err(e) => {
                let _ = addr_tx.send(Err(format!("Tokio runtime failed: {e}")));
                return;
            }
        };

        rt.block_on(async move {
            let listener = match tokio::net::TcpListener::bind(bind_addr).await {
                Ok(l) => l,
                Err(e) => {
                    let _ = addr_tx.send(Err(format!("Failed to bind {bind_addr}: {e}")));
                    return;
                }
            };
            let local_addr = match listener.local_addr() {
                Ok(a) => a,
                Err(e) => {
                    let _ = addr_tx.send(Err(format!("Failed reading local_addr: {e}")));
                    return;
                }
            };
            let _ = addr_tx.send(Ok(local_addr));
            if let Err(e) = axum::serve(listener, app).await {
                tracing::error!("Embedded server error: {e}");
            }
        });
    });

    let actual_addr = addr_rx
        .recv()
        .map_err(|_| "Embedded server failed to report address")??;
    let app_url = format!("http://{actual_addr}");
    info!("Atelier desktop engine ready at {app_url}");

    if headless {
        println!("\n  Atelier — Etsy Digital Press (headless mode)");
        println!("  Open {app_url} in your browser\n");
        let _ = server_thread.join();
        return Ok(());
    }

    // Launch native OS desktop window with embedded Edge WebView2 (Windows) / WebKit (macOS/Linux).
    let event_loop = EventLoop::new();
    let window = WindowBuilder::new()
        .with_title("Atelier — Etsy Digital Press")
        .with_inner_size(LogicalSize::new(1380.0, 880.0))
        .with_min_inner_size(LogicalSize::new(980.0, 660.0))
        .build(&event_loop)?;

    let webview = WebViewBuilder::new()
        .with_url(&app_url)
        .build(&window)?;

    event_loop.run(move |event, _, control_flow| {
        let _ = &webview;
        *control_flow = ControlFlow::Wait;

        if let Event::WindowEvent {
            event: WindowEvent::CloseRequested,
            ..
        } = event
        {
            *control_flow = ControlFlow::Exit;
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::models::{PaletteId, ProductType};

    #[test]
    fn curated_niches_score_and_sort_cleanly() {
        let niches = research::curated_seed_niches();
        assert!(niches.len() >= 5);
        for n in &niches {
            assert!(n.opportunity_score > 0.0 && n.opportunity_score <= 10.0);
        }
    }

    #[test]
    fn csv_import_parses_erank_style_columns() {
        let sample = "Keyword,Average Searches,Competition,Average Price,Category\n\
                      minimalist habit tracker pdf,14200,7400,$6.50,planner\n\
                      freelance invoice workbook,9800,4200,14.99,spreadsheet\n";
        let imported = research::import_niche_csv(sample).expect("csv parse");
        assert_eq!(imported.len(), 2);
        assert_eq!(imported[0].product_type, ProductType::PrintablePlanner);
        assert_eq!(imported[1].product_type, ProductType::Spreadsheet);
    }

    #[test]
    fn pdf_xlsx_and_seo_generators_meet_specs() {
        let niches = research::curated_seed_niches();
        let sheet_niche = niches
            .iter()
            .find(|n| n.product_type == ProductType::Spreadsheet)
            .expect("spreadsheet niche");
        let brief = design::build_brief(sheet_niche, PaletteId::ForestSage, None);

        let pdf_bytes = design::pdf::render_product_pdf(&brief, design::pdf::PageSize::UsLetter);
        assert!(pdf_bytes.starts_with(b"%PDF-1.4"));
        assert!(String::from_utf8_lossy(&pdf_bytes).contains("%%EOF"));

        let xlsx_bytes = design::xlsx::build_spreadsheet_workbook(&brief).expect("xlsx build");
        assert!(xlsx_bytes.starts_with(b"PK\x03\x04"));

        let listing = seo::generate_listing_draft(&brief);
        assert!(listing.title.chars().count() <= seo::MAX_ETSY_TITLE_LEN);
        assert_eq!(listing.tags.len(), seo::MAX_ETSY_TAGS);
        assert!(listing.tags.iter().all(|t| t.chars().count() <= seo::MAX_ETSY_TAG_LEN));
    }
}
