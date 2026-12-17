# Final Project Status & Handoff Report (`BST-CS4BD-08`)

**Student:** Ananya Edara  
**Module:** `BST-CS4BD-08` — Big Data & Business Intelligence (SRH University)  
**Professor:** Bharadwaj Pulipati  
**Project Title:** Global Merchandise Trade & Economic Resilience (2020–2024)  
**Project Directory:** `~/Downloads/Ananya_Big_Data_Project`  
**Audit Completed:** 2026-12-17  

---

## 1. Completed Tasks (Locally Executed & Verified)

- **Phase 1 — Project Audit & Safe Recovery:** Pre-work local backup saved safely (excluding `.env`/`.venv`); SHA-256 checksums of both original datasets verified unchanged; `.env` locked (`chmod 600`, `STORAGE_MODE=local`, excluded by `.gitignore`); requirement-by-requirement checklist created (`docs/assessment_checklist.md`).
- **Phase 2 — Live MongoDB Atlas Integration (Verified Read-Only Re-Audit):** Connected live to `AnanyaCluster` (`M0 Free`, AWS `eu-central-1`, ping `889.0 ms` initial / `934.7 ms` read-only re-audit with `certifi` TLS); verified all **1,085** World Bank WDI documents (`217` economies, `2020–2024`) in `ananya_big_data_trade.world_bank_wdi_raw`; confirmed unique compound index `country_iso3_1_year_1`; verified **100% field & null parity** (`52` GDP nulls, `176` internet nulls) and **0 duplicates** on repeat upload (`3.87s`); wrote `docs/mongodb_verification_report.md` & `docs/mongodb_demo_queries.md`.
- **Phase 3 — Live Private Amazon S3 Synchronization (`eu-north-1`):** Executed scoped upload via `src/pipeline/verify_s3_sync.py` (`15.3s`, AWS CLI profile `ananya-trade-portfolio` + `botocore[crt]` / `awscrt 0.38.0`) to private bucket `ananya-global-trade-portfolio-2026` (`eu-north-1`, Block All Public Access ON across all 4 flags, AWS Free Plan). Verified **`38 / 38` objects (`14.75 MB` / `14,747,548` bytes)** across `bronze/` (`5`), `silver/` (`3`), `quarantine/` (`2`), and `gold/` (`28`), **`38 / 38` SSE-S3 `AES256`**, **`38 / 38` SHA-256 metadata**, and **`8 / 8` exact round-trip SHA-256 download verifications** (`docs/s3_verification_results.json`). *Honest IAM note:* Live browser login assumed `AccountFullAccessRole` (no permanent keys created); write scoping was enforced in Python (`verify_s3_sync.py`), while `docs/iam_least_privilege_policy.json` documents the target S3-only IAM policy for dedicated IAM-role deployment. Zero DynamoDB or Azure dependencies remain.
- **Phase 4 — End-to-End DuckDB Medallion Pipeline:** Re-ran `src.pipeline.run` (`0.84s`): verified `106,400` BACI rows, `1,085` WDI rows, `×1,000` USD unit conversion, `LEFT JOIN` retention of `S19` Taiwan (`$2,466.04B`), explicit soft null flags, zero GDP fan-out across 96 HS2 chapters (`$110.5T` 2024 GDP), strict `SUM/SUM` regional openness, `$0.0000` Silver ↔ Gold reconciliation across `$108.6734T`, and `11.67×` single-year Hive partition scan reduction.
- **Phase 5 — Executive Interactive HTML Dashboard (LIVE on GitHub Pages + Offline):** Deployed publicly via free GitHub Pages (`gh-pages` branch, `pages build and deployment` Run `#49962349825` `success`) at **https://ananyaedara30-ui.github.io/global-trade-economic-resilience/** (`HTTP 200 OK`, derived Gold aggregates only, zero raw datasets or credentials). Visually & functionally verified online across Desktop (`1440×900`) and Mobile (`414×896`) with `0` console errors, `0` horizontal overflow, and verified Year (`2022 → $24.18T`), Region, and `Reset Filters` interactivity, alongside the 100% offline local file `dashboard/global_trade_analytics_report.html` and 5 slide PNG charts.
- **Phase 6 — Power BI Package & Live Tableau Cloud 3-Dashboard Implementation:** Exported all 12 Gold & Data-Quality CSVs (`data/gold/bi_csv/`), custom JSON theme (`global_trade_theme.json`), `SUM/SUM` DAX measures, Power Query M scripts, layout guide, and platform feasibility report (`powerbi/POWER_BI_FEASIBILITY_AND_STATUS.md` — `.pbix` remains **pending** Windows access). Additionally built and verified **3 live interactive Tableau Cloud dashboards** (`1. Executive Overview`, `2. Trade Drivers & Resilience`, `3. Data Quality & Governance`) reconciling identically to DuckDB & PySpark (`$108,673.37B` exports, `$0.00` diff, `$2,466.04B` Taiwan `S19`, `42.5%` weighted openness, `184` ML clusters, `0` quarantined) with verified screenshots saved in `tableau/screenshots/` and full report in `tableau/TABLEAU_VALIDATION_REPORT.md` *(note: local `.twbx`/`.pdf` download requires 1 click in Chrome due to webview blob-download sandbox limitation; Tableau is an alternative BI layer and does not replace mandatory Power BI without university approval)*.
- **Phase 7 — Miro Architecture Board (`https://miro.com/app/board/uXjVEBg1n_Q=/` — LIVE & ANONYMOUS VIEW VERIFIED):** Generated 3 visually verified 300-DPI PNG + vector SVG diagrams covering all 12 required elements (`01_end_to_end_architecture`, `02_gold_star_schema_er`, `03_data_lineage_flow`), Mermaid source (`architecture_diagrams.mmd`), and uploaded all three frames onto the Miro board — visually verified in an unauthenticated guest browser session in **View only** mode with zero login wall.
- **Phase 8 — Day 7 ML & Executed Google Colab PySpark Parity (Saved Outputs Committed):** Re-ran K-Means clustering (`184` economies → `4` archetypes, Silhouette `0.2185` / `k=3` peak `0.3272`, PCA `66.3%`, Model Card `docs/ml_model_card.md`). Executed `notebooks/Colab_PySpark_Medallion_Mirror.ipynb` end-to-end in Google Colab and committed the executed notebook with saved cell outputs (`nbformat` v4 validated, `0` secrets/PII). Verified Spark–DuckDB parity via programmatic assertions: Bronze/Silver BACI **`106,400`** rows, Bronze/Silver WDI **`1,085`** rows, **`0`** quarantined records from both sources, **`BroadcastHashJoin`** confirmed in physical plan, five-year exports **`USD 108.6734 trillion`** (`assert abs(silver_exp - gold_exp) < 1.0` USD tolerance; printed `$0.00 diff vs Silver`), Taiwan (`S19`) exports **`USD 2,466.04 billion`** (`assert abs(s19_exp / 1e9 - 2466.04) < 0.5`), and matching 2024 regional `SUM/SUM` openness (Europe & Central Asia `57.78%`, East Asia & Pacific `44.58%`, North America `19.32%`).
- **Phase 9 — Full Academic Documentation Pack:** Completed `README.md`, `project_proposal.md`, `data_dictionary.md`, `medallion_and_star_schema.md`, `dataset_acquisition_and_licensing.md`, `source_profile_report.md`, `data_quality_report.md`, `kpi_glossary.md`, `governance_pack.md`, `risk_register.md`, `conceptual_qa.md`, `ai_use_log.md`, and ADRs `0001–0004` with accurate academic references.
- **Phase 10 — Final Academic Presentation, Speaking Script, Revision Sheet, Live Demo & 50 Viva Q&As:** Built editable 10-slide widescreen PowerPoint deck ([Ananya_Edara_Global_Trade_Presentation.pptx](../presentation/Ananya_Edara_Global_Trade_Presentation.pptx)) + final exported PDF ([Ananya_Edara_Global_Trade_Presentation.pdf](../presentation/Ananya_Edara_Global_Trade_Presentation.pdf), `2.83 MiB`), full word-for-word 12.5-minute speaking script (`docs/presentation_script.md`), 1-page printable viva revision sheet (`docs/viva_revision_sheet.md`), 5-minute offline-safe live demonstration runbook (`docs/live_demonstration_guide.md`), Power BI platform feasibility record (`powerbi/POWER_BI_FEASIBILITY_AND_STATUS.md`), and **50 Professor Viva Q&As** (`presentation/viva_50_questions_and_answers.md`).
- **Phase 11 — Public GitHub Publication & Green GitHub Actions CI:** Published repository live at `https://github.com/ananyaedara30-ui/global-trade-economic-resilience` (public, `main` branch, `0` excluded leaks, `0` secret/PII hits). Verified GitHub Actions CI (`Portfolio CI (Offline Data-Free & Credential-Free Tests)`, Run `#49960502875`) **PASSED GREEN** on Python 3.12 without raw datasets or cloud credentials.

