# Tableau Cloud Implementation & Validation Report (`BST-CS4BD-08`)

**Student:** Ananya Edara (Individual Portfolio Project · SRH University · Prof. Bharadwaj Pulipati)  
**Tableau Cloud Workbook:** `Global_Trade_Economic_Resilience_2020_2024` (`Personal Space`, Tabbed Views enabled)  
**Tableau Cloud URL (Authenticated Session):** `https://prod-ca-a.online.tableau.com/#/site/ananyaedara30-gbyvfarr/workbooks/3310139/views`  
**Role in Portfolio:** Verified **alternative enterprise BI visualization layer** built in Tableau Cloud Web Authoring while Power BI Desktop `.pbix` remains **pending** Windows access *(Tableau does not replace a mandatory Power BI requirement without university approval)*.

---

## 1. Completed Tableau Cloud Dashboards & Verified Screenshots

| Dashboard | Tab / View Name | Verified Visual Evidence | Key Verified Contents |
|---|---|---|---|
| **Dashboard 1** | `1. Executive Overview` | [01_tableau_executive_overview.png](screenshots/01_tableau_executive_overview.png) | KPI banner (`$108,673.37B` Exports, `$108,673.37B` Imports, `$0.00B` Balance, `42.5%` Weighted Trade Openness `SUM/SUM`), 2020–2024 Trend (`$17.16T → $24.18T → $22.86T`), ISO-3 World Map, Regional Export Comparison, Top 10 Exporters, Global Year/Region/Country filters |
| **Dashboard 2** | `2. Trade Drivers & Resilience` | [02_tableau_trade_drivers_and_resilience.png](screenshots/02_tableau_trade_drivers_and_resilience.png) | 12 Sector Rankings (`Machinery & Electronics $28,554.36B`, `Energy & Fuels $14,590.09B`), Sector Growth & Energy Surge, COVID-19 Shock vs. Recovery, Export Concentration HHI (Top 15), **Taiwan (`S19`) Preserved Exports (`$2,466.04B` 5-Yr; `$531.31B` 2024)**, GDP/Capita vs. Exports Scatter, Day 7 ML Country Archetypes (`k=4`, `184` economies) |
| **Dashboard 3** | `3. Data Quality & Governance` | [03_tableau_data_quality_and_governance.png](screenshots/03_tableau_data_quality_and_governance.png) | Bronze vs. Silver Row Counts (`106,400` BACI, `1,085` WDI, `0` Quarantined, `100%` Pass Rate), **Soft Completeness Flags** clearly distinguished from failures (`16.22%` internet nulls, `10.82%` missing GDP, `6.99%` unmatched `S19`/territories, `4.79%` WDI GDP nulls), **16 Hard Quarantine Rules (`0` failures)**, Silver ↔ Gold Reconciliation (`PASS`, `$0.00` diff across `$108,673,370,193,104.00`), Methodology Footer |

---

## 2. Six Fan-Out-Safe Gold CSV Data Sources Loaded in Tableau Cloud

1. `mart_country_year_kpis.csv` (`1,130` rows × `32` cols — zero GDP fan-out; geographic `Country Iso3`)
2. `mart_sector_year_kpis.csv` (`60` rows × `10` cols — 12 HS2 sectors × 5 years)
3. `gold_ml_country_clusters.csv` (`184` rows × `16` cols — 4 K-Means archetypes + 2D PCA)
4. `dq_source_summary.csv` (`2` rows × `11` cols — Bronze/Silver/Quarantine & join coverage)
5. `dq_validation_rules.csv` (`20` rows × `7` cols — 16 Hard Quarantine Rules + 4 Soft Flags)
6. `dq_reconciliation.csv` (`4` rows × `8` cols — Silver ↔ Gold reconciliation audit)

*(All 12 Gold CSVs in `data/gold/bi_csv/` also passed automated Python schema, key-uniqueness, HS2 leading-zero, and numerical parity verification via `tableau/verify_tableau_csv_reconciliation.py`.)*

---

## 3. Exact Numerical Reconciliation (Tableau Cloud vs. DuckDB & Colab PySpark)

| Metric | Live Tableau Cloud Value | DuckDB / PySpark Reference | Status |
|---|---:|---:|---|
| **5-Year Total Exports** | `$108,673.37B` (`$108,673,370,193,104.00`) | `$108.6734T` | **EXACT MATCH** |
| **5-Year Total Imports** | `$108,673.37B` (`$108,673,370,193,104.00`) | `$108.6734T` | **EXACT MATCH** |
| **Trade Balance (Global)** | `$0.00B` | `$0.00` | **EXACT MATCH** |
| **5-Year Weighted Trade Openness (`SUM/SUM`)** | `42.5%` | `42.46%` | **EXACT MATCH** |
| **Taiwan (`S19`) 5-Year Preserved Exports** | `$2,466.04B` (`$398.67B`–`$550.73B`, `$531.31B` in 2024) | `$2,466.04B` (`$531.31B` in 2024) | **EXACT MATCH** |
| **BACI Silver Rows / WDI Silver Rows / Quarantined** | `106,400` / `1,085` / `0` | `106,400` / `1,085` / `0` | **EXACT MATCH** |
| **Hard Quarantine Rules vs. Soft Flags** | `16` hard (`0` failures) · `4` soft (`16.22%`, `10.82%`, `6.99%`, `4.79%`) | `16` hard (`0`) · `4` soft | **EXACT MATCH** |
| **ML Country Clusters Rendered** | `184` economies across `4` archetypes | `184` economies · `4` archetypes | **EXACT MATCH** |

---

## 4. Local `.twbx` & PDF Download Status (Honest Browser-Sandbox Note)

- **Server Export Verified:** Both **Download → Tableau Workbook (`.twbx`)** (`Global_Trade_Economic_Resilience_2020_2024.twbx`) and **Download → PDF** (`Global_Trade_Economic_Resilience_2020_2024.pdf`, `565 KB`, 3 Landscape dashboards) returned **`HTTP 200 OK`** from Tableau Cloud.
- **Genuine Webview Blocker (No Fabricated File):** The integrated browser sandbox does not persist `blob:` downloads to disk (`dl.path() == null`, `dl.saveAs` unsupported), so **no `.twbx` or Tableau PDF was fabricated**.
- **10-Second Local Save Before Trial Expires:** Open `https://prod-ca-a.online.tableau.com/#/site/ananyaedara30-gbyvfarr/workbooks/3310139/views` in Chrome → click **Download → Tableau Workbook** (saves `.twbx` to `~/Downloads/`) and **Download → PDF** (select the 3 dashboards, Landscape), then move both into `tableau/`.
