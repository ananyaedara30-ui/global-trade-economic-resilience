# ADR-0004: Replace Azure Blob Storage with Private Amazon S3 While Keeping Mandatory MongoDB Atlas

## Status
Accepted (2026-12-16) — Amends [ADR-0001](0001-polyglot-cloud-and-engine-architecture.md)

## Context
Upon reviewing page 9 of the professor's official **BST-CS4BD-08** project guide:
1. **MongoDB is mandatory** as the NoSQL document store for semi-structured JSON data (the guide explicitly references a **MongoDB cluster** alongside an **AWS S3 bucket**).
2. Any cloud object storage provider is allowed for the raw Bronze archive and Gold Parquet export, and **Amazon S3** matches the professor's reference architecture directly.

We briefly considered replacing MongoDB with Amazon DynamoDB, then immediately verified against the professor's guide and cancelled the DynamoDB migration so every mandatory assessment requirement is satisfied 100%.

## Options Considered
1. **Keep Azure Blob Storage + MongoDB Atlas:** Meets rules, but deviates from the professor's AWS S3 + MongoDB cluster example and requires Azure Student/Free setup.
2. **Use DynamoDB + Amazon S3:** Single cloud, but violates the mandatory MongoDB requirement in the project guide.
3. **Private Amazon S3 (`boto3` + AWS CLI Named Profile) + Mandatory MongoDB Atlas (Free M0 Tier, `pymongo`):** Matches page 9 of the project guide verbatim while preserving 100% of our local DuckDB Medallion pipeline, Gold Star Schema, Executive HTML Dashboard, Power BI CSV exports, Day 7 ML clustering, and Colab PySpark notebook.

## Decision
We adopt **Option 3**:
- **Keep MongoDB Atlas (Free M0 Sandbox, 512 MB, \$0/month)** for `World_Bank_WDI_2020_2024.json` (1,085 documents), enforced with a unique compound index on `(country_iso3, year)` and idempotent bulk upserts (`UpdateOne(..., upsert=True)`) to prevent duplicates.
- **Replace ONLY Azure Blob Storage → Private Amazon S3** (`ananya-global-trade-portfolio-2026`, AWS `eu-north-1`, `Block All Public Access = ON`, `ServerSideEncryption = AES256`, Free Plan) using **`boto3`** and temporary browser-based AWS CLI named profile `ananya-trade-portfolio` (with Python bucket/prefix guardrails in `src/pipeline/verify_s3_sync.py` and target S3-only least-privilege IAM policy documented in `docs/iam_least_privilege_policy.json`):
  - **S3 Bronze (`bronze/`):** Archives **all** original raw sources (`CEPII_BACI_Trade_2020_2024.csv`, `World_Bank_WDI_2020_2024.json`) plus harmonized reference lookups (`country_lookup_iso3.csv`, `hs2_product_lookup.csv`) and `_bronze_manifest.json` (`5` objects, live verified).
  - **S3 Silver / Quarantine / Gold (`silver/`, `quarantine/`, `gold/`):** Exports cleaned Silver (`3`), Quarantine (`2`), and **Gold Parquet/CSV** (`28`) tables (Star Schema, KPI Marts, Hive `year=YYYY` partitions, ML clusters, BI CSVs) back to private S3 (`38` total objects / `14.75 MB`, `38/38` `AES256`, `8/8` round-trip SHA-256 verified in `docs/s3_verification_results.json`).
- **Preserve `STORAGE_MODE=local` fallback** as the default \$0 offline execution mode.

## Consequences
- **Positive:** 100% alignment with the professor's project guide (mandatory MongoDB + AWS S3 bucket); zero Azure dependency; strong S3-only least-privilege IAM security; zero paid cloud spend; zero disruption to DuckDB, BI, or ML layers.
- **Negative / Risks:** Requires managing one MongoDB Atlas M0 URI (in gitignored `.env`) and one AWS CLI profile (`~/.aws/credentials`). Mitigated by clear step-by-step setup documentation (`docs/cloud_setup_guide.md`) and automated `pytest` security & parity tests.
