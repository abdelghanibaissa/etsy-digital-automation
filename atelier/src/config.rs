use std::env;
use std::path::{Path, PathBuf};

#[derive(Debug, Clone)]
#[allow(dead_code)]
pub struct AppConfig {
    pub host: String,
    pub port: u16,
    pub root_dir: PathBuf,
    pub output_dir: PathBuf,
    pub data_dir: PathBuf,
    pub web_dir: PathBuf,
    pub gemini_api_key: String,
    pub openai_api_key: String,
    pub canva_access_token: String,
    pub etsy_api_key: String,
    pub etsy_shop_id: String,
    pub etsy_access_token: String,
    pub etsy_redirect_uri: String,
}

impl AppConfig {
    pub fn load() -> Self {
        let cwd = env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
        let _ = dotenvy::from_path(cwd.join(".env"));
        if let Some(parent) = cwd.parent() {
            let _ = dotenvy::from_path(parent.join(".env"));
        }

        let root_dir = cwd.clone();
        let output_dir = env::var("OUTPUT_DIR")
            .map(PathBuf::from)
            .unwrap_or_else(|_| root_dir.join("output"));
        let data_dir = env::var("DATA_DIR")
            .map(PathBuf::from)
            .unwrap_or_else(|_| root_dir.join("data"));
        let web_dir = resolve_web_dir(&root_dir);

        Self {
            host: env::var("ATELIER_HOST").unwrap_or_else(|_| "127.0.0.1".to_string()),
            port: env::var("ATELIER_PORT")
                .ok()
                .and_then(|v| v.parse().ok())
                .unwrap_or(3456),
            root_dir,
            output_dir,
            data_dir,
            web_dir,
            gemini_api_key: env::var("GEMINI_API_KEY").unwrap_or_default(),
            openai_api_key: env::var("OPENAI_API_KEY").unwrap_or_default(),
            canva_access_token: env::var("CANVA_ACCESS_TOKEN").unwrap_or_default(),
            etsy_api_key: env::var("ETSY_API_KEY").unwrap_or_default(),
            etsy_shop_id: env::var("ETSY_SHOP_ID").unwrap_or_default(),
            etsy_access_token: env::var("ETSY_ACCESS_TOKEN").unwrap_or_default(),
            etsy_redirect_uri: env::var("ETSY_REDIRECT_URI")
                .unwrap_or_else(|_| "http://127.0.0.1:3456/api/etsy/callback".to_string()),
        }
    }

    pub fn etsy_configured(&self) -> bool {
        !self.etsy_api_key.is_empty()
            && !self.etsy_shop_id.is_empty()
            && !self.etsy_access_token.is_empty()
    }

    pub fn canva_configured(&self) -> bool {
        !self.canva_access_token.is_empty()
    }
}

fn resolve_web_dir(root: &Path) -> PathBuf {
    let direct = root.join("web");
    if direct.exists() {
        return direct;
    }
    let nested = root.join("atelier").join("web");
    if nested.exists() {
        return nested;
    }
    direct
}
