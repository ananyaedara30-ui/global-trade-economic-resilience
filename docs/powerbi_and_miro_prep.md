# Power BI Desktop & Miro Architecture Board Preparation Pack

**Author:** Ananya (`BST-CS4BD-08`, SRH University)  
This guide prepares you to assemble the required **Power BI Desktop dashboard** and **Miro Architecture Board** directly from your verified Gold layer in ~20–30 minutes.

---

## Part 1: Power BI Desktop Build Guide (Reads Strictly from Gold)

All BI-ready tables are already exported cleanly inside `data/gold/bi_csv/` (and as Parquet in `data/gold/`).

### Step 1 — Load Your Gold Star Schema & Marts
In Power BI Desktop (**Home → Get Data → Text/CSV** or **Parquet**), load these files from `data/gold/bi_csv/`:
1. `dim_country.csv` (235 rows — harmonized ISO-3 names, regions, `S19` Taiwan labelled)
2. `dim_product_hs2.csv` (96 rows — HS2 chapters + 12 sector groups)
3. `dim_year.csv` (5 rows — 2020–2024 + macro period labels)
4. `mart_country_year_kpis.csv` (1,130 rows — country × year exports, imports, balance, GDP, HHI, internet %)
5. `mart_region_year_kpis.csv` (40 rows — pre-validated regional `SUM / SUM` roll-ups)
6. `mart_sector_year_kpis.csv` (60 rows — 12 HS2 sectors × 5 years)
7. `gold_ml_country_clusters.csv` *(optional ML tab)* (184 economies → 4 Day 7 ML archetypes + PCA coordinates)

### Step 2 — Set Model Relationships (Model View)
- `dim_country[country_sk]` (**1**) → `mart_country_year_kpis[country_sk]` (**\***)
- `dim_year[year]` (**1**) → `mart_country_year_kpis[year]` (**\***)
- `dim_year[year]` (**1**) → `mart_sector_year_kpis[year]` (**\***)
- `dim_country[country_iso3]` (**1**) → `gold_ml_country_clusters[country_iso3]` (**1**) *(optional)*

### Step 3 — Create a `_Measures` Table & Paste Exact `SUM / SUM` DAX Measures
Never average percentages in Power BI! Paste these exact measures:

```dax
Total Exports (USD) = SUM(mart_country_year_kpis[total_exports_usd])

Total Imports (USD) = SUM(mart_country_year_kpis[total_imports_usd])

Total Trade (USD) = SUM(mart_country_year_kpis[total_trade_usd])

Trade Balance (USD) = [Total Exports (USD)] - [Total Imports (USD)]

Export Import Ratio = DIVIDE([Total Exports (USD)], [Total Imports (USD)])

Prior Year Exports (USD) =
CALCULATE(
    [Total Exports (USD)],
    FILTER(ALL(dim_year), dim_year[year] = MAX(dim_year[year]) - 1)
)

YoY Export Growth (%) =
DIVIDE([Total Exports (USD)] - [Prior Year Exports (USD)], [Prior Year Exports (USD)])

Trade Openness (% GDP) =
VAR CoveredTrade =
    CALCULATE(
        SUM(mart_country_year_kpis[total_trade_usd]),
        mart_country_year_kpis[has_valid_gdp] = TRUE()
    )
VAR TotalGDP = SUM(mart_country_year_kpis[gdp_current_usd])
RETURN DIVIDE(CoveredTrade, TotalGDP)

S19 Taiwan Exports (USD) =
CALCULATE([Total Exports (USD)], dim_country[country_iso3] = "S19")
```

### Step 4 — Recommended 2-Page Executive Layout (Matches 8/8 Review Checklist)
- **Page 1 — Executive Trade Overview:**
  - **Top Slicers:** `dim_year[year]` (dropdown, default `2024`) + `dim_country[geographic_region]` + `mart_sector_year_kpis[sector_group]`.
  - **Top KPI Cards (4–5):** `Total Exports (USD)`, `YoY Export Growth (%)`, `Trade Openness (% GDP)` *(formatted as `%`)*, `Export Import Ratio`, `S19 Taiwan Exports (USD)`.
  - **Left Visual:** Stacked Column Chart — Global Exports by `dim_year[year]` & `dim_country[geographic_region]`.
  - **Right Visual:** Clustered Bar Chart — Top 12 Countries by `Total Exports (USD)` (conditional highlight for `S19`).
  - **Bottom Visual:** Clustered Bar Chart — 12 Sectors from `mart_sector_year_kpis` (`total_exports_usd` + `world_export_share_pct` tooltip).
  - **Footer Text Box (Trust Layer):** *"Source: Gold Parquet Marts (CEPII BACI + World Bank WDI, 2020–2024) · Silver ↔ Gold Reconciliation: PASS ($0.00 diff) · Openness = SUM(Trade)/SUM(GDP)."*
