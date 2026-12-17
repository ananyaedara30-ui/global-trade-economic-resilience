# Live MongoDB Atlas Verification Report

**Student:** Ananya Edara (`BST-CS4BD-08`, SRH University)  
**Machine-Readable Evidence:** `docs/mongodb_verification_results.json`  
**Security Notice:** Zero passwords, connection strings, or credentials are recorded in this report.

---

## 1. Cluster & Namespace Configuration

| Parameter | Verified Value |
|---|---|
| **Cluster Name** | `AnanyaCluster` |
| **Tier & Cost** | **M0 Free Sandbox** (`$0/month`, 512 MB storage) |
| **Cloud Provider & Region** | **AWS — Frankfurt (`eu-central-1`)** |
| **Network Security** | Private IP Allow-List only (no `0.0.0.0/0` public access) |
| **Database** | `ananya_big_data_trade` |
| **Collection** | `world_bank_wdi_raw` |
| **Source File (Read-Only)** | `World_Bank_WDI_2020_2024.json` (SHA-256 `073708a796a8…`) |
| **Pipeline `STORAGE_MODE`** | Preserved as `local` until Amazon S3 is configured |

---

## 2. Live Verification Results (Executed via `src.pipeline.upload_and_verify_mongodb`)

| Check # | Verification Criterion | Measured Live Result | Status |
|---:|---|---|---|
| **1** | PyMongo TLS Connection Ping (`tlsCAFile=certifi.where()`) | `ok: 1.0` in **`889.0 ms`** | **PASS** |
| **2** | Unique Compound Index on `(country_iso3, year)` | Index **`country_iso3_1_year_1`** (`unique: true`) confirmed via `index_information()` | **PASS** |
| **3** | First Idempotent Upsert Upload (`UpdateOne(..., upsert=True)`) | **`1,085`** documents uploaded in **`4.65s`** | **PASS** |
| **4** | Coverage Validation (Economies & Years) | **`217`** distinct `country_iso3` economies · years **`[2020, 2021, 2022, 2023, 2024]`** | **PASS** |
| **5** | Exact Field-by-Field Value & Null Parity | **100% exact match** after round-trip download (excluding `_id`) vs. local JSON | **PASS** |
| **6** | Preserved Null Counts (Zero Silent Imputation) | `gdp_current_usd`: **52 nulls** · `gdp_per_capita_usd`: **52 nulls** · `internet_users_pct`: **176 nulls** · all other 5 fields: **0 nulls** | **PASS** |
| **7** | Second Upload Idempotency / Duplicate-Prevention Test | Count remained **exactly `1,085`** (**`0` duplicates created**, `3.87s`) | **PASS** |

---

## 3. Why MongoDB Fits the World Bank WDI Dataset (Days 5–6 Rationale)

1. **Native JSON Document Fit:** World Bank Indicators API v2 returns semi-structured JSON objects with nullable macroeconomic fields (`internet_users_pct` missing in 16.22% of records; `gdp_current_usd` missing in 4.79%). MongoDB stores these documents natively without requiring artificial defaults or silent imputation.
2. **Idempotent Ingestion Guarantee:** Enforcing a unique compound index on `(country_iso3, year)` combined with `UpdateOne(..., upsert=True)` makes re-runs safe — proven live by our second upload creating `0` duplicate documents.
3. **EU Cloud Footprint (`eu-central-1` + `eu-north-1`):** Deploying `AnanyaCluster` on **AWS Frankfurt (`eu-central-1`)** alongside our Private Amazon S3 bucket (`ananya-global-trade-portfolio-2026`) in **AWS Stockholm (`eu-north-1`)** keeps all cloud artifacts within EU AWS regions on $0 Free Tier / Free Plan allocations.

---

## 4. Re-Run Verification Command (Anytime)

```bash
cd ~/Downloads/Ananya_Big_Data_Project
source .venv/bin/activate
python -m src.pipeline.upload_and_verify_mongodb
```
