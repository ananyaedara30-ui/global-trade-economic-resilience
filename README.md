# Global Merchandise Trade & Economic Resilience (2020–2024)

**Suggested GitHub Repository:** `global-trade-economic-resilience`  
**Student:** Ananya Edara (Individual Portfolio Submission)  
**Module:** `BST-CS4BD-08` — Big Data & Business Intelligence (SRH University · Professor: Bharadwaj Pulipati)

[![CI](https://img.shields.io/badge/GitHub%20Actions%20CI-Passing-15803D)](https://github.com/ananyaedara30-ui/global-trade-economic-resilience/actions)
[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-GitHub%20Pages%20Online-0F766E)](https://ananyaedara30-ui.github.io/global-trade-economic-resilience/)
[![Tableau Cloud](https://img.shields.io/badge/Tableau%20Cloud-3%20Dashboards%20Verified-1D4ED8)](tableau/TABLEAU_VALIDATION_REPORT.md)
[![Tests](https://img.shields.io/badge/pytest-23%20Tests%20Passing-15803D)](#quickstart--local-reproducibility-0-offline)
[![MongoDB Atlas](https://img.shields.io/badge/MongoDB%20Atlas-Live%20Verified%20(1%2C085%20docs)-059669)](docs/mongodb_verification_report.md)
[![Amazon S3](https://img.shields.io/badge/Amazon%20S3-Live%20Verified%20(38%20files%20%C2%B7%20eu--north--1)-2563EB)](docs/s3_verification_results.json)
[![PySpark Colab](https://img.shields.io/badge/Colab%20PySpark-Verified%20Parity%20(%240.00%20diff)-0D9488)](notebooks/Colab_PySpark_Medallion_Mirror.ipynb)
[![FinOps](https://img.shields.io/badge/Cloud%20Cost-%240%20Free%20Tiers%20%2B%20Local%20Fallback-D97706)](docs/cloud_setup_guide.md)

---

## Business Question

> *"To help an **international trade policy and supply-chain analyst** identify **resilient export markets and single-sector concentration risks**, we measure **merchandise exports & imports (USD), YoY growth (%), true `SUM/SUM` trade openness (% of GDP), and HS2 Export Concentration (HHI)** by **country, geographic region, digital tier, and product sector** over **2020–2024**, using **CEPII BACI merchandise trade** and **World Bank WDI**."*

---

## End-to-End Architecture

![End-to-End Cloud & Medallion Architecture](miro/01_end_to_end_architecture.png)

- **Cloud Polyglot Layer (Project Guide p. 9 · Free Tiers / `$0` Local Fallback):**
  - **MongoDB Atlas (Mandatory · LIVE VERIFIED):** `AnanyaCluster` (`M0 Free`, AWS `eu-central-1`) stores all **1,085** World Bank WDI JSON documents across **217 economies** (`2020–2024`) with unique compound index `country_iso3_1_year_1` (`0` duplicates on re-run, 100% value & null parity — see [MongoDB Verification Report](docs/mongodb_verification_report.md)).
  - **Private Amazon S3 (LIVE VERIFIED — `ananya-global-trade-portfolio-2026`, AWS Stockholm `eu-north-1`, `boto3` + `awscrt`):** Block All Public Access ON (all 4 flags `True`), **38 / 38 objects** (`14.75 MB`: `bronze/` 5, `silver/` 3, `quarantine/` 2, `gold/` 28) verified **`AES256`** encrypted with 64-char SHA-256 metadata and **`8 / 8` round-trip SHA-256 download checks passed** (`docs/s3_verification_results.json`). Executed via temporary browser-based AWS CLI login (`AccountFullAccessRole`) with strict Python bucket & prefix guardrails; target least-privilege IAM policy template prepared in `docs/iam_least_privilege_policy.json`.
- **Dual-Engine Medallion Lakehouse (DuckDB `<1s` Locally + Verified Google Colab PySpark Parity):**
  - **Bronze:** Immutable raw landing zone (SHA-256 verified against untouched originals).
  - **Silver + Quarantine:** Explicit CSV quoting (fixing `"China, Hong Kong SAR"` on line 41,425), `×1,000` USD unit standardization, **16 hard validation rules**, and **soft completeness flags** preserving **`S19` Taiwan (`$2,466.04B` 5-yr exports)** via `LEFT JOIN` plus WDI missing GDP (`52`) & internet (`176`) nulls.
  - **Gold Kimball Star Schema & KPI Marts:** Separate Trade (`106,400` rows) & Macro (`1,085` rows) fact grains preventing GDP fan-out, strict `SUM / SUM` Trade Openness, Silver ↔ Gold reconciliation verified in DuckDB & `pytest` (`abs(silver - gold) < $1.00` tolerance; measured diff **`$0.0000`** across **`$108.6734T`**), and Hive `year=YYYY` Parquet cutting single-year scans by **`11.67×`**.
  - **Google Colab PySpark Parity Verified (Executed Notebook Committed):** [Colab_PySpark_Medallion_Mirror.ipynb](notebooks/Colab_PySpark_Medallion_Mirror.ipynb) includes saved Google Colab execution outputs confirming `106,400` Bronze/Silver BACI rows, `1,085` Bronze/Silver WDI rows, `0` quarantined records, `BroadcastHashJoin` physical plans, `$108.6734T` five-year exports (`assert abs(silver_exp - gold_exp) < 1.0` USD tolerance; displayed `$0.00 diff vs Silver`), and `$2,466.04B` Taiwan (`S19`) exports (`assert abs(s19_exp / 1e9 - 2466.04) < 0.5`).
- **Miro Architecture Board (LIVE · ANONYMOUS VIEW VERIFIED):** Three architecture diagrams (`01 – End-to-End Big Data Architecture`, `02 – Kimball Star Schema`, `03 – Data Lineage & Quality`) are live at [Miro Board](https://miro.com/app/board/uXjVEBg1n_Q=/) and visually verified in unauthenticated guest **View only** mode with zero login wall (local 300-DPI PNG/SVG/Mermaid diagrams are also included in `miro/`).
- **Tableau Cloud 3-Dashboard Implementation (LIVE · ALTERNATIVE BI LAYER):** Built and verified 3 interactive dashboards in Tableau Cloud (`1. Executive Overview`, `2. Trade Drivers & Resilience`, `3. Data Quality & Governance`) across 6 fan-out-safe Gold CSV data sources reconciling identically to DuckDB & PySpark (`$108,673.37B` exports, `$0.00` diff, `$2,466.04B` Taiwan `S19`, `42.5%` 5-yr weighted openness, `184` ML clusters, `0` quarantined — verified screenshots in [tableau/screenshots/](tableau/screenshots/) and [TABLEAU_VALIDATION_REPORT.md](tableau/TABLEAU_VALIDATION_REPORT.md)). *(Tableau serves as an alternative visualization layer and does not replace a mandatory Power BI requirement without university approval.)*
- **Power BI Status (Transparent Disclosure):** Complete 3-page Power BI Desktop implementation package is ready in `powerbi/` (12 Gold & DQ CSVs, JSON theme, `SUM/SUM` DAX measures, Power Query M scripts, layout guide, and [Power BI Feasibility & Status](powerbi/POWER_BI_FEASIBILITY_AND_STATUS.md)). Final `.pbix` assembly remains **pending** because macOS does not support Power BI Desktop natively, zero local Windows VMs exist, and the university tenant blocks Microsoft Fabric self-service registration.

---

## Executive BI Dashboard & Verified Findings

> **Live Public Interactive Dashboard (GitHub Pages · Verified Desktop `1440px` & Mobile `414px`, `0` console errors):**  
> **https://ananyaedara30-ui.github.io/global-trade-economic-resilience/**  
> *(Offline fallback copy also included at `dashboard/global_trade_analytics_report.html` — contains derived Gold KPI aggregates only, zero raw datasets or credentials.)*

![Executive Dashboard Overview](docs/screenshots/dashboard_desktop_overview.png)

- **Global Trajectory:** World merchandise exports surged **+41%** from **`$17.16T`** (2020) to a **`$24.18T`** peak (2022) before stabilizing at **`$22.86T`** (`-0.3% YoY` in 2024).
- **Regional Openness (True `SUM / SUM`):** Europe & Central Asia leads both 2024 exports (**`$8.32T`**) and GDP trade openness (**`57.8%`**), closely matched in volume by East Asia & Pacific (**`$8.20T`**, `44.6%`).
- **Sector Drivers & Concentration Risk:** Machinery & Electronics leads at **`27.0%`** world share (`$6.17T`), while Energy & Fuels grew fastest since 2020 (**`+93%`**, `$3.02T`). Diversified digital hubs (`DEU 0.085`, `USA 0.082`, `CHN 0.129`) keep Export HHI `< 0.15`, whereas resource exporters (`SAU`, `NOR`, `ARE`) exceed `0.35`.
- **Day 7 ML Segmentation (`184` economies):** K-Means (`k = 4`, PCA `66.3%` variance) identifies 4 distinct trade archetypes (57 Diversified Digital & Industrial Hubs, 59 Connected Mid-Size Economies, 41 Emerging & Developing Markets, 27 Commodity/Niche Exporters).

---

## Quickstart & Local Reproducibility (`$0` Offline)

> Raw datasets are excluded from Git for repository hygiene; see [Dataset Acquisition & Licensing](docs/dataset_acquisition_and_licensing.md) to place `CEPII_BACI_Trade_2020_2024.csv` and `World_Bank_WDI_2020_2024.json` in the project root.

```bash
# 1. Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Run read-only dataset profiling (preserves original files)
python -m src.pipeline.profile_sources

# 3. Run the complete DuckDB Medallion pipeline (Bronze -> Silver/Quarantine -> Gold)
python -m src.pipeline.run

# 4. Regenerate the offline Executive HTML Dashboard & slide PNG charts
python -m dashboard.build_bi_report

# 5. Export Power BI Page 2 & 3 support CSVs and Day 7 ML Country Clusters
python -m src.utils.export_powerbi_package
python -m src.ml.country_clustering

# 6. Run the full automated verification suite
pytest
```

---

## Complete Portfolio Deliverables Index

| Area | Key Deliverables |
|---|---|
| **Status & Audit** | [FINAL_PROJECT_STATUS.md](docs/FINAL_PROJECT_STATUS.md) · [Assessment Checklist](docs/assessment_checklist.md) |
| **Proposal & Design** | [Project Proposal](docs/project_proposal.md) · [Architecture](docs/architecture.md) · [Medallion & Star Schema](docs/medallion_and_star_schema.md) · [Data Dictionary](docs/data_dictionary.md) · [ADRs 0001–0004](docs/adr/) |
| **Cloud (MongoDB + S3)** | [MongoDB Verification Report](docs/mongodb_verification_report.md) · [MongoDB Demo Queries](docs/mongodb_demo_queries.md) · [Cloud Setup Guide](docs/cloud_setup_guide.md) · [S3-Only IAM Policy](docs/iam_least_privilege_policy.json) |
| **Quality & Governance** | [Source Profile](docs/source_profile_report.md) · [Data Quality Report](docs/data_quality_report.md) · [KPI Glossary](docs/kpi_glossary.md) · [Governance & DPIA-Lite](docs/governance_pack.md) · [Risk Register](docs/risk_register.md) · [Conceptual Q&A](docs/conceptual_qa.md) · [AI-Use Log](docs/ai_use_log.md) · [Dataset Licensing](docs/dataset_acquisition_and_licensing.md) |
| **BI, Tableau, Power BI & Miro** | [Live Interactive Dashboard (GitHub Pages)](https://ananyaedara30-ui.github.io/global-trade-economic-resilience/) · [Tableau 3-Dashboard Report & Screenshots](tableau/TABLEAU_VALIDATION_REPORT.md) · [Power BI 3-Page Package (`pbix` pending)](powerbi/POWER_BI_FEASIBILITY_AND_STATUS.md) · [Miro Architecture Board](https://miro.com/app/board/uXjVEBg1n_Q=/) |
| **ML & PySpark** | [ML Model Card](docs/ml_model_card.md) · [Day 7 ML Notebook](notebooks/Day7_ML_Country_Trade_Clustering.ipynb) · [Executed Colab PySpark Mirror (Saved Outputs)](notebooks/Colab_PySpark_Medallion_Mirror.ipynb) |
| **Presentation, Demo & Viva** | [10-Slide Presentation (.pdf)](presentation/Ananya_Edara_Global_Trade_Presentation.pdf) · [Editable Deck (.pptx)](presentation/Ananya_Edara_Global_Trade_Presentation.pptx) · [Full Speaking Script](docs/presentation_script.md) · [2-Min Emergency Summary](docs/two_minute_emergency_summary.md) · [1-Page Viva Revision Sheet](docs/viva_revision_sheet.md) · [5-Min Live Demo Guide](docs/live_demonstration_guide.md) · [50 Viva Q&As](presentation/viva_50_questions_and_answers.md) |
