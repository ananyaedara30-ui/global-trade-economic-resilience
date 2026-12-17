# Power BI Desktop 3-Page Implementation Guide

**Student:** Ananya Edara (`BST-CS4BD-08`, SRH University)  
**Project:** Global Merchandise Trade & Economic Resilience (2020–2024)  

> **Honest Platform Status (macOS):** Power BI Desktop is a Windows-only application and cannot run natively on macOS. **No `.pbix` file has been fabricated**, and Power BI assembly is recorded as **Pending (Windows / University Lab PC)**. Every required Gold dataset, DAX measure, Power Query M script, custom JSON theme, Star Schema relationship, and 3-page layout spec is prepared below so you can build and export the live `.pbix` in ~20–25 minutes on a Windows machine or virtual machine.

---

## 1. Ready-to-Import Gold CSV Package (`data/gold/bi_csv/`)

| File | Rows | Role in Power BI Star Schema |
|---|---:|---|
| `dim_country.csv` | 235 | Conformed Country Dimension (`country_sk`, ISO-3, harmonized name, region, `S19` Taiwan note) |
| `dim_product_hs2.csv` | 96 | HS2 Product Dimension (`product_sk`, `hs2_product_chapter`, description, 12 sectors) |
| `dim_year.csv` | 5 | Calendar/Era Dimension (`year`, `macro_period`: COVID Shock / Rebound / Stabilization) |
| `mart_country_year_kpis.csv` | 1,130 | Country × Year Fact Mart (Trade + Macro + HHI + Internet — zero GDP fan-out!) |
| `fact_country_sector_year.csv` | 13,558 | Country × Sector × Year Fact Table (for Page 2 Sector & Country drill-downs) |
| `mart_region_year_kpis.csv` | 40 | Pre-validated Regional `SUM/SUM` Reference Table |
| `mart_sector_year_kpis.csv` | 60 | Pre-validated Sector Share & Growth Reference Table |
| `gold_ml_country_clusters.csv` | 184 | Day 7 ML Archetypes & 2D PCA coordinates |
| `dq_source_summary.csv` | 2 | **Page 3:** Bronze/Silver/Quarantine counts, join coverage %, freshness UTC |
| `dq_validation_rules.csv` | 20 | **Page 3:** 16 hard quarantine rules + 4 soft completeness flags |
| `dq_reconciliation.csv` | 4 | **Page 3:** Silver ↔ Gold `$0.00` reconciliation table |

---

## 2. Star Schema Relationships (Model View)

```mermaid
erDiagram
    dim_country ||--o{ mart_country_year_kpis : "country_sk (1:N)"
    dim_year ||--o{ mart_country_year_kpis : "year (1:N)"
    dim_country ||--o{ fact_country_sector_year : "country_sk (1:N)"
    dim_year ||--o{ fact_country_sector_year : "year (1:N)"
    dim_country ||--o| gold_ml_country_clusters : "country_iso3 (1:1)"
```

- **Important Anti-Fan-Out Rule:** Keep `mart_country_year_kpis` (country × year grain) and `fact_country_sector_year` (country × sector × year grain) linked through shared dimensions `dim_country` and `dim_year` — **never** join GDP directly onto the 96-chapter fact table in Power BI!

---

## 3. Setup Steps in Power BI Desktop (Windows)

1. **Apply Custom Theme:** **View → Themes → Browse for themes** → select `powerbi/global_trade_theme.json`.
2. **Import Data:** Open **Transform Data (Power Query)** → create parameter `pGoldCsvFolder` → paste scripts from `powerbi/power_query_m_scripts.pq` (or load all CSVs from `data/gold/bi_csv/` via *Get Data → Text/CSV* and verify `hs2_product_chapter` stays **Text**).
3. **Verify Relationships:** Set the 5 relationships shown in Section 2 (all single-direction `dim → fact`).
4. **Add Measures:** Create a blank `_Measures` table (**Home → Enter Data**) and paste every formula from `powerbi/dax_measures.dax`. Format currency as `$#,0.0,, "M"` / auto-display units, percentages as `0.0%`, and `Export Import Ratio` as `0.00"x"`.

---

## 4. Exact 3-Page Visual Blueprint

### Page 1 — Executive Overview (`16:9 Canvas`)
- **Top Slicer Bar:** `dim_year[year]` (Single-select dropdown, default `2024`) + `dim_country[geographic_region]` (Multi-select dropdown).
- **KPI Card Row (5 Cards across top):**
  1. `Total Exports (USD)` *(2024 Global = `$22.86T`)*
  2. `YoY Export Growth (%)` *(2024 Global = `-0.3%`)*
  3. `Trade Balance (USD)` + `Export Import Ratio` *(`1.00x` globally; surplus/deficit when filtered)*
  4. `Trade Openness (% GDP)` *(2024 Global = `40.5%`, strictly `SUM/SUM`)*
  5. `S19 Taiwan Preserved Exports (USD)` *(2024 = `$531.3B`)*
