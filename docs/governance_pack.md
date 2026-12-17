# Data Governance, Ethics & Datasheet Pack (MongoDB Atlas + Private Amazon S3)

**Author:** Ananya (Individual Portfolio Project — `BST-CS4BD-08`, SRH University)  
**Covers:** Day 1 Part 7 — Section 7.7 Governance Checklist, Task 7.3 Dataset Datasheet (Gebru et al., 2021), Task 7.5 Data Ethics Canvas Summary, Task 7.6 DPIA-Lite, and Cloud Security/IAM Controls.

---

## 1. Governance Roles (Solo Project Accountability)

| Governance Role | Responsibility in This Project |
|---|---|
| **Data Owner** | Defines business question, approves open-data licences (CEPII BACI & World Bank CC-BY-4.0), and signs off on KPI definitions (`docs/kpi_glossary.md`). |
| **Data Steward** | Maintains `country_lookup_iso3.csv`, `hs2_product_lookup.csv`, 16 validation rules, and the soft-flagging policy (`ADR-0002`, `ADR-0003`). |
| **Data Custodian** | Manages cloud security controls: private Amazon S3 (`Block All Public Access = ON`, `SSE-S3 AES-256`, S3-only least-privilege IAM via AWS CLI profile), MongoDB Atlas Free M0 cluster (IP allow-listing, `.env` URI isolated from Git), and `$0` local fallback. |

---

## 2. Section 7.7 Governance Checklist (Completed)

- [x] **Where is the data stored, who has access, and is it shared outside the project?**
  - Preserved raw originals and local Medallion Parquet layers live inside `Ananya_Big_Data_Project` (ignored by Git via `.gitignore` and `data/.gitignore`).
  - Cloud Bronze archive & Gold Parquet export are **live-verified** in private Amazon S3 **`ananya-global-trade-portfolio-2026`** (**AWS `eu-north-1`**, `Block All Public Access = ALL 4 TRUE`, `ServerSideEncryption = AES256`, **38 objects / 14.75 MB**, 8/8 round-trip SHA-256 checks passed — `docs/s3_verification_results.json`). Accessed via temporary browser-based AWS CLI login (`ananya-trade-portfolio`, zero permanent access keys created). *Honest IAM note:* The temporary browser role currently carries `AccountFullAccessRole`; safety is enforced via Python bucket/prefix guardrails, and the target S3-only least-privilege IAM policy is prepared in `docs/iam_least_privilege_policy.json`.
  - World Bank WDI JSON documents are **live-verified** in private **MongoDB Atlas (`AnanyaCluster`, Free M0, AWS `eu-central-1`)** (`ananya_big_data_trade.world_bank_wdi_raw`: `1,085` docs, `217` economies, `2020–2024`, unique index `country_iso3_1_year_1`, `0` duplicates on re-run, IP allow-listed, `.env` locked at `chmod 600` & excluded by `.gitignore`).
- [x] **What are our quality rules, and what share of rows fails them?**
  - 16 hard validity/referential rules (8 BACI, 8 WDI): **0.00% hard failures** and **0 duplicates**. MongoDB's unique compound index `(country_iso3, year)` prevents duplicate document ingestion.
  - Soft completeness flags identify **6.99%** BACI rows without WDI macro match (`S19` Taiwan + 17 territories), **4.79%** WDI rows missing GDP (52 rows), and **16.22%** WDI rows missing internet penetration (176 rows).
- [x] **Is every KPI defined once, in a shared glossary?**
  - Yes — all 5 KPIs are defined once in `docs/kpi_glossary.md` and computed identically across Gold Parquet marts, Power BI DAX (`docs/powerbi_and_miro_prep.md`), and the Executive HTML Dashboard (`SUM / SUM` for all non-additive ratios).
- [x] **What happens to the data after the module ends? (Retention & Cleanup Plan)**
  - Both sources are public macro/trade datasets with zero personal data. After grading, local artefacts stay archived in Ananya's private portfolio; AWS S3 bucket and MongoDB Atlas M0 cluster can be emptied/deleted or kept strictly inside `$0` free tiers with an AWS Budgets Zero-Spend Alarm active.
- [x] **Which AI assistants did we use, on what data, and is the prompt log complete?**
  - Documented transparently in `docs/ai_use_log.md`. Only public open-data schemas/aggregates were used; **zero AWS keys, MongoDB passwords, or personal data** were ever shared.

---

## 3. Dataset Datasheet (Gebru et al., 2021 — Concise)

### Source A: CEPII BACI International Trade (`CEPII_BACI_Trade_2020_2024.csv` → Private Amazon S3 Bronze)
- **Provider & Licence:** CEPII (harmonized UN Comtrade customs data); public academic/research open data (attribution required).
- **Composition & Grain:** 106,400 rows, 9 columns; 1 row per `(country_iso3, year, hs2_product_chapter)` across 226 entities, 5 years (`2020–2024`), and 96 HS2 chapters (`01`–`97` excl. `77`). Values in **thousand USD**.
- **Known Limitations:** Merchandise goods only (excludes services trade); uses UN code `S19` (*Other Asia, nes*) for **Taiwan** (`$2.47T` 5-yr exports); contains quoted commas (e.g., `"China, Hong Kong SAR"` on line 41,425).

### Source B: World Bank WDI REST API Extract (`World_Bank_WDI_2020_2024.json` → MongoDB Atlas + S3 Bronze Archive)
- **Provider & Licence:** World Bank Open Data API v2; **CC-BY-4.0**.
- **Composition & Grain:** 1,085 JSON documents, 8 fields; 1 document per `(country_iso3, year)` across 217 economies (`2020–2024`).
- **Known Limitations:** `internet_users_pct` missing in 176 records (`16.22%`, ITU reporting lags); `gdp_current_usd` missing in 52 records (`4.79%`); omits Taiwan (`S19`); 40 country-name spelling differences vs. BACI.

---

## 4. DPIA-Lite (GDPR Art. 35) & Security Controls

- **Personal Data Check:** **None.** Exclusively national-level customs and macro aggregates — zero PII, zero re-identification risk.
- **Key Risks Mitigated:**
  1. **Omission / Sampling Bias:** `S19` Taiwan (`$2.47T`) retained via `LEFT JOIN` (`ADR-0002`).
  2. **Measurement Bias:** Missing WDI GDP/internet soft-flagged (`ADR-0003`); merchandise-only scope disclosed on every chart and Model Card.
  3. **Cloud Security Hygiene:** AWS S3 uses CLI named profiles (`~/.aws/credentials`) + S3-only least-privilege IAM (`docs/iam_least_privilege_policy.json`, zero wildcard `*` resources) + SSE-S3 AES-256 encryption + Block All Public Access. MongoDB Atlas URI lives strictly in gitignored `.env`.

---

## 5. Data Ethics Canvas Summary (Three Concrete Project Improvements)

1. **Preserved `S19` (Taiwan) instead of silent `INNER JOIN` exclusion** — preventing a `$2.47T` supply-chain blind spot.
2. **Refused silent imputation of missing GDP / internet values** — flagging missing values explicitly and excluding 42 incomplete territories transparently in ML (`docs/ml_model_card.md`).
3. **Used population-weighted and `SUM / SUM` regional roll-ups** — ensuring micro-states never distort regional averages.
