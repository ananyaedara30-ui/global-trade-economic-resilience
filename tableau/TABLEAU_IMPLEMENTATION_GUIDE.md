# Tableau Desktop 3-Dashboard Implementation Guide (`BST-CS4BD-08`)

**Student:** Ananya Edara (Individual Portfolio Project · SRH University · Prof. Bharadwaj Pulipati)  
**Target Deliverable:** `tableau/Global_Trade_Economic_Resilience.twbx` (`1440 × 860` desktop layout)  
**Consulting Color Palette:** Navy `#0B1F3A` · Teal `#00A6A6` · Gold `#D4AF37` · Alert Coral `#EA580C` · White/Light Grey `#F8FAFC`

> **Status Note:** Tableau Desktop / Tableau Public was not found installed on this macOS machine during autonomous audit. This guide plus `tableau/Preferences.tps`, `tableau/tableau_calculated_fields.txt`, and `tableau/TABLEAU_VALIDATION_REPORT.md` provides every exact relationship, formula, and chart specification needed to assemble and save the genuine `.twbx` cleanly in ~25 minutes once Tableau Desktop is installed.

---

## Step 1 — Install Custom Consulting Palette (`Preferences.tps`)

```bash
cp ~/Downloads/Ananya_Big_Data_Project/tableau/Preferences.tps \
   ~/Documents/"My Tableau Repository"/Preferences.tps
```
Restart Tableau Desktop so **`Global Trade Consulting (Categorical)`**, **`Global Trade Navy-Teal (Sequential)`**, **`Trade Balance & Growth (Diverging)`**, and **`Concentration Risk HHI (Sequential)`** appear in *Edit Colors*.

---

## Step 2 — Connect 3 Fan-Out-Safe Data Sources (`data/gold/bi_csv/`)

Using **three separate Tableau Data Sources** guarantees zero duplicated GDP, exports, or imports across grains:

1. **Data Source 1 — `Country_Year_Trade_Macro` (Primary for Dashboards 1 & 2):**
   - Connect `mart_country_year_kpis.csv` (`1,130` rows) as root logical table.
   - Relate `dim_country.csv` (`235` rows) on `country_sk = country_sk` (Many-to-One).
   - Relate `dim_year.csv` (`5` rows) on `year = year` (Many-to-One).
   - Relate `gold_ml_country_clusters.csv` (`184` rows) to `dim_country` on `country_iso3 = country_iso3` (One-to-One).
   - **Data Type Checks:** Set `country_iso3` Geographic Role → **Country/Region** (ISO-3166-1 alpha-3); keep `year` as Discrete Dimension / Number (whole); preserve `NULL`s in `gdp_current_usd` and `internet_users_pct`.
2. **Data Source 2 — `Country_Sector_Trade` (For Sector Rankings, Growth & Energy Analysis):**
   - Connect `fact_country_sector_year.csv` (`13,558` rows) as root logical table.
   - Relate `dim_country.csv` on `country_sk = country_sk` and `dim_year.csv` on `year = year`.
   - *(Optional reference connections: `mart_sector_year_kpis.csv`, `dim_product_hs2.csv` — ensure `hs2_product_chapter` stays **String** so leading zeros `'01'..'09'` are preserved!)*
3. **Data Source 3 — `Data_Quality_Governance` (Separate Unjoined Tables for Dashboard 3):**
   - Add `dq_source_summary.csv` (`2` rows), `dq_validation_rules.csv` (`20` rows), and `dq_reconciliation.csv` (`4` rows) as three clean, independent data sources (no joins needed!).

Paste the verified formulas from `tableau/tableau_calculated_fields.txt` into their respective data sources.

---

## Step 3 — Build All 3 Dashboards (`1440 × 860` Fixed Desktop Size)

### Dashboard 1 — Global Trade Executive Overview *(DS1)*
- **Top Filter Bar (Horizontal Container):** `year` (Single/Multi Dropdown, apply to all DS1 sheets), `geographic_region`, `standard_country_name`.
- **Top KPI Row (4 Aligned Cards — Navy `#0B1F3A` header accent, `$0.00T` / `0.0%` formatting):**
  1. `[Total Exports USD]` (`$108.67T` 5-yr / `$22.86T` 2024)
  2. `[Total Imports USD]` (`$108.67T` 5-yr / `$22.86T` 2024)
  3. `[Trade Balance USD]` + `[Export Import Ratio]` tooltip
  4. `[Weighted Trade Openness (% GDP)]` (`40.55%` 2024 / `42.46%` 5-yr — strictly `SUM/SUM`!)
