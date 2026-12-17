# Live Cloud Setup Guide (MongoDB Atlas Free M0 + Private Amazon S3 Free Tier)

This project works **100% offline at \$0** using the default `STORAGE_MODE=local`.  
Follow these **strictly Free-Tier eligible (\$0)** steps to connect your live **MongoDB Atlas** cluster and **Private Amazon S3** bucket (matching page 9 of your project guide).

---

## Free-Tier Resource Eligibility Summary

| Service | What We Store | Free Allowance | Our Usage |
|---|---|---|---|
| **MongoDB Atlas (M0 Sandbox)** | World Bank WDI JSON (`world_bank_wdi_raw`, unique index on `country_iso3, year`) | **Forever Free:** 512 MB storage, shared cluster | ~0.4 MB, 1,085 documents |
| **Private Amazon S3** | Raw archive in `bronze/` (BACI CSV + WDI JSON + lookups) + Silver/Quarantine + **Gold Parquet** export in `gold/` | **AWS Free Tier:** 5 GB Standard storage, 20,000 GET / 2,000 PUT per month | ~12 MB total, ~45 PUTs |
| **AWS IAM & Budgets** | 1 S3-only Least-Privilege IAM User + 1 Zero-Spend Budget Alert | **Always Free** | 1 IAM user, 1 alert |

---

## Step-by-Step Setup Overview

### Part A — MongoDB Atlas (Free M0 Tier) — LIVE & VERIFIED
1. **Cluster Deployed:** `AnanyaCluster` (`M0 Free`, AWS `eu-central-1` Frankfurt, IP allow-listed, private access only).
2. **Live Verification Results (`docs/mongodb_verification_results.json`, 2026-12-16 UTC):**
   - Connection ping via PyMongo (`tlsCAFile=certifi.where()`): **OK (`889.0 ms`)**
   - Target namespace: `ananya_big_data_trade.world_bank_wdi_raw`
   - Unique compound index confirmed: **`country_iso3_1_year_1`** (`unique: true`)
   - First upload: **1,085 documents** covering **217 economies** and years **`[2020, 2021, 2022, 2023, 2024]`** (`4.65s`)
   - Exact field & null parity vs. local JSON: **100% MATCH** (`52` GDP nulls, `52` GDP/capita nulls, `176` internet nulls preserved)
   - Second upload (duplicate-prevention proof): **PASS — stayed exactly `1,085` docs (`0` duplicates created, `3.87s`)**
   - `STORAGE_MODE` kept as **`local`** until Amazon S3 (Part B) is configured.

### Part B — Private Amazon S3 (`ananya-global-trade-portfolio-2026`, `eu-north-1`) — LIVE & VERIFIED
4. **Live Bucket & Security Settings (Verified Read-Only via Boto3):**
   - **Bucket:** `ananya-global-trade-portfolio-2026` · **Region:** **`eu-north-1` (Europe — Stockholm)** · **Plan:** AWS Free Plan
   - **Block All Public Access:** **ALL 4 flags `True`** (`BlockPublicAcls`, `IgnorePublicAcls`, `BlockPublicPolicy`, `RestrictPublicBuckets`)
   - **Default Encryption:** **SSE-S3 (`AES256`)**
   - **Authentication:** AWS CLI `2.44.2` temporary browser-based login profile (`ananya-trade-portfolio`) supported in Python via `boto3 1.45.2` + `botocore[crt]` (`awscrt 0.38.0`) — **zero permanent access keys created**.
5. **Live S3 Sync & SHA-256 Verification Results (`docs/s3_verification_results.json`, 2026-12-17 UTC):**
   - **38 / 38 objects (`14.75 MB`)** uploaded strictly under approved prefixes: `bronze/` (5), `silver/` (3), `quarantine/` (2), `gold/` (28) in **`15.3s`**
   - **`38 / 38`** objects verified `ServerSideEncryption = AES256` and 64-char `sha256` metadata via live `head_object`
   - **`8 / 8`** round-trip S3 download SHA-256 parity checks passed (raw BACI CSV, raw WDI JSON, country/HS2 lookups, Silver BACI Parquet, Gold Fact/Mart/ML Parquets)
6. **Honest IAM Disclosure & Production Hardening Target:**
   - The current AWS CLI temporary browser login assumes **`AccountFullAccessRole`** (full account permissions). **IAM-level least privilege is NOT yet enforced at the AWS IAM layer**; safety during sync was enforced via Python preflight checks (`verify_bucket_security_readonly`) and hard prefix allow-listing (`ALLOWED_S3_PREFIXES`).
   - For production hardening without permanent keys, attach the prepared S3-only policy in `docs/iam_least_privilege_policy.json` to a dedicated scoped IAM role/user limited strictly to `arn:aws:s3:::ananya-global-trade-portfolio-2026` and its 4 Medallion prefixes.

### Part C — Configure `.env`, Seed Cloud & Run End-to-End in Cloud Mode
8. Copy `.env.example` → `.env` and fill in your MongoDB URI and S3 bucket name (**never put AWS access keys in `.env`!**):
   ```bash
   cp .env.example .env
   ```
9. Seed MongoDB Atlas + archive ALL raw sources in S3 Bronze + export Gold Parquet to S3:
   ```bash
   source .venv/bin/activate
   python -m src.pipeline.seed_cloud
   ```
10. Switch `STORAGE_MODE=cloud` in `.env` and run the full pipeline end-to-end:
    ```bash
    python -m src.pipeline.run
    ```
    - Pulls BACI CSV + lookups from `s3://<bucket>/bronze/` and WDI JSON from `mongodb://...`
    - Runs DuckDB Silver/Quarantine & Gold Star Schema locally
    - Exports Gold Parquet (and Silver/Quarantine) back to `s3://<bucket>/gold/`!
