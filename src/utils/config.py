"""Secure environment and path configuration (MongoDB Atlas + Private Amazon S3).

Reads optional cloud settings from `.env` (never committed to Git) and defaults
to `STORAGE_MODE=local` so all scripts run safely offline at $0 cost.
Amazon S3 authenticates strictly via AWS CLI named profiles (`~/.aws/credentials`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Project root is two levels above src/utils/config.py
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load `.env` if present (silently ignored when absent)
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class ProjectConfig:
    """Immutable configuration object for local paths, MongoDB Atlas, and Amazon S3."""

    project_root: Path
    storage_mode: str

    # Preserved read-only raw dataset paths
    local_baci_csv: Path
    local_wdi_json: Path

    # Medallion directories
    bronze_dir: Path
    silver_dir: Path
    gold_dir: Path
    quarantine_dir: Path
    reference_dir: Path
    docs_dir: Path

    # Mandatory MongoDB Atlas (Free M0 Tier) for World Bank WDI JSON
    mongodb_uri: str | None
    mongodb_db_name: str
    mongodb_wdi_collection: str

    # Private Amazon S3 (via AWS CLI named profile — NO AWS secret keys here!)
    aws_profile: str
    aws_region: str
    aws_s3_bucket: str
    aws_s3_prefix_bronze: str
    aws_s3_prefix_silver: str
    aws_s3_prefix_quarantine: str
    aws_s3_prefix_gold: str

    def is_mongodb_configured(self) -> bool:
        """Return True if a real (non-placeholder) MongoDB Atlas URI is present."""
        if not self.mongodb_uri:
            return False
        placeholders = ("<username>", "<password>", "<db_password>", "<cluster-url>")
        return not any(p in self.mongodb_uri for p in placeholders)

    def is_s3_configured(self) -> bool:
        """Return True if a real (non-placeholder) Amazon S3 bucket name is set."""
        return bool(self.aws_s3_bucket and "<your-unique-suffix>" not in self.aws_s3_bucket)

    @property
    def s3_bronze_baci_key(self) -> str:
        return f"{self.aws_s3_prefix_bronze}/CEPII_BACI_Trade_2020_2024.csv"

    @property
    def s3_bronze_wdi_key(self) -> str:
        return f"{self.aws_s3_prefix_bronze}/World_Bank_WDI_2020_2024.json"

    @property
    def s3_bronze_country_lookup_key(self) -> str:
        return f"{self.aws_s3_prefix_bronze}/country_lookup_iso3.csv"

    @property
    def s3_bronze_hs2_lookup_key(self) -> str:
        return f"{self.aws_s3_prefix_bronze}/hs2_product_lookup.csv"

    def safe_summary(self) -> dict[str, str | bool]:
        """Return a credential-free summary safe to print in logs or reports."""
        return {
            "storage_mode": self.storage_mode,
            "local_baci_exists": self.local_baci_csv.exists(),
            "local_wdi_exists": self.local_wdi_json.exists(),
            "mongodb_configured": self.is_mongodb_configured(),
            "mongodb_db_name": self.mongodb_db_name,
            "mongodb_wdi_collection": self.mongodb_wdi_collection,
            "aws_profile": self.aws_profile,
            "aws_region": self.aws_region,
            "aws_s3_configured": self.is_s3_configured(),
            "aws_s3_bucket": self.aws_s3_bucket if self.is_s3_configured() else "<not-set>",
        }


def load_config() -> ProjectConfig:
    """Load configuration from environment variables with safe local defaults."""
    raw_mode = os.getenv("STORAGE_MODE", "local").strip().lower()
    storage_mode = "cloud" if raw_mode == "aws" else raw_mode
    if storage_mode not in {"local", "cloud"}:
        raise ValueError(f"STORAGE_MODE must be 'local' or 'cloud', got: {raw_mode!r}")

    baci_rel = os.getenv("LOCAL_BACI_CSV_PATH", "CEPII_BACI_Trade_2020_2024.csv")
    wdi_rel = os.getenv("LOCAL_WDI_JSON_PATH", "World_Bank_WDI_2020_2024.json")

    return ProjectConfig(
        project_root=PROJECT_ROOT,
        storage_mode=storage_mode,
        local_baci_csv=(PROJECT_ROOT / baci_rel).resolve(),
        local_wdi_json=(PROJECT_ROOT / wdi_rel).resolve(),
        bronze_dir=PROJECT_ROOT / "data" / "bronze",
        silver_dir=PROJECT_ROOT / "data" / "silver",
        gold_dir=PROJECT_ROOT / "data" / "gold",
        quarantine_dir=PROJECT_ROOT / "data" / "quarantine",
        reference_dir=PROJECT_ROOT / "data" / "reference",
        docs_dir=PROJECT_ROOT / "docs",
        mongodb_uri=os.getenv("MONGODB_URI"),
        mongodb_db_name=os.getenv("MONGODB_DB_NAME", "ananya_big_data_trade"),
        mongodb_wdi_collection=os.getenv("MONGODB_WDI_COLLECTION", "world_bank_wdi_raw"),
        aws_profile=os.getenv("AWS_PROFILE", "ananya-trade-portfolio").strip(),
        aws_region=os.getenv("AWS_REGION", "eu-north-1").strip(),
        aws_s3_bucket=os.getenv(
            "AWS_S3_BUCKET", "ananya-global-trade-portfolio-2026"
        ).strip(),
        aws_s3_prefix_bronze=os.getenv("AWS_S3_PREFIX_BRONZE", "bronze").strip("/"),
        aws_s3_prefix_silver=os.getenv("AWS_S3_PREFIX_SILVER", "silver").strip("/"),
        aws_s3_prefix_quarantine=os.getenv("AWS_S3_PREFIX_QUARANTINE", "quarantine").strip("/"),
        aws_s3_prefix_gold=os.getenv("AWS_S3_PREFIX_GOLD", "gold").strip("/"),
    )