- **Mid-Left — Global Trade Trend (2020–2024):** Columns = `year`, Rows = `[Total Exports USD]` (Line + Area in Teal `#00A6A6`), Label = `$0.00T` + `[YoY Export Growth (%)]`.
- **Mid-Right — Interactive World Map:** Detail = `country_iso3` (Country/Region), Color = `[Total Exports USD]` (`Global Trade Navy-Teal`), Tooltip = `standard_country_name`, `[Total Exports USD]`, `[Weighted Trade Openness (% GDP)]`, `[Avg Export Concentration (HHI)]`. *(Note: `S19` Taiwan displays cleanly in Top 10 & table views even where ISO-3 geocoding omits non-standard UN codes.)*
- **Bottom-Left — Regional Export Comparison:** Rows = `geographic_region` (sorted desc), Columns = `[Total Exports USD]`, Color = Navy `#0B1F3A`, Label = `[Regional Export Share (%)]` + `[Weighted Trade Openness (% GDP)]`.
- **Bottom-Right — Top 10 Exporting Economies:** Rows = `standard_country_name` (Top 10 by `[Total Exports USD]`), Columns = `[Total Exports USD]`, Color = `[Taiwan S19 Highlight Flag]` (Teal `#00A6A6` / Coral `#EA580C`).

### Dashboard 2 — Trade Drivers & Economic Resilience *(DS1 + DS2)*
- **Top-Left — Sector Export Rankings (DS2):** Rows = `sector_group` (sorted desc), Columns = `[Sector Exports USD]`, Color = `[Energy & Fuels Spotlight Flag]`, Label = `[Sector Export Share (%)]`.
- **Top-Right — Sector Growth Trends & Energy Spotlight (DS2):** Columns = `year`, Rows = `[Sector Exports USD]`, Color = `[Energy & Fuels Spotlight Flag]` (highlighting `Energy & Fuels` `+93%` surge in Gold `#D4AF37` and `Machinery & Electronics` `27.0%` share in Teal `#00A6A6`).
- **Mid-Left — COVID-19 Shock vs. Post-Pandemic Recovery (DS1):** Columns = `[COVID vs Post-Pandemic Era]`, Rows = `[Total Exports USD]`, Color = `macro_period` (`#0B1F3A`, `#D4AF37`, `#00A6A6`).
- **Mid-Right — Country Export Concentration HHI & Taiwan `S19` Trade Analysis (DS1):** Two side-by-side cards/bars: (a) Top 25 Exporters sorted by `[Avg Export Concentration (HHI)]` with `0.25` red dashed Reference Line (`[Concentration Risk Tier]`), and (b) `S19` Taiwan 2020–2024 export trend (`$2,466.04B` cumulative, `$531.31B` in 2024).
- **Bottom-Left — GDP per Capita vs. Trade Performance Scatter (DS1):** Columns = `[Weighted GDP per Capita USD]` (Log scale), Rows = `[Total Exports USD]` (Log scale), Detail = `standard_country_name`, Size = `[Total Merchandise Trade USD]`, Color = `geographic_region`.
- **Bottom-Right — ML Country Clustering PCA Map (DS1 via `gold_ml_country_clusters`):** Columns = `AVG([pca_1])`, Rows = `AVG([pca_2])`, Detail = `standard_country_name`, Color = `trade_archetype` (4 distinct clusters across `184` economies), Size = `AVG([avg_exports_usd])`.

### Dashboard 3 — Data Quality & Governance *(DS3A / DS3B / DS3C)*
- **Top KPI Strip (`dq_source_summary` & `dq_reconciliation`):**
  1. BACI Records (`106,400`) · 2. WDI Records (`1,085`) · 3. Quarantined Records (`0`) · 4. `[Reconciliation Status Badge]` (`PASS ($0.00 Diff)`) · 5. `[Taiwan S19 Exports USD]` (`$2,466.04B` preserved via `LEFT JOIN`).
- **Mid-Left — Bronze vs. Silver Row Comparison (`dq_source_summary`):** Side-by-side bar (`rows_bronze` vs `rows_silver`, `100.0%` pass rate) + join coverage (`92.04%` keys, `93.01%` rows, `89.18%` valid GDP).
- **Mid-Right — Hard Validation Rules vs. Soft Completeness Flags (`dq_validation_rules`):** Grouped by `[Rule Category Color]` — clearly separating the **16 Hard Quarantine Rules (`0` failures)** from the **4 Soft Completeness Flags** (`16.22%` WDI internet nulls, `10.82%` BACI missing GDP flag, `6.99%` unmatched `S19`/territories, `4.79%` WDI GDP nulls).
- **Bottom-Left — Silver ↔ Gold Reconciliation Table (`dq_reconciliation`):** Displays all 4 Gold tables (`106,400` / `1,130` / `40` / `60` rows), `$108.6734T` exports, `$0.00` diff, `PASS`.
- **Bottom-Right — Source & Methodology Text Box:** Cites CEPII BACI (*Gaulier & Zignago, 2010*) + World Bank WDI (`CC-BY-4.0`), explains DuckDB + PySpark dual-engine parity, `23/23` `pytest` tests, and honest soft-flagging policy.

---

## Step 4 — Verify, Package & Export

1. Confirm 5-year total exports = **`$108.6734T`**, Taiwan `S19` = **`$2,466.04B`**, 2024 weighted openness = **`40.55%`**, and `0` quarantined rows.
2. **File → Save As → Tableau Packaged Workbook (`.twbx`)** → save to `tableau/Global_Trade_Economic_Resilience.twbx`.
3. **File → Print to PDF → Entire Workbook** → save to `tableau/Global_Trade_Economic_Resilience_Dashboards.pdf`.
4. **Dashboard → Export Image** for all 3 dashboards into `tableau/screenshots/`.
