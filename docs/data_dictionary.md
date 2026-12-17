# Complete Data Dictionary (Bronze, Silver, Quarantine, Gold & ML)

**Student:** Ananya Edara (`BST-CS4BD-08`, SRH University)  
**Project:** Global Merchandise Trade & Economic Resilience (2020–2024)

---

## 1. Bronze Layer (`data/bronze/` & `s3://<bucket>/bronze/`) — Immutable Raw Sources

### `baci_trade_raw.csv` (106,400 rows · Grain: `country_iso3 × year × hs2_product_chapter`)
| Column | Type | Unit / Format | Nullable | Description |
|---|---|---|---|---|
| `country_iso3` | `VARCHAR` | ISO 3166-1 alpha-3 (+ `S19`) | No | Reporting country/territory code (226 distinct) |
| `year` | `BIGINT` | `2020–2024` | No | Trade reference year |
| `baci_country_code` | `BIGINT` | UN M49 numeric | No | CEPII BACI numeric country identifier |
| `country_name` | `VARCHAR` | Text (contains quoted commas) | No | Source CEPII country label (40 differ from WDI) |
| `hs2_product_chapter` | `VARCHAR` | 2-digit `'01'..'97'` (excl. `77`) | No | WCO Harmonized System 2-digit chapter (must stay text to keep leading zeros) |
| `export_value_thousand_usd` | `DOUBLE` | **Thousand USD** | No | Merchandise exports FOB value in thousand USD |
| `import_value_thousand_usd` | `DOUBLE` | **Thousand USD** | No | Merchandise imports value in thousand USD |
| `export_flow_count` | `BIGINT` | Count | No | Number of bilateral HS6 export flow records aggregated |
| `import_flow_count` | `BIGINT` | Count | No | Number of bilateral HS6 import flow records aggregated |

### `world_bank_wdi_raw.json` (1,085 documents in MongoDB Atlas · Grain: `country_iso3 × year`)
| Field | Type | Unit / Format | Nulls | Description |
|---|---|---|---:|---|
| `country_iso3` | `VARCHAR` | ISO-3 (Partition/Index key) | 0 | World Bank economy code (217 distinct) |
| `year` | `INTEGER` | `2020–2024` (Index key) | 0 | Observation year |
| `country_name` | `VARCHAR` | Text | 0 | World Bank economy label |
| `gdp_current_usd` | `DOUBLE` | **Current USD** | 52 (4.79%) | Nominal Gross Domestic Product (`NY.GDP.MKTP.CD`) |
| `gdp_per_capita_usd` | `DOUBLE` | **Current USD / person** | 52 (4.79%) | Nominal GDP per capita (`NY.GDP.PCAP.CD`) |
| `population` | `BIGINT` | Headcount | 0 | Total mid-year population (`SP.POP.TOTL`) |
| `internet_users_pct` | `DOUBLE` | `%` (`0–100`) | 176 (16.22%) | Individuals using the Internet (`IT.NET.USER.ZS`) |
| `urban_population_pct` | `DOUBLE` | `%` (`0–100`) | 0 | Urban share of total population (`SP.URB.TOTL.IN.ZS`) |

---

## 2. Silver & Quarantine Layers (`data/silver/`, `data/quarantine/`)

- **`silver_baci_trade.parquet` (106,400 rows):** Typed, deduplicated, units multiplied by `1,000.0` into `export_value_usd`, `import_value_usd`, `total_trade_usd`, `trade_balance_usd`; enriched with `standard_country_name`, `geographic_region`, `hs2_description`, `sector_group`, and soft flags `has_wdi_record`, `has_valid_gdp`, `has_valid_internet_pct`.
- **`silver_wdi_macro.parquet` (1,085 rows):** Typed, deduplicated, enriched with `standard_country_name`, `geographic_region`, soft flags `is_gdp_missing`, `is_internet_missing`, and derived annual `income_tier` & `digital_tier`.
- **`quarantine_baci_trade.parquet` & `quarantine_wdi_macro.parquet` (0 prod rows):** Schema-consistent tables holding any row failing one or more of the 16 hard rules, plus `failed_rules VARCHAR[]`.

---

## 3. Gold Kimball Star Schema (`data/gold/`)

### Dimensions
- **`dim_country.parquet` (235 rows):** `country_sk` (PK), `country_iso3` (NK), `baci_country_code`, `standard_country_name` (SCD1 harmonized), `geographic_region`, `in_baci`, `in_wdi`, `has_name_conflict`, `latest_income_tier`, `latest_digital_tier`, `notes`.
- **`dim_product_hs2.parquet` (96 rows):** `product_sk` (PK), `hs2_product_chapter` (`'01'..'97'` NK), `hs2_description`, `sector_group` (12 executive sectors).
- **`dim_year.parquet` (5 rows):** `year_sk` (PK `2020..2024`), `year`, `macro_period` (`COVID-19 Shock`, `Post-COVID Rebound`, `Post-Peak Stabilization`).

### Facts
- **`fact_trade_country_hs2_year.parquet` (106,400 rows; also Hive-partitioned by `year`):**
  - Keys: `country_sk`, `year_sk`, `product_sk` (plus natural keys for BI usability).
  - **Additive measures:** `export_value_usd`, `import_value_usd`, `total_trade_usd`, `trade_balance_usd`, `export_flow_count`, `import_flow_count`.
  - Quality flags: `has_wdi_record`, `has_valid_gdp`.
- **`fact_country_macro_year.parquet` (1,085 rows):**
  - Keys: `country_sk`, `year_sk` (grain prevents GDP fan-out across 96 HS2 chapters!).
  - **Semi-additive measures:** `gdp_current_usd`, `population` (sum across countries within 1 year only).
  - **Non-additive measures:** `gdp_per_capita_usd`, `internet_users_pct`, `urban_population_pct`.

---

## 4. Gold Pre-Aggregated KPI Marts & ML Table

- **`mart_country_year_kpis.parquet` (1,130 rows):** Country × Year trade totals, `export_import_ratio`, `active_export_chapters`, `export_hhi` (`0..1`), `top_chapter_export_share_pct`, `top_export_hs2`, `top_export_sector`, `trade_openness_pct`, `exports_per_capita_usd`, `yoy_export_growth_pct`, `yoy_trade_growth_pct` (SQL `LAG()`).
- **`mart_region_year_kpis.parquet` (40 rows):** Region × Year totals with strict `SUM / SUM` `region_trade_openness_pct`, `region_gdp_per_capita_usd`, `pop_weighted_internet_pct`, `world_export_share_pct`, and `yoy_export_growth_pct`.
- **`mart_sector_year_kpis.parquet` (60 rows):** 12 Sectors × 5 Years exports, imports, `world_export_share_pct`, and `yoy_export_growth_pct`.
- **`gold_ml_country_clusters.parquet` (184 rows):** 5-year country features, K-Means `cluster_id` (`0..3`), `trade_archetype` (4 business names), `pca_1`, `pca_2`.
