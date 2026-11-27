"""Application configuration loaded from environment variables and .env files."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(env_path: Path) -> None:
    """Load simple KEY=VALUE pairs from a .env file without requiring third-party deps."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    app_env: str
    output_dir: Path
    db_path: Path
    gemini_api_key: str
    openai_api_key: str
    canva_client_id: str
    canva_client_secret: str
    canva_access_token: str
    etsy_api_key: str
    etsy_shop_id: str
    etsy_access_token: str
    etsy_default_listing_state: str = "draft"

    @classmethod
    def load(cls, project_root: Path | None = None) -> "Settings":
        root = project_root or Path.cwd()
        _load_dotenv(root / ".env")

        output_dir = Path(os.getenv("OUTPUT_DIR", str(root / "output"))).expanduser()
        db_path = Path(os.getenv("DB_PATH", str(root / "data" / "pipeline.db"))).expanduser()

        return cls(
            app_env=os.getenv("APP_ENV", "development"),
            output_dir=output_dir,
            db_path=db_path,
            gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            canva_client_id=os.getenv("CANVA_CLIENT_ID", ""),
            canva_client_secret=os.getenv("CANVA_CLIENT_SECRET", ""),
            canva_access_token=os.getenv("CANVA_ACCESS_TOKEN", ""),
            etsy_api_key=os.getenv("ETSY_API_KEY", ""),
            etsy_shop_id=os.getenv("ETSY_SHOP_ID", ""),
            etsy_access_token=os.getenv("ETSY_ACCESS_TOKEN", ""),
            etsy_default_listing_state=os.getenv("ETSY_DEFAULT_LISTING_STATE", "draft"),
        )
