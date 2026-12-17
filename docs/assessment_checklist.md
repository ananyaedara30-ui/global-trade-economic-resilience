# Requirement-by-Requirement Assessment Checklist (`BST-CS4BD-08`)

**Student:** Ananya Edara  
**Module:** Big Data & Business Intelligence (`BST-CS4BD-08`, SRH University · Professor: Bharadwaj Pulipati)  
**Project:** Global Merchandise Trade & Economic Resilience (2020–2024)  

---

## Master Audit Against Lecture Notes (Days 1–7) & Professor's Project Guide

| # | Course / Project Guide Requirement | Source Reference | Status | Artifact / Evidence |
|---:|---|---|---|---|
| **1** | Specific stakeholder-driven business question (`stakeholder`, `decision`, `metric`, `dimensions`, `period`, `sources`) | Day 4 §6.2; Day 1 Task 5.6 | **Complete** | `docs/project_proposal.md`, `docs/risk_register.md`, `README.md` |
| **2** | At least two heterogeneous data sources downloaded, profiled, licence-checked, join-key coverage measured | Day 4 §6.3, C6.1, C6.3 | **Complete** | `docs/source_profile_report.md` (BACI CSV 106,400 rows + WDI JSON 1,085 records; 92.04% country coverage) |
| **3** | Mandatory **MongoDB** NoSQL cluster storing semi-structured JSON with duplicate prevention | Project Guide p. 9; Days 5–6 Part 1 | **Complete (Live Verified)** | `AnanyaCluster` (M0 Free, `eu-central-1`), `1,085` docs, unique index `country_iso3_1_year_1`, `0` duplicates on re-run (`docs/mongodb_verification_report.md`) |
| **4** | Cloud Object Storage (**Private Amazon S3**) archiving raw Bronze & exporting Gold Parquet via `boto3` + IAM | Project Guide p. 9; Days 5–6 Part 3 | **Live Verified (`eu-north-1`); IAM Hardening Optional** | `ananya-global-trade-portfolio-2026` (`eu-north-1`): **38/38 objects (14.75 MB)** `AES256` + 8/8 round-trip SHA-256 checks (`docs/s3_verification_results.json`); target IAM template in `docs/iam_least_privilege_policy.json` |
| **5** | Medallion architecture (`Bronze → Silver + Quarantine → Gold`) with untouched Bronze & reproducible 1-command run | Day 4 Parts 2, 4, 5 (§5.3–5.4) | **Complete** | `src/pipeline/run.py` (`0.7–0.9s`), `data/bronze/_bronze_manifest.json` (SHA-256 verified) |
| **6** | Explicit data-quality rules, Quarantine table with `failed_rules[]`, soft-flagging missing values & auto-generated Quality Report | Day 4 §5.3 | **Complete** | 16 hard rules + synthetic quarantine test + soft flags (`S19` Taiwan `$2.47T` preserved; WDI nulls flagged), `docs/data_quality_report.md` |
| **7** | Kimball Star Schema with declared grain, conformed dimensions, surrogate keys, SCD policy & Silver ↔ Gold reconciliation | Day 2 Part 2; Day 4 §5.3 | **Complete** | 3 dims + 2 facts + 3 KPI marts; `$0.0000` diff across `$108.6734T`; `docs/medallion_and_star_schema.md` |
| **8** | Columnar Parquet compression + Hive partitioning + measured scan reduction | Day 2 Part 4 | **Complete** | ZSTD Parquet (`2.37×` smaller); `year=2024/` partition (`11.67×` less scan) |
| **9** | Semantic Layer & KPI Glossary with non-additive `SUM / SUM` ratios (never `AVG(ratio)`) & no GDP fan-out duplication | Day 1 Part 5; Days 5–6 Parts 4–6 | **Complete** | `docs/kpi_glossary.md`, `tests/test_pipeline.py` (`SUM/SUM` & anti-GDP-duplication tests) |
| **10** | Executive Interactive HTML Dashboard reading strictly from Gold (responsive, offline, 8/8 checklist) | Days 5–6 Parts 5–6 | **Complete** | `dashboard/global_trade_analytics_report.html` (QA'd at 1440px, 900px, 414px) + 5 PNG charts |
| **11** | Required **Power BI Desktop** Dashboard (3 pages: Executive, Trade Drivers, Data Quality & Governance) | Project Guide; Days 5–6 Part 6 | **Package Complete; `.pbix` Pending (macOS unsupported & university blocks Fabric self-service)** | `powerbi/` (Gold CSVs incl. DQ tables, `global_trade_theme.json`, `dax_measures.dax`, `power_query_m_scripts.pq`, 3-page layout guide) |
| **12** | **Miro Architecture Board** (12 required architecture elements, ER & lineage diagrams) | Project Guide; Day 4 §6.4 | **Complete (Live & Anonymous View-Only Verified)** | [Miro Board](https://miro.com/app/board/uXjVEBg1n_Q=/) (3 frames visually verified in unauthenticated guest view) + local `miro/` (300-DPI PNG + SVG + Mermaid) |
| **13** | Architecture Decision Records (ADRs), Premortem Risk Register, MoSCoW, Heilmeier Test | Day 4 §6.2, §6.4–6.5, §6.8 | **Complete** | `docs/adr/0001..0004`, `docs/risk_register.md`, `docs/project_proposal.md` |
| **14** | Governance Pack, Dataset Datasheets (Gebru et al.), DPIA-lite, Ethics Canvas, AI-Use Log | Day 1 Part 7 (§7.7, Tasks 7.3–7.6) | **Complete** | `docs/governance_pack.md`, `docs/ai_use_log.md` |
| **15** | Day 2 Conceptual Portfolio Q&A (8 open questions grounded in project numbers) | Day 2 `index.html` | **Complete** | `docs/conceptual_qa.md` |
| **16** | Optional Day 7 ML Extension + Model Card (Mitchell et al., 2019) | Day 1 §7.11; Day 7 | **Complete** | `src/ml/country_clustering.py`, `docs/ml_model_card.md`, `05_ml_country_trade_clusters.png`, `notebooks/Day7_ML_Country_Trade_Clustering.ipynb` |
| **17** | Optional Google Colab PySpark Scale-Out Mirror | Day 3; Day 4 D6.2 | **Executed & Parity Verified (Saved Outputs Committed)** | Executed `notebooks/Colab_PySpark_Medallion_Mirror.ipynb` (`nbformat` v4) with saved outputs: `106,400` BACI, `1,085` WDI, `0` quarantined, `BroadcastHashJoin`, `$108.6734T` (`abs(silver - gold) < $1.00` tolerance; `$0.00` displayed), `$2,466.04B` Taiwan (`< $0.5B` tolerance) |
| **18** | Final Academic Presentation (10 slides `.pptx`, final `.pdf`, speaker notes, script, 30 viva Q&As) | Day 1 §5.9; Day 4 §6.6 | **Complete (`.pptx` + `.pdf` in `presentation/`)** | `presentation/Ananya_Edara_Global_Trade_Presentation.pdf`, `presentation/Ananya_Edara_Global_Trade_Presentation.pptx`, `presentation/viva_30_questions_and_answers.md`, `docs/presentation_script.md` |
| **19** | GitHub Readiness (`.gitignore`, secret/PII audit, licensing, CI workflow; no premature push) | Day 1 §7.13; Day 4 C6.2 | **Pre-Publication Audit Complete (Awaiting Approval to Push)** | `.gitignore`, `.github/workflows/ci.yml`, `docs/dataset_acquisition_and_licensing.md`, `23/23 pytest` |
