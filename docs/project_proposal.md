# Project Proposal — Global Merchandise Trade & Economic Resilience (2020–2024)

**Student:** Ananya Edara (Individual Portfolio Project)  
**Module:** `BST-CS4BD-08` — Big Data & Business Intelligence (SRH University)  
**Professor:** Bharadwaj Pulipati  

---

## 1. Business Question & Stakeholder Decision (Day 4 §6.2 Template)

> *"To help an **international trade policy and supply-chain analyst** identify **resilient export markets, digital-economy trade patterns, and single-sector product concentration risks**, we measure **merchandise exports and imports (USD), YoY growth (%), true `SUM/SUM` trade openness (% of GDP), and HS2 Export Concentration (HHI)** by **country, geographic region, income/digital tier, and HS2 product sector** over **2020–2024**, using **CEPII BACI merchandise trade data** and **World Bank World Development Indicators (WDI)**."*

### Why This Decision Matters
Global supply chains experienced three distinct macroeconomic regimes between 2020 and 2024: the **2020 COVID-19 shock** (`$17.16T` world exports), the **2021–2022 rebound and energy surge** (`$24.18T` peak), and **2023–2024 stabilization** (`$22.86T`). Analysts relying on ad-hoc spreadsheets routinely suffer from naming conflicts (40 countries differ between UN/CEPII and World Bank), thousand-USD vs. USD unit mismatches, silent exclusion of Taiwan (`S19`, `$2.47T` in 5-year exports), and mathematically biased `AVG(trade_openness)` roll-ups.

---

## 2. Source Assessment & Scope Justification

| Source | Provider & Licence | Format & Size | Grain & Coverage | Key Quality Findings |
|---|---|---|---|---|
| `CEPII_BACI_Trade_2020_2024.csv` | CEPII (harmonized UN Comtrade; academic/research open data) | CSV · 5.485 MB | 106,400 rows · `(country_iso3, year, hs2_product_chapter)` · 226 entities × 5 yrs × 96 HS2 | 0 nulls, 0 duplicates; thousand USD units; quoted commas past row 20,480 (`"China, Hong Kong SAR"`); includes `S19` Taiwan (`$2.47T`). |
| `World_Bank_WDI_2020_2024.json` | World Bank REST API v2 (**CC-BY-4.0**) | JSON · 0.303 MB | 1,085 records · `(country_iso3, year)` · 217 economies × 5 yrs | 0 duplicates; 52 GDP nulls (4.79%); 176 internet nulls (16.22%); omits `S19` Taiwan; 40 name conflicts with BACI. |

### Why an Aggregated Country × Year × HS2 BACI Dataset?
Raw bilateral HS6 CEPII BACI contains tens of millions of exporter × importer × 6-digit product rows per year. Because our stakeholder decision focuses on **national export scale, macroeconomic trade openness (% of GDP), and sector-level product diversification (HHI)** — not bilateral tariff-line customs clearance — pre-aggregating to **country × year × HS2 chapter (96 chapters, 106,400 rows)** preserves **100% of national merchandise export/import totals and sector concentration accuracy** while eliminating redundant bilateral cardinality and keeping local iteration instant.

### Why DuckDB Locally + PySpark in Colab? (Day 4 §6.4 & Discussion D6.2)
Course guidelines explicitly advise *"choose tools by data size, not by fashion."* For datasets `< 5 GB` (ours is ~5.8 MB), **DuckDB + ZSTD Parquet** executes the entire Medallion pipeline in **`0.72 seconds`** on a laptop with zero JVM/cluster overhead — letting engineering effort focus on schema modelling, data quality, reconciliation, and BI storytelling (`ADR-0001`). Simultaneously, we follow the course's **"middle path"** (Day 4, Discussion D6.2) by providing a **Google Colab PySpark mirror notebook** (`notebooks/Colab_PySpark_Medallion_Mirror.ipynb`) with `F.broadcast()` lookup joins, Catalyst `.explain()`, and `Window LAG()` functions demonstrating distributed scale-out readiness if the pipeline expands to full multi-decade HS6 bilateral trade (`> 100 GB`).

---

## 3. Architecture, Cloud Polyglot Layer & Scope Summary

- **Mandatory MongoDB Atlas (Free M0, AWS `eu-central-1`):** Live-verified storage for semi-structured World Bank WDI JSON (`1,085` docs, unique `(country_iso3, year)` index, `0` duplicates on re-run).
- **Private Amazon S3 (LIVE VERIFIED — `ananya-global-trade-portfolio-2026`, AWS `eu-north-1`, Free Plan, `boto3`):** Archives all untouched raw sources + lookups in `bronze/` (`5` files) and exports Silver (`3`), Quarantine (`2`), and **Gold Parquet/CSV** (`28`) — **`38` objects (`14.75 MB`)** verified with Block Public Access ON, SSE-S3 `AES256`, and round-trip SHA-256 parity (`docs/s3_verification_results.json`). Target S3-only IAM policy documented in `docs/iam_least_privilege_policy.json`.
- **Local Fallback (`STORAGE_MODE=local`):** Keeps all local runs `$0` and reproducible offline.
- **BI & ML Consumption:** Required 3-page **Power BI Desktop** implementation package (`powerbi/`), **Miro Architecture Board** visual pack (`miro/`), offline **Executive Interactive HTML Dashboard** (`dashboard/`), and **Day 7 K-Means Clustering** (`184` economies → `4` archetypes + Model Card).

See `docs/risk_register.md` for full MoSCoW prioritization, Heilmeier summary, and Premortem Risk Register.

---

## 4. Academic References

1. **Gaulier, G. & Zignago, S. (2010).** *BACI: International Trade Database at the Product-Level. The 1994–2007 Version.* CEPII Working Paper No. 2010-23.
2. **World Bank (2025).** *World Development Indicators (WDI) REST API v2.* Open Data licensed under CC-BY-4.0.
3. **Kimball, R. & Ross, M. (2013).** *The Data Warehouse Toolkit* (3rd ed.). Wiley. (Ch. 2–3: Four-Step Dimensional Design, Additive vs. Non-Additive Facts, SCDs.)
4. **Zaharia, M., Ghodsi, A., Xin, R., & Armbrust, M. (2021).** *Lakehouse: A New Generation of Open Platforms that Unify Data Warehousing and Advanced Analytics.* CIDR 2021.
5. **Provost, F. & Fawcett, T. (2013).** *Data Science for Business.* O'Reilly. (Ch. 1–2: Business Problems & Data-Analytic Thinking.)
6. **Knaflic, C. N. (2015).** *Storytelling with Data.* Wiley. (Ch. 1–4, 7: Decluttering, Action Titles, Narrative Structure.)
7. **Gebru, T. et al. (2021).** *Datasheets for Datasets.* Communications of the ACM, 64(12), 86–92.
8. **Mitchell, M. et al. (2019).** *Model Cards for Model Reporting.* ACM FAccT 2019.
9. **Klein, G. (2007).** *Performing a Project Premortem.* Harvard Business Review, 85(9), 18–19.
10. **Nygard, M. (2011).** *Documenting Architecture Decisions.* Cognitect Blog (ADRs).
