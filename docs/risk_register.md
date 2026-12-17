# Proposal Scoping, Heilmeier Summary & Premortem Risk Register

**Author:** Ananya (Individual Portfolio Project — `BST-CS4BD-08`, Day 4 Part 6)

---

## 1. Business Question (Day 4 §6.2 Template)

> *"To help an **international trade policy and supply-chain analyst** identify **resilient export markets and product-concentration risks**, we measure **merchandise exports/imports (USD), YoY growth, `SUM/SUM` trade openness (% of GDP), and HS2 export concentration (HHI)** by **country, geographic region, income/digital tier, and HS2 sector** over **2020–2024**, using **CEPII BACI trade flows** and **World Bank WDI indicators**."*

---

## 2. The Heilmeier Catechism in Seven Sentences (Day 4 §6.2 / L6.1)

1. **What are we trying to do?** Combine global country-by-product merchandise trade data with macroeconomic and digital-connectivity indicators into a clean, tested analytics pipeline and executive BI report.
2. **How is it done today, and what are the limits?** Analysts frequently pull ad-hoc CSVs from UN Comtrade and World Bank into Excel, where naming mismatches (40 countries), unit mismatches (thousand USD vs. USD), naive `INNER JOIN` drops (`S19` Taiwan), and averaged percentages (`AVG(ratio)`) quietly corrupt KPIs.
3. **What is new in our approach?** A reproducible Polyglot Cloud (**MongoDB Atlas Free M0** + **Private Amazon S3** via Boto3 & least-privilege IAM) and DuckDB Medallion lakehouse (`Bronze → Silver/Quarantine → Gold`) backed by 16 explicit validation rules, `SUM / SUM` semantic KPIs, and automated `pytest` checks.
4. **Who cares, and what difference does it make?** Supply-chain strategists and trade analysts get trustworthy, reconciled country-and-sector diversification metrics (HHI) in seconds instead of debugging broken spreadsheets.
5. **What are the risks?** Unmatched ISO-3 territories (`S19`), missing WDI macro fields (up to 16.2% nulls), CSV quoting bugs past parser sniff windows, and cloud billing surprises — all tracked and mitigated in the Risk Register below.
6. **How much will it cost, and how long will it take?** Strictly **\$0** (offline `STORAGE_MODE=local` default + free-tier MongoDB Atlas M0 & AWS Free Tier S3 with Zero-Spend Budget alert); end-to-end pipeline runs locally in **0.71 seconds**.
7. **What are the exams for success?** Automated `pytest` suite (`12/12` passed), `$0.00` Silver ↔ Gold reconciliation across `\$108.67T` exports, 8/8 Dashboard Review Checklist compliance, and final stakeholder presentation.

---

## 3. MoSCoW Scope Prioritization (Day 4 §6.8)

| Priority | Features | Status |
|---|---|---|
| **Must** | Preserved Bronze raw layer, Silver cleaning & quarantine rules, Gold Kimball Star Schema & KPI marts, Data Quality & Reconciliation Report, Gold-only BI visuals + KPI glossary, Governance Pack | **Complete** |
| **Should** | Polyglot cloud connectors (MongoDB Atlas + Private Amazon S3 via Boto3 & AWS CLI profile) with least-privilege IAM & \$0 fallback, harmonized ISO-3 & HS2 lookups, Power BI & Miro prep, automated `pytest` suite, ADRs | **Complete** |
| **Could** | Day 7 ML Country Trade-Profile Clustering on Gold features; Colab-ready PySpark mirror notebook proving identical counts | **Phase 7 (Next)** |
| **Won't (this time)** | Real-time Kafka streaming (trade statistics update annually, not per second); paid cloud clusters or managed Airflow; Streamlit web server (replaced by zero-server Plotly HTML + Power BI/Looker Studio Gold CSVs) | **Out of Scope** |

---

## 4. Premortem Risk Register (Day 4 §6.5 / Klein, 2007)

| # | Risk | Likelihood | Impact | Early Warning Signal | Mitigation & Current Outcome |
|---|---|---:|---:|---|---|
| **R1** | **Silent trade loss from unmatched ISO-3 keys (`S19` Taiwan = \$2.47T)** | High | High | Key coverage `92.04%` (`208/226`) in Phase 1 profile | **Mitigated (`ADR-0002`):** Harmonized 235-row `country_lookup_iso3.csv`, enforced `LEFT JOIN`, and verified `S19` retention in `pytest`. |
| **R2** | **40 country-name spelling conflicts break joins or duplicate bars in BI** | High | Medium | 40 mismatches found in Phase 1 profiler | **Mitigated:** Join strictly on `country_iso3`; conformed `dim_country` provides a single `standard_country_name`. |
| **R3** | **CSV schema-inference crash on quoted commas past sniff window** | High | High | DuckDB error on line 41,425 (`"China, Hong Kong SAR"`) | **Mitigated:** Explicit `quote='"'`, `escape='"'`, `delim=','`, and `hs2_product_chapter='VARCHAR'` in every reader. |
| **R4** | **Unit mismatch (thousand USD vs. USD) causes 1,000× wrong Trade Openness** | Medium | High | Trade openness `< 0.1%` instead of `~45%` | **Mitigated:** Multiplied BACI values by `1,000.0` in Silver; verified by `test_unit_standardization_thousand_usd_to_usd`. |
| **R5** | **Missing WDI GDP (4.8%) & internet (16.2%) distort ratios or drop rows** | Medium | Medium | Null counts in Phase 1 profile | **Mitigated (`ADR-0003`):** Soft-flagged in Silver (`is_gdp_missing`, `is_internet_missing`); denominator-aligned `SUM / SUM` ratios in Gold. |
| **R6** | **Averaging percentages (`AVG(trade_openness)`) biases regional KPIs** | High | High | Regional KPI differs from `SUM(trade)/SUM(GDP)` | **Mitigated:** Enforced `SUM / SUM` in `mart_region_year_kpis` and locked in with `test_non_additive_sum_over_sum_trade_openness`. |
| **R7** | **Accidental credential leak or paid cloud charges** | Low | High | `.env` tracked in Git or paid tier selected | **Mitigated:** `.gitignore` blocks `.env` & data files (verified by `pytest`); default `STORAGE_MODE=local` (\$0); free-tier guide documented. |