---

## 2. Partially Completed / Pending Manual Items (Honest Status)

1. **Power BI Desktop `.pbix` Assembly (PENDING):** Complete 3-page implementation package (Gold & DQ CSVs, JSON theme, `SUM/SUM` DAX measures, Power Query M scripts, layout guide) is **100% ready** in `powerbi/`. Final `.pbix` assembly remains pending because **macOS does not support Power BI Desktop natively** and **the university tenant blocks Microsoft Fabric self-service registration**.
2. **AWS IAM Least-Privilege Role Enforcement (OPTIONAL HARDENING):** Live S3 sync succeeded using temporary browser-based `AccountFullAccessRole` (no permanent keys created) with Python bucket/prefix guardrails; attaching `docs/iam_least_privilege_policy.json` to a dedicated S3-only IAM role remains a target production hardening step.

---

## 3. Remaining Pending Manual Items

| # | Manual Task | Est. Time | Status / Reason |
|---:|---|---:|---|
| **1** | Assemble the 3-page `.pbix` on a Windows PC / university lab using `powerbi/` package | ~20–25 min | macOS unsupported; university blocks Microsoft Fabric self-service |
| **2** | *(Optional hardening)* Attach `docs/iam_least_privilege_policy.json` to a dedicated S3-only IAM role | ~10 min | Live AWS login currently uses `AccountFullAccessRole` browser session |

