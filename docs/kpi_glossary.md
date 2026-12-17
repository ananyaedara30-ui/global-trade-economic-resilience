# KPI Driver Tree, Semantic Layer & BI Measure Guide

**Project:** Global Trade & Economic Resilience Analytics (2020–2024)  
**Author:** Ananya (`BST-CS4BD-08` — Day 1 Part 5 & Days 5–6 Parts 4–6)  
**Source of Truth:** Strictly `data/gold/*.parquet` (and BI CSV exports in `data/gold/bi_csv/`)

---

## 1. KPI Driver Tree (Day 1, Task 5.6)

```mermaid
flowchart TD
    TOP["Top-Level Outcome KPI:<br/>Global & Country Merchandise Trade Resilience (2020–2024)"]
    TOP --> V["1. Scale & Momentum<br/>Total Exports (USD) & YoY Export Growth %"]
    TOP --> O["2. Macro Integration<br/>Trade Openness (% of GDP, SUM/SUM)"]
    TOP --> R["3. Supply-Chain Concentration Risk<br/>Export HHI & Top-Chapter Share %"]
    TOP --> B["4. External Balance & Digital Readiness<br/>Export/Import Ratio & Pop-Weighted Internet %"]

    V --> V1["Export Value USD (Additive)"]
    V --> V2["Import Value USD (Additive)"]
    O --> O1["GDP-Covered Trade USD (Additive)"]
    O --> O2["GDP Current USD (Additive per year)"]
    R --> R1["HS2 Chapter Export Shares (96 chapters)"]
    B --> B1["Net Trade Balance USD (Exports - Imports)"]
    B --> B2["WDI Internet Penetration % (Flagged nulls)"]
```

---

## 2. Five Written KPI Definition Cards (Semantic Layer — Define Once)

| # | KPI Name | Additivity | Exact Semantic Formula | Unit & Comparison | Known Caveats & Denominator Policy |
|---|---|---|---|---|---|
| **1** | **Total Merchandise Exports** | Additive | `SUM(export_value_usd)` | USD Billions / Trillions · vs. Prior Year (`YoY %`) | Standardized from BACI thousand USD (`× 1,000`). Includes all 226 BACI entities including `S19` (Taiwan, \$2.47T over 2020–2024). |
| **2** | **YoY Export Growth (%)** | Non-Additive | `100 × (SUM(exports_t) − SUM(exports_{t-1})) / SUM(exports_{t-1})` | Percentage (`%`) · vs. 0% baseline & global average | Computed via SQL `LAG()` on Gold totals. Undefined (`NULL`) for base year `2020`. |
| **3** | **Trade Openness (% of GDP)** | **Non-Additive (`SUM/SUM`)** | `100 × SUM(total_trade_usd WHERE has_valid_gdp) / SUM(gdp_current_usd)` | Percentage (`%`) · vs. regional & global benchmark | **Never average country ratios!** Numerator and denominator are strictly aligned to countries with non-null WDI GDP (89.18% of BACI rows). |
| **4** | **Export-to-Import Coverage Ratio** | **Non-Additive (`SUM/SUM`)** | `SUM(export_value_usd) / NULLIF(SUM(import_value_usd), 0)` | Ratio (`×`) · `> 1.0` = trade surplus, `< 1.0` = deficit | Computed as ratio of sums at every aggregation grain (country, region, sector). |
| **5** | **Export Concentration Index (HHI)** | Non-Additive | `SUM_k ( (export_k / total_exports)^2 )` across HS2 chapters `k` | Index `0.0` to `1.0` · `< 0.15` diversified, `> 0.25` concentrated | Measures single-product vulnerability (e.g., oil-dependent exporters have HHI `> 0.50`; diversified industrial hubs like Germany/USA are `< 0.10`). |

---

## 3. Analytics Ladder (Day 1, Task 5.6)

| Rung | Question Answered for Stakeholder | Delivered In |
|---|---|---|
| **1. Descriptive** (*What happened?*) | How did global, regional, and sector merchandise trade evolve across 2020–2024? | Phase 3 Gold Marts + Phase 5 Interactive HTML Report & Slide Charts |
| **2. Diagnostic** (*Why did it change?*) | Which HS2 sectors (e.g., Energy & Fuels, Machinery & Electronics) and countries drove the 2022 surge and 2023–2024 stabilization? Which exporters face high HHI single-sector risk? | Phase 5 Sector Growth & HHI vs. Digital Connectivity Scatter Analysis |
| **3. Predictive / Segmentation** (*What patterns/clusters exist?*) | How do trading nations group into structural profiles (diversified digital hubs vs. commodity-concentrated vs. emerging)? | Phase 6 Day 7 ML Clustering Extension (on Gold features) |
| **4. Prescriptive** (*What should the analyst do?*) | Which diversified, digitally connected markets should supply-chain strategists prioritize to reduce concentration risk? | Final Presentation Recommendations (Context → Conflict → Resolution) |

---

## 4. Power BI Desktop / Looker Studio Ready Measures (`data/gold/bi_csv/`)

If you load `data/gold/bi_csv/*.csv` into **Power BI Desktop**, paste these exact DAX measures (every non-additive ratio uses `DIVIDE(SUM(...), SUM(...))`):

```dax
Total Exports (USD) = SUM(mart_country_year_kpis[total_exports_usd])

Total Imports (USD) = SUM(mart_country_year_kpis[total_imports_usd])

Total Trade (USD) = SUM(mart_country_year_kpis[total_trade_usd])

Trade Balance (USD) = [Total Exports (USD)] - [Total Imports (USD)]

Export Import Ratio = DIVIDE([Total Exports (USD)], [Total Imports (USD)])

Trade Openness (%) =
VAR CoveredTrade =
    CALCULATE(
        SUM(mart_country_year_kpis[total_trade_usd]),
        mart_country_year_kpis[has_valid_gdp] = TRUE()
    )
VAR TotalGDP = SUM(mart_country_year_kpis[gdp_current_usd])
RETURN 100 * DIVIDE(CoveredTrade, TotalGDP)
```

In **Looker Studio**, create calculated fields using the exact same `SUM / SUM` pattern (e.g., `100 * SUM(gdp_covered_trade_usd) / SUM(region_gdp_usd)` from `mart_region_year_kpis.csv`).

---

## 5. Dashboard Review Checklist (Days 5–6, Part 6 — Target 8 / 8)

- [x] **Purpose:** Clearly supports an international trade & supply-chain analyst evaluating market scale, macro openness, and product concentration risk.
- [x] **KPIs:** 5 defined KPIs with YoY/benchmark comparisons and written semantic cards.
- [x] **Chart choice:** Line/stacked trend for time series, horizontal bars for ranked countries/regions/sectors, scatter plot for HHI vs. digital readiness.
- [x] **Perception:** Top KPI card banner + highlighted focus colors pass the 5-second executive test.
- [x] **Honesty:** Zero-based bar axes, explicit `SUM / SUM` denominators, `S19` Taiwan & GDP coverage disclosed openly.
- [x] **Clarity:** Action titles (stating the takeaway, not just "Chart 1"), units in USD Billions/Trillions, minimal grid clutter.
- [x] **Trust:** Freshness timestamp, source credits (CEPII BACI + World Bank WDI), and `PASS ($0.00 diff)` reconciliation badge shown on the report header.
- [x] **Performance:** Self-contained HTML reads pre-aggregated Gold tables — opens instantaneously in any browser with zero server overhead.
