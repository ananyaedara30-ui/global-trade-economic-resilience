"""Cloud Seeding Script: MongoDB Atlas (Free M0) + Private Amazon S3 (AWS Free Tier).

Run ONLY after configuring your MongoDB Atlas URI in `.env` and your AWS CLI
named profile (`aws configure --profile ananya-trade-portfolio`):
1. Uploads World Bank WDI JSON (1,085 records) -> MongoDB Atlas (`world_bank_wdi_raw`)
   with unique index `(country_iso3, year)` preventing duplicates.
2. Archives ALL original raw sources (BACI CSV + WDI JSON) and lookup CSVs
   into Private Amazon S3 Bronze (`s3://<bucket>/bronze/...`, SSE-S3 AES-256).
3. Exports existing Gold Parquet (and Silver/Quarantine) files back to Private S3.

Original local datasets remain strictly read-only.
"""

from __future__ import annotations

from src.pipeline.build_reference_tables import main as build_reference_tables
from src.pipeline.cloud_connectors import (
    archive_raw_sources_to_s3_bronze,
    export_gold_and_layers_to_s3,
    upload_wdi_json_to_mongodb,
)
from src.utils.config import load_config


def main() -> None:
    cfg = load_config()
    if not (cfg.reference_dir / "country_lookup_iso3.csv").exists():
        build_reference_tables()

    print("=" * 72)
    print(f"Seeding MongoDB Atlas + Private Amazon S3 (profile={cfg.aws_profile}, region={cfg.aws_region})")
    print("=" * 72)

    print("1. Upserting World Bank WDI JSON into MongoDB Atlas...")
    mdb_stats = upload_wdi_json_to_mongodb(cfg, cfg.local_wdi_json)
    print(
        f"   -> MongoDB Atlas OK: {mdb_stats['stored_documents']:,} documents in "
        f"'{cfg.mongodb_db_name}.{cfg.mongodb_wdi_collection}' "
        f"(duplicates prevented: {mdb_stats['duplicates_prevented']})"
    )

    print(f"2. Archiving ALL original raw sources + lookups to S3 Bronze (s3://{cfg.aws_s3_bucket}/bronze/)...")
    bronze_keys = archive_raw_sources_to_s3_bronze(cfg)
    for k in bronze_keys:
        print(f"   -> Uploaded (AES-256): s3://{cfg.aws_s3_bucket}/{k}")

    print(f"3. Exporting Silver, Quarantine & Gold Parquet to Private S3 (s3://{cfg.aws_s3_bucket}/)...")
    layer_counts = export_gold_and_layers_to_s3(cfg)
    for layer, cnt in layer_counts.items():
        print(f"   -> s3://{cfg.aws_s3_bucket}/{layer}/ : {cnt} file(s) synced (AES-256)")

    print("=" * 72)
    print("Cloud seeding complete! Set `STORAGE_MODE=cloud` in `.env` to run end-to-end via S3 + MongoDB.")
    print("=" * 72)


if __name__ == "__main__":
    main()