- **Main Left Visual (Stacked Column Chart):** X = `dim_year[year]`, Y = `[Total Exports (USD)]`, Legend = `dim_country[geographic_region]`. Title: *"Global Exports Peaked at $24.18T in 2022 Before Stabilizing at $22.86T"*.
- **Main Right Visual (Clustered Bar Chart — Top 12):** Y = `dim_country[standard_country_name]`, X = `[Total Exports (USD)]`, Top N filter = `Top 12 by [Total Exports (USD)]`, Conditional Formatting: highlight `country_iso3 = "S19"` in `#EA580C`.
- **Footer Banner:** *"Source: Gold Parquet Marts (CEPII BACI + World Bank WDI, 2020–2024) · Strictly SUM/SUM ratios · Silver ↔ Gold Reconciliation: PASS ($0.00 diff)."*

### Page 2 — Trade Drivers & Market Analysis (`16:9 Canvas`)
- **Top Slicers:** `dim_year[year]`, `dim_country[geographic_region]`, `fact_country_sector_year[sector_group]`, `dim_country[standard_country_name]`.
- **Top-Left Visual (Clustered Bar Chart — Regional Comparison):** Y = `dim_country[geographic_region]`, X = `[Total Exports (USD)]` + secondary tooltip `[Trade Openness (% GDP)]`.
- **Top-Right Visual (Clustered Bar Chart — 12 HS2 Sectors):** Y = `fact_country_sector_year[sector_group]`, X = `[Sector Exports (USD)]`, Tooltip = `[Sector Share of World Exports (%)]` & `[Sector Growth 2020 to 2024 (%)]`.
- **Bottom-Left Visual (Scatter Chart — Digital Connectivity vs. Diversification Risk):**
  - Values = `dim_country[standard_country_name]` (Top 50 by `[Total Exports (USD)]`)
  - X-Axis = `mart_country_year_kpis[internet_users_pct]` (Average per selected year)
  - Y-Axis = `[Average Export HHI (Country Level)]`
  - Size = `[Total Exports (USD)]`
  - Legend = `dim_country[geographic_region]` (or `gold_ml_country_clusters[trade_archetype]`)
  - Analytics Pane: Add **Y-Axis Constant Line at `0.25`** (Red dashed, label: *"High Concentration Risk (HHI > 0.25)"*).
- **Bottom-Right Visual (Drill-Down Matrix Table):** Rows = `dim_country[geographic_region]` → `dim_country[standard_country_name]` → `fact_country_sector_year[sector_group]`; Values = `[Sector Exports (USD)]`, `[Trade Openness (% GDP)]`, `[Average Export HHI (Country Level)]`, `[Concentration Risk Flag]`.

### Page 3 — Data Quality & Governance (`16:9 Canvas`)
- **Top KPI Row (5 Cards from `dq_*` tables):**
  1. `Total Bronze Rows Ingested` (`107,485`)
  2. `Overall Pipeline Pass Rate (%)` (`100.0%`)
  3. `Total Quarantined Rows` (`0` hard failures; synthetic test proven in `pytest`)
  4. `Reconciliation Badge` (`PASS ($0.00 diff)`)
  5. `Latest Data Freshness UTC`
- **Top-Left Visual (Table — Source Record Counts & Join Coverage):** From `dq_source_summary`: `source_name`, `cloud_store`, `rows_bronze`, `rows_silver`, `join_key_coverage_pct`, `row_join_coverage_pct`, `gdp_row_coverage_pct`.
- **Top-Right Visual (Clustered Bar Chart — Missing Values & Soft Flags):** From `dq_validation_rules` filtered to `rule_type = "Soft Completeness Flag"`: Y = `rule_name`, X = `affected_pct` (showing `16.22%` WDI internet nulls, `10.82%` BACI missing GDP flag, `6.99%` unmatched `S19`/territories, `4.79%` WDI GDP nulls).
- **Bottom-Left Visual (Table — Silver ↔ Gold Reconciliation):** From `dq_reconciliation`: `gold_table`, `row_count`, `total_exports_usd`, `export_diff_vs_silver_usd`, `reconciliation_status`.
- **Bottom-Right Visual (Table — 16 Hard Quarantine Rules Audit):** From `dq_validation_rules` filtered to `rule_type = "Hard Quarantine Rule"`: `dataset`, `rule_name`, `quality_dimension`, `affected_rows`, `handling_policy`.