**Total Estimated Remaining Manual Work:** ~35–45 minutes (all mechanical uploads/reviews — zero coding or cloud storage setup left!).

---

## 4. Actual Automated Test Results (Distinguishing Mocked vs. Live)

- **Full Local `pytest` Suite:** **`23 passed`** (`0` failed, `0` skipped):
  - `tests/test_pipeline.py` (**13/13 PASSED — Real Local Data**): security config, `.gitignore`, Bronze SHA-256 match, 235/96 lookups, Silver row conservation & 0 dups, `×1,000` USD conversion, `S19` Taiwan `$2.47T` preservation, synthetic Quarantine catching, Gold Star Schema & Hive partitions, `$0.00` Silver↔Gold reconciliation, `SUM/SUM` openness proof, **zero GDP duplication across HS2 rows (`$110.5T`)**, HHI bounds & BI CSVs.
  - `tests/test_cloud_integration.py` (**3/3 PASSED — Mocked Offline Unit Tests**): mocked MongoDB duplicate prevention & 1,085-record parity, mocked S3 AES-256 + SHA-256 Bronze archive & Gold export parity, real S3-only IAM JSON & credential hygiene check.
  - `tests/test_phase7_extensions.py` (**2/2 PASSED — Real Gold ML + Format Check**): verified 184 clustered economies & 4 archetypes (excluding `S19` transparently) + `nbformat` v4 validation of both notebooks.
  - `tests/test_ci_offline.py` (**5/5 PASSED — GitHub Actions CI Suite**): `.gitignore`/`.env.example`, IAM & Power BI theme JSON, notebooks & 10-slide PPTX + speaker notes, synthetic `SUM/SUM` check, **zero embedded secrets across all tracked files**.

---

## 5. Live Cloud Connection Status

| Cloud Service | Status | Evidence |
|---|---|---|
| **MongoDB Atlas (`AnanyaCluster`, M0 Free, AWS `eu-central-1`)** | **LIVE & VERIFIED** | `docs/mongodb_verification_results.json` + read-only re-audit (`934.7 ms` ping, `1,085` docs, `217` economies, `[2020..2024]`, unique index `country_iso3_1_year_1`, exact null parity, `0` duplicates on 2nd run) |
| **Private Amazon S3 (`ananya-global-trade-portfolio-2026`, AWS `eu-north-1`, Free Plan)** | **LIVE & VERIFIED** | `docs/s3_verification_results.json` (`15.3s`, `38 / 38` objects / `14.75 MB` across `bronze/` 5, `silver/` 3, `quarantine/` 2, `gold/` 28; Block Public Access ON; `38 / 38` `AES256`; `8 / 8` round-trip SHA-256 verified) |

---

## 6. Dataset Validation Results (Untouched Originals)

