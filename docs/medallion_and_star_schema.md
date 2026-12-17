# Medallion Pipeline & Kimball Star Schema Engineering Specification

**Student:** Ananya Edara (`BST-CS4BD-08`, SRH University)  
**Diagrams:** `miro/01_end_to_end_architecture.svg`, `miro/02_gold_star_schema_er.svg`, `miro/03_data_lineage_flow.svg`

---

## 1. Medallion Layer Responsibilities (`src/pipeline/`)

| Layer | Script | Input → Output | Key Engineering Controls |
|---|---|---|---|
| **Reference** | `build_reference_tables.py` | Distinct codes → `data/reference/*.csv` | Builds 235-row ISO-3 country lookup (resolves 40 name conflicts, tags 7 regions + `S19` Taiwan) & 96-row WCO HS2 lookup without merging facts. |
| **Bronze** | `ingest_bronze.py` | Local or S3 + MongoDB Atlas → `data/bronze/` | Immutable raw landing zone; byte-level SHA-256 verification against originals recorded in `_bronze_manifest.json`. |
| **Silver + Quarantine** | `transform_silver.py` | Bronze → `data/silver/*.parquet` + `data/quarantine/*.parquet` | Explicit CSV quoting (`quote='"'` fixing line 41,425), `hs2` as `VARCHAR`, `×1,000` USD unit conversion, deduplication, 16 hard rules (`failed_rules[]`), soft null/unmatched flags (`S19` preserved via `LEFT JOIN`). |
| **Gold** | `build_gold.py` | Silver → `data/gold/*.parquet` + `fact_trade_partitioned/year=YYYY/` + `bi_csv/` | 5-table Kimball Star Schema + 3 `SUM/SUM` KPI Marts + automated `$0.00` Silver ↔ Gold reconciliation + `docs/data_quality_report.md`. |
| **Orchestrator** | `run.py` | Full end-to-end (`0.72s`) | Idempotent one-command execution (`python -m src.pipeline.run`); optionally exports Gold Parquet back to private Amazon S3 when `STORAGE_MODE=cloud`. |

---

## 2. Kimball 4-Step Dimensional Design (Kimball & Ross, 2013)

1. **Business Process:** Annual national merchandise customs trade (`CEPII BACI`) paired with national macroeconomic & digital capacity (`World Bank WDI`).
2. **Declared Grains (Separate Facts Prevent GDP Fan-Out!):**
   - `fact_trade_country_hs2_year`: **1 row per `(country_sk, year_sk, product_sk)`** (`106,400` rows).
   - `fact_country_macro_year`: **1 row per `(country_sk, year_sk)`** (`1,085` rows).
   - *Why separate?* Putting GDP directly onto the 96-chapter trade fact table would replicate every country's annual GDP up to 96 times, causing `SUM(gdp)` to overstate world GDP by ~96×! Automated test `test_no_gdp_duplication_across_hs2_rows` enforces exact `$110.5T` 2024 GDP parity.
3. **Conformed Dimensions & SCD Choices:**
   - `dim_country` (235 rows): `standard_country_name` uses **SCD Type 1** (overwrite naming conflicts cleanly); `income_tier` & `digital_tier` preserve annual history in `fact_country_macro_year` (SCD Type 2 / periodic snapshot semantics) plus latest state in `dim_country`.
   - `dim_product_hs2` (96 rows) & `dim_year` (5 rows).
4. **Facts & Additivity:**
   - Additive: `export_value_usd`, `import_value_usd`, `total_trade_usd`, `trade_balance_usd`, flow counts.
   - Semi-additive: `gdp_current_usd`, `population` (sum across countries for a single year; never across years).
   - Non-additive: `trade_openness_pct`, `export_import_ratio`, `gdp_per_capita_usd`, `export_hhi`, `yoy_export_growth_pct` — always computed from summed Gold numerators and denominators (`SUM / SUM`).

---

## 3. Parquet Layout & Measured Scan Reduction (Day 2 Part 4)

- **Format & Codec:** Apache Parquet + **ZSTD** compression, sorted by `(year, country_sk, product_sk)`.
- **Partitioning:** Hive-partitioned by `year` (`fact_trade_partitioned/year=2020/` … `year=2024/`), producing 5 balanced ~0.47 MB files (zero small-file problem).
- **Measured Result:** Raw CSV (`5.485 MB`) → Gold Parquet (`2.315 MB`, **2.37× smaller**) → Single-year partition (`0.470 MB`, **11.67× less data scanned** before column projection).
