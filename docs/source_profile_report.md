# Phase 1 — Local Source Profile Report (Read-Only)

- **Generated:** 2026-12-16 23:11:31 UTC
- **Mode:** Read-only local inspection (original datasets preserved; no files modified or merged)
- **Config summary:** `{'storage_mode': 'local', 'local_baci_exists': True, 'local_wdi_exists': True, 'mongodb_configured': False, 'mongodb_db_name': 'ananya_big_data_trade', 'mongodb_wdi_collection': 'world_bank_wdi_raw', 'aws_profile': 'ananya-trade-portfolio', 'aws_region': 'eu-central-1', 'aws_s3_configured': False, 'aws_s3_bucket': '<not-set>'}`

---

## 1. Source Overview Table (Day 4, Exercise C6.1 Format)

| Source File | Target Cloud Store | Size (MB) | Rows | Columns | Worst Null Column | Single-Column Key | SHA-256 (first 12 chars) |
|---|---|---:|---:|---:|---|---|---|
| `CEPII_BACI_Trade_2020_2024.csv` | Private Amazon S3 (`bronze/`) | 5.485 | 106,400 | 9 | country_iso3 (0.00%) | None (composite key required) | `fe9c221911e9` |
| `World_Bank_WDI_2020_2024.json` | MongoDB Atlas (M0) + S3 Bronze Archive | 0.303 | 1,085 | 8 | internet_users_pct (16.22%) | population | `073708a796a8` |

---

## 2. Schema & Column Quality — CEPII BACI Trade CSV

- **Composite Grain:** `(country_iso3, year, hs2_product_chapter)` — Duplicates found: **0**
- **Year Range:** `2020` to `2024`
- **Domain Checks:** Negative exports = `0`, Negative imports = `0`, Both-zero rows = `0`
- **Unit Note:** `export_value_thousand_usd` and `import_value_thousand_usd` are expressed in **thousand USD** (must multiply by `1,000` in Silver to match WDI `gdp_current_usd`).

| Column | DuckDB Type | Nulls | Null % | Distinct Values |
|---|---|---:|---:|---:|
| `country_iso3` | `VARCHAR` | 0 | 0.00% | 226 |
| `year` | `BIGINT` | 0 | 0.00% | 5 |
| `baci_country_code` | `BIGINT` | 0 | 0.00% | 226 |
| `country_name` | `VARCHAR` | 0 | 0.00% | 226 |
| `hs2_product_chapter` | `VARCHAR` | 0 | 0.00% | 96 |
| `export_value_thousand_usd` | `DOUBLE` | 0 | 0.00% | 88,290 |
| `import_value_thousand_usd` | `DOUBLE` | 0 | 0.00% | 104,175 |
| `export_flow_count` | `BIGINT` | 0 | 0.00% | 6,050 |
| `import_flow_count` | `BIGINT` | 0 | 0.00% | 5,454 |

### Annual Global Trade Totals (Reconciliation Baseline)

| Year | Rows | Total Exports (USD Trillions) | Total Imports (USD Trillions) |
|---:|---:|---:|---:|
| 2020 | 21,220 | $17.161T | $17.161T |
| 2021 | 21,255 | $21.531T | $21.531T |
| 2022 | 21,312 | $24.184T | $24.184T |
| 2023 | 21,325 | $22.938T | $22.938T |
| 2024 | 21,288 | $22.859T | $22.859T |

---

## 3. Schema & Column Quality — World Bank WDI JSON

- **Composite Grain:** `(country_iso3, year)` — Duplicates found: **0**
- **Year Range:** `2020` to `2024`
- **Domain Checks:** Non-positive GDP = `0`, Non-positive population = `0`, Out-of-range internet % = `0`, Out-of-range urban % = `0`

| Column | DuckDB Type | Nulls | Null % | Distinct Values |
|---|---|---:|---:|---:|
| `country_iso3` | `VARCHAR` | 0 | 0.00% | 217 |
| `year` | `BIGINT` | 0 | 0.00% | 5 |
| `country_name` | `VARCHAR` | 0 | 0.00% | 217 |
| `gdp_current_usd` | `DOUBLE` | 52 | 4.79% | 1,033 |
| `gdp_per_capita_usd` | `DOUBLE` | 52 | 4.79% | 1,033 |
| `population` | `BIGINT` | 0 | 0.00% | 1,085 |
| `internet_users_pct` | `DOUBLE` | 176 | 16.22% | 892 |
| `urban_population_pct` | `DOUBLE` | 0 | 0.00% | 1,026 |

---

## 4. Read-Only Join-Readiness Diagnostics (Day 4, Exercise C6.3)

*Note: Datasets are **not** merged in Phase 1. These counts inspect join-key compatibility ahead of Phase 2–3.*

- **Country Key Coverage (`country_iso3`):** `208 / 226` BACI countries match WDI (**92.04%**).
- **Row Coverage on `(country_iso3, year)`:** `98,960 / 106,400` BACI rows match a WDI record (**93.01%**).
- **Row Coverage with Non-Null GDP:** `94,892 / 106,400` BACI rows (**89.18%**).
- **Country Name Discrepancies for Shared ISO-3 Codes:** **40 countries** have different names across the two sources (requires harmonized `country_lookup_iso3.csv` + conformed `dim_country`).

### Top Unmatched BACI Territories (Absent from World Bank WDI)

| ISO-3 | BACI Country Name | Rows | 5-Year Exports (USD Billions) |
|---|---|---:|---:|
| `S19` | Other Asia, nes | 480 | $2,466.04B |
| `FLK` | Falkland Isds (Malvinas) | 415 | $1.89B |
| `TKL` | Tokelau | 409 | $0.59B |
| `BLM` | Saint Barthélemy | 439 | $0.48B |
| `BES` | Bonaire | 456 | $0.16B |
| `SHN` | Saint Helena | 428 | $0.16B |
| `COK` | Cook Isds | 464 | $0.15B |
| `AIA` | Anguilla | 437 | $0.13B |

### WDI-Only Countries (Absent from BACI, total = 9)

`CHI` (Channel Islands), `FRO` (Faroe Islands), `IMN` (Isle of Man), `LIE` (Liechtenstein), `MAF` (St. Martin (French part)), `MCO` (Monaco), `PRI` (Puerto Rico (US)), `VIR` (Virgin Islands (U.S.)), `XKX` (Kosovo)

### Sample Country Name Conflicts (First 10 of 40)

| ISO-3 | CEPII BACI Name | World Bank WDI Name |
|---|---|---|
| `BHS` | Bahamas | Bahamas, The |
| `BIH` | Bosnia Herzegovina | Bosnia and Herzegovina |
| `BOL` | Bolivia (Plurinational State of) | Bolivia |
| `CAF` | Central African Rep. | Central African Republic |
| `CIV` | Côte d'Ivoire | Cote d'Ivoire |
| `COD` | Dem. Rep. of the Congo | Congo, Dem. Rep. |
| `COG` | Congo | Congo, Rep. |
| `CUW` | Curaçao | Curacao |
| `CYM` | Cayman Isds | Cayman Islands |
| `DOM` | Dominican Rep. | Dominican Republic |
