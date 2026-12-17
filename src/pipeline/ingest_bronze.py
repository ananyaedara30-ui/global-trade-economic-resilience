"""Phase 2B: Bronze Layer Ingestion (Local Fallback OR MongoDB Atlas + Private Amazon S3).

Lands immutable raw datasets and reference lookup tables into `data/bronze/`
and writes an audit manifest `data/bronze/_bronze_manifest.json` with SHA-256
checksums and row counts.

Key guarantees:
- Original raw files in the project root are NEVER modified or deleted.
- Datasets are NOT merged or altered in Bronze (raw, faithful copy only).
- Defaults to `STORAGE_MODE=local` ($0 offline) unless `.env` sets `STORAGE_MODE=cloud`.
- In `STORAGE_MODE=cloud`: pulls BACI CSV & lookups from Private Amazon S3 Bronze
  (`s3://<bucket>/bronze/...`) and pulls World Bank WDI JSON from MongoDB Atlas.
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from src.pipeline.build_reference_tables import main as build_reference_tables
from src.pipeline.cloud_connectors import (
    download_file_from_s3,
    download_wdi_json_from_mongodb,
)
from src.utils.config import load_config


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest for byte-level immutability verification."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_csv_rows(path: Path) -> int:
    """Count data rows (excluding header) in a CSV file."""
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)  # skip header
        return sum(1 for _ in reader)


def count_json_records(path: Path) -> int:
    """Count top-level records in a JSON array file."""
    with path.open("r", encoding="utf-8") as f:
        return len(json.load(f))


def main() -> None:
    cfg = load_config()
    cfg.bronze_dir.mkdir(parents=True, exist_ok=True)

    # Ensure reference lookup tables exist before Bronze ingestion
    country_ref = cfg.reference_dir / "country_lookup_iso3.csv"
    hs2_ref = cfg.reference_dir / "hs2_product_lookup.csv"
    if not country_ref.exists() or not hs2_ref.exists():
        build_reference_tables()

    bronze_baci = cfg.bronze_dir / "baci_trade_raw.csv"
    bronze_wdi = cfg.bronze_dir / "world_bank_wdi_raw.json"
    bronze_country = cfg.bronze_dir / "country_lookup_iso3.csv"
    bronze_hs2 = cfg.bronze_dir / "hs2_product_lookup.csv"

    if cfg.storage_mode == "cloud":
        print(
            f"STORAGE_MODE=cloud -> Pulling BACI/lookups from Amazon S3 ({cfg.aws_s3_bucket}) "
            f"& WDI JSON from MongoDB Atlas ({cfg.mongodb_db_name}.{cfg.mongodb_wdi_collection})..."
        )
        download_file_from_s3(cfg, cfg.s3_bronze_baci_key, bronze_baci)
        download_file_from_s3(cfg, cfg.s3_bronze_country_lookup_key, bronze_country)
        download_file_from_s3(cfg, cfg.s3_bronze_hs2_lookup_key, bronze_hs2)
        download_wdi_json_from_mongodb(cfg, bronze_wdi)
        baci_source = f"s3://{cfg.aws_s3_bucket}/{cfg.s3_bronze_baci_key}"
        country_source = f"s3://{cfg.aws_s3_bucket}/{cfg.s3_bronze_country_lookup_key}"
        hs2_source = f"s3://{cfg.aws_s3_bucket}/{cfg.s3_bronze_hs2_lookup_key}"
        wdi_source = f"mongodb://{cfg.mongodb_db_name}/{cfg.mongodb_wdi_collection}"
    else:
        print("STORAGE_MODE=local -> Staging read-only copies into Bronze ($0 local mode)...")
        shutil.copy2(cfg.local_baci_csv, bronze_baci)
        shutil.copy2(cfg.local_wdi_json, bronze_wdi)
        shutil.copy2(country_ref, bronze_country)
        shutil.copy2(hs2_ref, bronze_hs2)
        baci_source = f"local://{cfg.local_baci_csv.name}"
        country_source = f"local://data/reference/{country_ref.name}"
        hs2_source = f"local://data/reference/{hs2_ref.name}"
        wdi_source = f"local://{cfg.local_wdi_json.name}"

    orig_baci_hash = sha256_file(cfg.local_baci_csv)
    orig_wdi_hash = sha256_file(cfg.local_wdi_json)
    bronze_baci_hash = sha256_file(bronze_baci)
    bronze_wdi_hash = sha256_file(bronze_wdi)

    if cfg.storage_mode == "local":
        assert bronze_baci_hash == orig_baci_hash, "Bronze BACI checksum mismatch!"
        assert bronze_wdi_hash == orig_wdi_hash, "Bronze WDI checksum mismatch!"

    manifest = {
        "ingested_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "storage_mode": cfg.storage_mode,
        "notes": "Raw immutable Bronze landing zone. No transformations or joins applied.",
        "assets": {
            "baci_trade_raw": {
                "path": "data/bronze/baci_trade_raw.csv",
                "source": baci_source,
                "rows": count_csv_rows(bronze_baci),
                "size_bytes": bronze_baci.stat().st_size,
                "sha256": bronze_baci_hash,
                "matches_original_sha256": bronze_baci_hash == orig_baci_hash,
            },
            "world_bank_wdi_raw": {
                "path": "data/bronze/world_bank_wdi_raw.json",
                "source": wdi_source,
                "rows": count_json_records(bronze_wdi),
                "size_bytes": bronze_wdi.stat().st_size,
                "sha256": bronze_wdi_hash,
                "matches_original_sha256": bronze_wdi_hash == orig_wdi_hash,
            },
            "country_lookup_iso3": {
                "path": "data/bronze/country_lookup_iso3.csv",
                "source": country_source,
                "rows": count_csv_rows(bronze_country),
                "size_bytes": bronze_country.stat().st_size,
                "sha256": sha256_file(bronze_country),
            },
            "hs2_product_lookup": {
                "path": "data/bronze/hs2_product_lookup.csv",
                "source": hs2_source,
                "rows": count_csv_rows(bronze_hs2),
                "size_bytes": bronze_hs2.stat().st_size,
                "sha256": sha256_file(bronze_hs2),
            },
        },
    }

    manifest_path = cfg.bronze_dir / "_bronze_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print("=" * 72)
    print(f"Phase 2B Bronze Ingestion Complete (mode={cfg.storage_mode})")
    print("=" * 72)
    for name, info in manifest["assets"].items():
        print(
            f"  {name:22s} | rows={info['rows']:>7,} | bytes={info['size_bytes']:>9,} | sha256={info['sha256'][:12]}"
        )
    print(f"Audit manifest written -> {manifest_path}")


if __name__ == "__main__":
    main()