- **`CEPII_BACI_Trade_2020_2024.csv`:** SHA-256 `fe9c221911e96b8a2d2f93efac2a17c2640204f1679e3cfe9f18566338415a92` · `106,400` rows · `226` entities · `96` HS2 chapters · `0` nulls · `0` duplicates · `$108.6734T` 5-yr exports (exact `$0.0000` reconciliation).
- **`World_Bank_WDI_2020_2024.json`:** SHA-256 `073708a796a899d6e900bb88e4ea96538bd75907c30714c768d396e2aae04596` · `1,085` records · `217` economies · `0` duplicates · `52` GDP nulls (4.79%) & `176` internet nulls (16.22%) flagged transparently.
- **Join Coverage:** `208/226` BACI countries (`92.04%` keys, `93.01%` rows, `89.18%` with valid GDP); `S19` Taiwan (`$2,466.04B`) preserved via `LEFT JOIN`.

---

## 7. Professor Requirement Checklist & File Locations

- Full requirement-by-requirement audit: `docs/assessment_checklist.md`
- Core code: `src/pipeline/`, `src/utils/`, `src/ml/`
- Tests & CI: `tests/test_pipeline.py`, `tests/test_cloud_integration.py`, `tests/test_phase7_extensions.py`, `tests/test_ci_offline.py`, `.github/workflows/ci.yml`
- BI & Visuals: `dashboard/global_trade_analytics_report.html`, `dashboard/charts/01..05_*.png`, `docs/screenshots/*.png`
- Power BI & Miro: `powerbi/` (theme, DAX, M scripts, guide) + `data/gold/bi_csv/` (11 CSVs); `miro/` (3 PNG+SVG diagrams, Mermaid, guide)
- Presentation & Viva: `presentation/Ananya_Edara_Global_Trade_Presentation.pptx`, `presentation/viva_30_questions_and_answers.md`, `docs/presentation_script.md`
- Notebooks: `notebooks/Day7_ML_Country_Trade_Clustering.ipynb`, `notebooks/Colab_PySpark_Medallion_Mirror.ipynb`
- Full Academic Docs: `README.md`, `docs/project_proposal.md`, `docs/data_dictionary.md`, `docs/medallion_and_star_schema.md`, `docs/dataset_acquisition_and_licensing.md`, `docs/architecture.md`, `docs/adr/0001..0004`, `docs/source_profile_report.md`, `docs/data_quality_report.md`, `docs/kpi_glossary.md`, `docs/governance_pack.md`, `docs/risk_register.md`, `docs/conceptual_qa.md`, `docs/ml_model_card.md`, `docs/ai_use_log.md`, `docs/mongodb_verification_report.md`, `docs/mongodb_demo_queries.md`, `docs/cloud_setup_guide.md`.

---

## 8. Known Limitations

1. CEPII BACI measures **merchandise (physical goods) only** — excludes trade in services.
2. Pre-aggregated country × year × HS2 grain answers national & sector diversification questions but not bilateral partner-to-partner flows (e.g., *Germany → USA*).
3. World Bank WDI has 2024 ITU internet reporting lags (16.22% nulls) and omits `S19` Taiwan (42 incomplete territories excluded from ML clustering rather than imputed).
4. Windows Power BI `.pbix` assembly (blocked by macOS + university Microsoft Fabric restriction), Miro anonymous-viewing check (`uXjVEBg1n_Q=/`), and optional AWS IAM role scoping remain as listed above.

---

## 9. Exact Commands

```bash
# Always start by activating the project environment:
cd ~/Downloads/Ananya_Big_Data_Project
source .venv/bin/activate

# 1. Re-verify everything locally anytime (runs in ~2 seconds):
python -m src.pipeline.run
pytest

# 2. (Optional) Re-sync or audit Private Amazon S3 (`eu-north-1`) whenever your AWS CLI session is active:
python -m src.pipeline.verify_s3_sync

# 3. Open your interactive offline HTML dashboard in the browser:
open dashboard/global_trade_analytics_report.html

# 4. Open your editable 10-slide PowerPoint presentation (export PDF via File -> Export):
open presentation/Ananya_Edara_Global_Trade_Presentation.pptx

# 5. When ready to publish to GitHub (ONLY after your final review!):
git init -b main
git status   # Confirm .env, .venv/, and data/ are NOT listed!
git add .
git commit -m "Initial portfolio release: Global Trade & Economic Resilience (BST-CS4BD-08)"
```