- **Page 2 — Supply-Chain Risk & Day 7 ML Archetypes:**
  - **Scatter Chart:** X = `internet_users_pct`, Y = `export_hhi`, Size = `total_exports_usd`, Legend = `geographic_region` (or `trade_archetype`), with a constant red dashed reference line at `Y = 0.25`.
  - **Matrix / Scorecard Table:** Country, Region, Exports, Trade Balance, `Trade Openness (% GDP)`, Export HHI, ML Archetype.

---

## Part 2: Miro Architecture Board Blueprint

Create **5 horizontal swimlanes** (left-to-right) in Miro using clean color-coded frames so an examiner can trace data lineage in 10 seconds:

### Swimlane 1 — Open Data Sources (Slate Frame `#475569`)
- **Card 1A:** `CEPII BACI Trade CSV` (`106,400 rows · 5.49 MB · 226 entities · 96 HS2 chapters · thousand USD`)
- **Card 1B:** `World Bank WDI REST API JSON` (`1,085 docs · 0.30 MB · 217 countries · GDP, Pop, Internet %`)
- **Card 1C:** `Harmonized Lookups` (`country_lookup_iso3.csv`: 235 ISO-3 codes resolving 40 name conflicts + `S19` Taiwan; `hs2_product_lookup.csv`: 96 chapters → 12 sectors)

### Swimlane 2 — Cloud Polyglot Bronze & NoSQL Layer (Blue Frame `#2563EB`)
- **Box 2A (AWS S3 — Orange/Amber Icon):** `Private Amazon S3 Bucket: ananya-global-trade-portfolio-2026 (eu-north-1 · LIVE VERIFIED)`
  - Sticky note: `Block Public Access ON · SSE-S3 AES-256 (38/38 objects · 14.75 MB) · Temporary Browser AWS CLI Profile + Python Prefix Guardrails (Target S3-only IAM in docs/iam_least_privilege_policy.json)`
  - Prefix: `bronze/` archives **ALL raw sources** (`BACI CSV`, `WDI JSON`, `country_lookup`, `hs2_lookup`, `_bronze_manifest.json` — `5` files)
- **Box 2B (MongoDB — Green Icon):** `MongoDB Atlas (Mandatory · Free M0 Sandbox · AWS eu-central-1 · LIVE VERIFIED)`
  - Sticky note: `Collection: world_bank_wdi_raw · Unique Index: (country_iso3, year) prevents duplicates`
- **Badge:** `STORAGE_MODE=local ($0 offline fallback)`

### Swimlane 3 — Processing & Medallion Lakehouse (Teal Frame `#0D9488`)
- **Engine Box:** `DuckDB + Python (0.71s end-to-end)` + dotted badge `Colab PySpark Mirror (Broadcast Joins + Windows)`
- **Layer 3A (`Bronze`):** Immutable SHA-256 verified copies
- **Layer 3B (`Silver + Quarantine`):** Typed · `×1,000` USD units · 16 hard validation rules → `Quarantine (failed_rules[])` · Soft flags (`S19` Taiwan `$2.47T` preserved via `LEFT JOIN`; WDI missing GDP 4.8% & Internet 16.2% flagged)
- **Layer 3C (`Gold`):** Kimball Star Schema (`dim_country`, `dim_product_hs2`, `dim_year`, `fact_trade_country_hs2_year` Hive-partitioned by `year`, `fact_country_macro_year`) + 3 `SUM/SUM` KPI Marts (`2.37×` smaller; `11.67×` 1-yr scan reduction)

### Swimlane 4 — Cloud Gold Export & Consumption (Navy Frame `#1B365D`)
- **Box 4A:** `Private Amazon S3 — gold/` (Gold Parquet & BI CSV export archived back to S3)
- **Box 4B:** `Power BI Desktop` (Star Schema + `SUM/SUM` DAX measures)
- **Box 4C:** `Executive Interactive HTML Dashboard` (Offline Plotly · Year/Region/Sector/Country filters · QA'd at 1440/900/414px)
- **Box 4D:** `Day 7 ML Extension` (K-Means `k=4`, `184` economies + Mitchell Model Card)

### Swimlane 5 — Cross-Cutting Governance, Testing & FinOps (Bottom Horizontal Bar `#F59E0B`)
- **Sticky 1:** `pytest Suite (Automated): Bronze SHA-256 · Synthetic Quarantine · $0.00 Silver↔Gold Diff · SUM/SUM Proof · S3 & MongoDB Parity + Duplicate Prevention`
- **Sticky 2:** `Governance & Ethics: Zero PII (DPIA-lite) · Gebru Datasheet · ADRs 0001–0004 · AI-Use Log`
- **Sticky 3:** `FinOps: $0 Free Tiers Only (MongoDB M0 + AWS S3 Free Tier + AWS Budgets Zero-Spend Alarm)`
