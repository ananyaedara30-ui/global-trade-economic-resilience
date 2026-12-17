# Power BI Desktop Feasibility & Implementation Status (`BST-CS4BD-08`)

**Student:** Ananya Edara  
**Module:** `BST-CS4BD-08` — Big Data & Business Intelligence (SRH University · Prof. Bharadwaj Pulipati)  
**Status:** **3-Page Implementation Package 100% Complete · Final `.pbix` File Assembly PENDING Windows Access**

---

## 1. Transparent Platform Feasibility Assessment

| Evaluated Path | Result | Technical / Institutional Root Cause |
|---|---|---|
| **Native Power BI Desktop on macOS (Apple Silicon)** | **Unsupported** | Microsoft publishes Power BI Desktop exclusively as a Windows x64 executable (`PBIDesktopSetup_x64.exe`); there is no native macOS build. |
| **Local Virtualization Check (`UTM` / `VirtualBox`)** | **No Windows VM Available** | Verified local `/Applications`: `UTM.app` contains `0` VMs and `VirtualBox.app` contains only `Kali Linux ARM64` (zero authorized Windows installations available). |
| **Power BI Service / Microsoft Fabric Web Authoring** | **Blocked by Tenant Policy** | The SRH University Microsoft 365 tenant blocks self-service Microsoft Fabric / Power BI workspace registration for student accounts. |
| **Programmatic / Synthetic `.pbix` Generation on macOS** | **Rejected (Academic Integrity)** | A valid `.pbix` file requires an embedded Analysis Services (VertiPaq) binary data model compiled by the Windows Power BI engine. Fabricating a dummy or unverified `.pbix` archive would violate academic honesty and fail on open. |
| **Windows PC / University Lab PC Assembly (Recommended)** | **Feasible (~20–25 min)** | Every table, DAX measure, Power Query M script, JSON theme, and visual layout coordinate is already built and verified in `powerbi/` + `data/gold/bi_csv/`. |

---

## 2. Complete Verified Assets Ready for Windows Assembly

Run `python -m src.pipeline.run && python -m src.utils.export_powerbi_package` on any machine (runs in `< 2 seconds` offline) to generate all **12 Gold & Data-Quality CSVs** inside `data/gold/bi_csv/`:

| # | Gold CSV Table (`data/gold/bi_csv/`) | Grain | Power BI Role |
|---:|---|---|---|
| 1 | `dim_country.csv` | `235` rows (1 per ISO-3) | Conformed Dimension (`country_sk` PK) |
| 2 | `dim_product_hs2.csv` | `96` rows (1 per HS2 chapter) | Conformed Dimension (`product_sk` PK) |
| 3 | `dim_year.csv` | `5` rows (`2020–2024`) | Conformed Dimension (`year_sk` PK) |
| 4 | `fact_trade_country_hs2_year.csv` | `106,400` rows | Trade Fact (Star Schema) |
| 5 | `fact_country_macro_year.csv` | `1,085` rows | Macro Fact (Separate grain — prevents GDP fan-out) |
| 6 | `fact_country_sector_year.csv` | Country × Sector × Year | Page 2 Sector & Country Drill-Down Fact |
| 7 | `mart_country_year_kpis.csv` | `1,130` rows | Country KPI Mart (Exports, Openness, HHI, YoY) |
| 8 | `mart_region_year_kpis.csv` | `40` rows | Regional `SUM / SUM` KPI Mart |
| 9 | `mart_sector_year_kpis.csv` | `60` rows | 12-Sector Mix & Growth Mart |
| 10 | `gold_ml_country_clusters.csv` | `184` rows | Day 7 K-Means Archetypes (`k=4`) |
| 11 | `dq_source_summary.csv` & `dq_validation_rules.csv` | Summary + 16 rules | Page 3 Data Quality & Governance |
| 12 | `dq_reconciliation.csv` | Silver ↔ Gold audit | Page 3 `$0.00` Diff & Freshness Card |

### Accompanying Power BI Engineering Files (`powerbi/`)
- **[POWER_BI_IMPLEMENTATION_GUIDE.md](POWER_BI_IMPLEMENTATION_GUIDE.md):** Exact 3-page layout spec (Page 1: Executive Overview, Page 2: Trade Drivers & Market Analysis, Page 3: Data Quality & Governance) and relationship cardinality rules.
- **[dax_measures.dax](dax_measures.dax):** Complete semantic layer including true `SUM / SUM` Trade Openness (`DIVIDE(SUM(eligible_trade), SUM(gdp))`), YoY Growth %, Export HHI, and `S19` Taiwan safeguard cards.
- **[power_query_m_scripts.pq](power_query_m_scripts.pq):** Parameterized M ingestion scripts enforcing `hs2_product_chapter` as `type text` (preserving leading zeros `'01'..'09'`).
- **[global_trade_theme.json](global_trade_theme.json):** Validated Power BI JSON theme matching our executive color palette (verified by automated `pytest` CI).

---

## 3. Interim Interactive BI Proof (Not a Replacement)

While final `.pbix` assembly awaits a Windows machine, all stakeholder questions, KPIs, and interactive slices (Year, Region, HS2 Sector, and Country filters) are already live-demonstrable via our zero-server **Offline Executive Interactive HTML Dashboard** ([dashboard/global_trade_analytics_report.html](../dashboard/global_trade_analytics_report.html)), visually QA'd at `1440px`, `900px`, and `414px` with zero console errors and `$0.00` Silver ↔ Gold reconciliation.
