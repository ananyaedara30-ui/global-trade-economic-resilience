"""One-Command End-to-End Medallion Pipeline Runner (BST-CS4BD-08).

Runs the full reproducible DuckDB Medallion pipeline from a clean environment:
  1. Reference Lookup Tables (`data/reference/`)
  2. Bronze Ingestion (`data/bronze/` — local fallback OR MongoDB Atlas + Private Amazon S3)
  3. Silver + Quarantine Transformation (`data/silver/`, `data/quarantine/`)
  4. Gold Kimball Star Schema, KPI Marts, BI CSVs & Quality Report (`data/gold/`, `docs/`)
  5. (In `STORAGE_MODE=cloud` only) Exports Gold Parquet (plus Silver/Quarantine & Bronze manifest)
     back to Private Amazon S3 (`s3://<bucket>/gold/...`).

Usage:
    python -m src.pipeline.run
"""

from __future__ import annotations

import time

from src.pipeline.build_gold import main as build_gold
from src.pipeline.build_reference_tables import main as build_reference_tables
from src.pipeline.cloud_connectors import export_gold_and_layers_to_s3
from src.pipeline.ingest_bronze import main as ingest_bronze
from src.pipeline.transform_silver import main as transform_silver
from src.utils.config import load_config


def main() -> None:
    t0 = time.perf_counter()
    cfg = load_config()
    print("=" * 72)
    print(f"Starting End-to-End Medallion Pipeline (STORAGE_MODE={cfg.storage_mode})")
    print("=" * 72)

    build_reference_tables()
    ingest_bronze()
    transform_silver()
    build_gold()

    if cfg.storage_mode == "cloud":
        print(f"Exporting Silver, Quarantine & Gold Parquet back to Private S3 (s3://{cfg.aws_s3_bucket}/)...")
        counts = export_gold_and_layers_to_s3(cfg)
        print("  -> Private S3 export complete:", counts)

    elapsed = time.perf_counter() - t0
    print("=" * 72)
    print(f"END-TO-END PIPELINE SUCCEEDED in {elapsed:.2f} seconds!")
    print("=" * 72)


if __name__ == "__main__":
    main()
