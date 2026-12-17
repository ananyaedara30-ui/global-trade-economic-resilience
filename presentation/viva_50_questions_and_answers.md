# 50 Professor Viva Questions & Beginner-Friendly Defense Answers

**Student:** Ananya Edara (`BST-CS4BD-08` — Big Data & Business Intelligence, SRH University)  
**Professor:** Bharadwaj Pulipati  
**Project:** Global Merchandise Trade & Economic Resilience (2020–2024)  
**Repository:** `https://github.com/ananyaedara30-ui/global-trade-economic-resilience`

> Every answer below is grounded in actual verified project outputs so you can defend any technical, architectural, statistical, or governance question calmly and concisely.

---

## Part 1 — Business Problem, Stakeholder Decision & Findings (Q1–Q5)

**Q1. State your business question in one sentence — who is the stakeholder and what decision does this support?**  
*Answer:* To help an **international trade policy and supply-chain analyst** identify **resilient, diversified export markets and single-sector concentration risks**, we measure merchandise exports & imports (USD), YoY growth (%), true `SUM/SUM` trade openness (% of GDP), and HS2 Export HHI by country, region, digital tier, and product sector across `2020–2024` using CEPII BACI and World Bank WDI.

**Q2. What are the three biggest business insights a decision-maker gets from your project?**  
*Answer:* (1) Global exports surged `+41%` from `$17.16T` (2020) to `$24.18T` (2022) before stabilizing at `$22.86T` (`-0.3% YoY` in 2024); (2) **Europe & Central Asia** leads both 2024 exports (`$8.32T`) and GDP trade openness (`57.8%`), while **Machinery & Electronics** leads sector share (`27.0%`, `$6.17T`) and **Energy & Fuels** surged `+93%` since 2020; (3) diversified digital hubs (`USA 0.082`, `DEU 0.085`, `CHN 0.129`) keep HHI `< 0.15`, whereas resource exporters (`SAU`, `NOR`, `ARE`) exceed `0.35`.

**Q3. Why couldn't an analyst just do this in Excel?**  
*Answer:* Five real traps we caught in profiling break spreadsheets: 40 country-name conflicts break VLOOKUPs; thousand-USD vs. USD units cause `1,000×` ratio errors; a naive inner join silently drops Taiwan (`S19`, `$2.47T`); averaging country openness percentages (`AVG`) distorts regional totals; and joining GDP onto 96 HS2 chapters duplicates GDP up to `96×`.

**Q4. Does your dataset really qualify as "Big Data" at ~5.8 MB?**  
*Answer:* By raw **Volume** alone, 5.8 MB fits on a laptop — which is why we right-sized local compute to **DuckDB** (`ADR-0001`). However, it exhibits real **Variety** (customs CSV + semi-structured World Bank REST API JSON with sparse nulls) and **Veracity** (40 name conflicts, `$2.47T` unmatched `S19`, quote-sniffing failures, unit mismatches), and our **executed Google Colab PySpark mirror** proves horizontal scale-out readiness if expanded to full multi-decade HS6 bilateral trade (`> 100 GB`).

**Q5. Why did you use a pre-aggregated country × year × HS2 BACI CSV instead of raw bilateral HS6?**  
*Answer:* Raw bilateral HS6 BACI contains `100M+` exporter × importer × 6-digit product rows. Because our stakeholder decision targets national export scale, trade openness, and sector diversification (HHI) — not bilateral customs tariff lines — aggregating to `96` WCO HS2 chapters (`106,400` rows) preserves **100% of national totals and sector HHI accuracy** while enabling `<1s` local iteration at `$0`.

---

## Part 2 — Data Sources, Profiling Traps & Licensing (Q6–Q10)

**Q6. What exact raw files did you start with, and how did you guarantee they were never altered?**  
*Answer:* `CEPII_BACI_Trade_2020_2024.csv` (`106,400` rows, `9` columns, `5.485 MB`) and `World_Bank_WDI_2020_2024.json` (`1,085` records, `8` fields, `0.303 MB`). Both remain untouched in the project root, archived unchanged in S3 `bronze/`, and verified by SHA-256 checksums (`fe9c221911e9...` and `073708a796a8...`) in `data/bronze/_bronze_manifest.json` and `tests/test_pipeline.py`.

**Q7. Tell me about the real CSV parsing bug you caught during Phase 1 profiling.**  
*Answer:* DuckDB's automatic CSV sniffer samples only the first `20,480` rows. On line **`41,425`**, `"China, Hong Kong SAR"` introduced the first quoted embedded comma, crashing auto-inference. We fixed it permanently by specifying explicit `header=true, delim=',', quote='"', escape='"'` and forcing `hs2_product_chapter` as `VARCHAR` so leading zeros (`'01'..'09'`) are never stripped.

**Q8. Why did you build two reference lookup tables (`country_lookup_iso3.csv` and `hs2_product_lookup.csv`)?**  
*Answer:* Profiling revealed **40 shared ISO-3 codes** with conflicting country names between CEPII and World Bank (e.g., `BOL`: *"Bolivia (Plurinational State of)"* vs. *"Bolivia"*). Conforming all `235` ISO-3 entities and `96` WCO HS2 chapters (grouped into `12` business sectors) ensures clean joins and consistent BI labels across DuckDB, PySpark, HTML, and Power BI.

**Q9. What happened when you measured join-key coverage between BACI and WDI?**  
*Answer:* `208` of `226` BACI entities match WDI (`92.04%` key coverage, `93.01%` row coverage, `89.18%` with valid GDP). Among the `18` unmatched entities, **`S19` (Other Asia, nes / Taiwan)** accounts for **`$2,466.04B` (`$2.47T`)** in 5-year exports (`$531.3B` in 2024). Using `LEFT JOIN` preserved Taiwan transparently instead of silently erasing a semiconductor superpower.

**Q10. Why aren't your raw CSV and JSON datasets pushed to GitHub?**  
*Answer:* Two reasons: **licensing compliance** and **repository hygiene**. CEPII BACI is open academic/research data (citation *Gaulier & Zignago, 2010*) whose terms discourage third-party raw bulk redistribution, and World Bank WDI is `CC-BY-4.0`. Excluding `*.csv`, `*.json` (outside `docs/` & `powerbi/`), and `*.parquet` via `.gitignore` keeps GitHub lightweight (`15.77 MiB`) while `docs/dataset_acquisition_and_licensing.md` provides exact reproduction steps.

---

## Part 3 — Cloud Polyglot Architecture: MongoDB Atlas (Q11–Q15)

**Q11. Why did you keep MongoDB Atlas instead of switching to Amazon DynamoDB?**  
*Answer:* Page 9 of the official **BST-CS4BD-08** project guide explicitly mandates **MongoDB** alongside a cloud object storage bucket (AWS S3). We briefly explored DynamoDB, verified the requirement, cancelled the DynamoDB migration, and documented the decision in `ADR-0004`.

**Q12. Why is MongoDB a natural storage fit for the World Bank WDI dataset?**  
*Answer:* World Bank Indicators REST API v2 natively emits semi-structured JSON documents with nullable macroeconomic attributes (`52` GDP nulls = `4.79%`, `176` internet nulls = `16.22%`). MongoDB stores those exact JSON documents without forcing artificial schemas or silent imputation.

**Q13. How did you prevent duplicate records in MongoDB Atlas, and how did you prove it?**  
*Answer:* Two layers: (1) a **unique compound index** `country_iso3_1_year_1` (`unique: true`) enforced by the database engine, and (2) idempotent bulk upserts (`UpdateOne(..., upsert=True)`). Running the live upload a second time kept the collection count at **exactly `1,085`** (`0` duplicates created), verified later via read-only audit (`docs/mongodb_verification_results.json`).

**Q14. Why did your macOS Python 3.14 MongoDB connection require `certifi`?**  
*Answer:* Standalone python.org builds on macOS do not automatically bind the macOS system certificate store, causing `SSL: CERTIFICATE_VERIFY_FAILED`. Passing `tlsCAFile=certifi.where()` keeps full TLS certificate verification enabled securely rather than disabling SSL.

**Q15. What live MongoDB queries can you run during the viva demonstration?**  
*Answer:* In `docs/mongodb_demo_queries.md`, we prepared 5 ready-to-run queries: total document count (`1,085`), distinct economies (`217`), index verification (`country_iso3_1_year_1`), missingness audit (`gdp_current_usd: null` = `52`; `internet_users_pct: null` = `176`), and top 2024 economies by GDP.

---

## Part 4 — Private Amazon S3, IAM Honesty & FinOps (Q16–Q20)

**Q16. Why use BOTH MongoDB Atlas AND Private Amazon S3 (Polyglot Persistence)?**  
*Answer:* Different data shapes fit different cloud storage families: **MongoDB Atlas** (Document DB) serves indexed JSON queries over World Bank WDI (`1,085` docs), while **Private Amazon S3** (Object Storage) cheaply archives immutable raw files (`bronze/`) and analytical Parquet/CSV outputs (`silver/`, `quarantine/`, `gold/`) at `$0` under Free Plan limits.

**Q17. What exactly is live-verified in your Amazon S3 bucket right now?**  
*Answer:* Private bucket `ananya-global-trade-portfolio-2026` in **AWS Stockholm (`eu-north-1`)**: Block All Public Access = **ON** (all 4 flags `True`), **`38 / 38` objects (`14.75 MB`)** across `bronze/` (`5`), `silver/` (`3`), `quarantine/` (`2`), and `gold/` (`28`), **`38 / 38` SSE-S3 `AES256`** encrypted, **`38 / 38`** carrying 64-character SHA-256 metadata, and **`8 / 8` round-trip SHA-256 download checks passed** (`docs/s3_verification_results.json`).

**Q18. Why is MongoDB Atlas in Frankfurt (`eu-central-1`) while Amazon S3 is in Stockholm (`eu-north-1`)?**  
*Answer:* Both live stores reside inside **European Union AWS regions** on `$0` free allocations (`AnanyaCluster` M0 Free in `eu-central-1`, private S3 bucket in `eu-north-1`). Keeping both in EU regions respects regional hygiene; in a large-scale production deployment with heavy cross-service transfers, co-locating both in a single region would further reduce inter-region egress cost.

**Q19. Be honest about AWS IAM: is least privilege already enforced in AWS IAM right now?**  
*Answer:* **No — and we disclose this transparently.** We authenticated via temporary browser-based AWS CLI login (`ananya-trade-portfolio`, requiring `botocore[crt]` / `awscrt 0.38.0`, zero permanent access keys created), which assumes `AccountFullAccessRole`. Runtime write safety was enforced via strict bucket & prefix guardrails in `src/pipeline/verify_s3_sync.py`, while `docs/iam_least_privilege_policy.json` provides the exact S3-only, zero-wildcard target IAM policy ready for dedicated IAM-role deployment.

**Q20. How did you ensure `$0` cloud spend (FinOps) and zero credential leaks?**  
*Answer:* MongoDB Atlas runs on `M0 Free`, Amazon S3 stores `14.75 MB` on the AWS Free Plan, and `STORAGE_MODE=local` is the offline default so anyone can run the pipeline and CI at `$0`. `.env` is excluded by `.gitignore` (`chmod 600`), permanent AWS access keys were never created, hardcoded personal Atlas usernames/hosts were stripped from `configure_mongodb_password.py`, and GitHub Actions runs an automated secret scanner on every push (`0` hits across full Git history).

---

## Part 5 — Medallion Architecture, Validation & Quarantine (Q21–Q25)

**Q21. Why keep the Bronze layer immutable instead of cleaning files in place?**  
*Answer:* Immutable Bronze acts as a replayable audit trail. Whenever we refine Silver logic (like CSV quoting or lookup harmonization), we re-run `python -m src.pipeline.run` cleanly in `< 1 second` from Bronze without risking corruption of the original source data.

**Q22. What is the difference between your Hard Quarantine Rules and Soft Completeness Flags?**  
*Answer:* **16 Hard Rules** (8 BACI + 8 WDI, e.g. negative trade, year outside `2020–2024`, invalid HS2, population `<= 0`) detect corrupt/impossible records and route them to `data/quarantine/` with a `failed_rules[]` array. **Soft Flags** (`is_gdp_missing`, `is_internet_missing`, `has_wdi_record = FALSE`) preserve real-world statistical gaps without silently deleting valid trade or imputing fake data.

**Q23. Since `0` real production rows failed quarantine, how do you prove Quarantine actually works?**  
*Answer:* `test_quarantine_logic_catches_synthetic_bad_rows` in `tests/test_pipeline.py` injects 3 intentionally corrupt rows (year `1999`, negative exports, reserved HS2 `'77'`, missing ISO-3) alongside 1 valid row and asserts that all 3 bad rows are quarantined with the exact rule labels while the valid row passes into Silver.

**Q24. How did you handle the unit mismatch between BACI and WDI?**  
*Answer:* CEPII BACI reports values in **thousand USD**, whereas World Bank WDI reports GDP in **exact current USD**. In Silver (`transform_silver.py`), we multiply BACI trade values by `1,000.0` into `export_value_usd`, `import_value_usd`, and `total_trade_usd`, verified by `test_unit_standardization_thousand_usd_to_usd`.

**Q25. Why didn't you impute the 52 missing GDP values or 176 missing internet values?**  
*Answer:* Silently imputing GDP or internet penetration for territories like `S19` Taiwan, Venezuela, or 2024 ITU reporting lags would invent fake macroeconomic facts and bias regional openness ratios. Instead, we preserve `NULL`, attach explicit boolean flags, and exclude incomplete territories cleanly from denominator-dependent ratios and K-Means clustering (`ADR-0003`).

---

## Part 6 — Kimball Star Schema, Fan-Out & Parquet Optimization (Q26–Q30)

**Q26. What is the declared grain of each Gold fact table, and why are there TWO fact tables?**  
*Answer:* `fact_trade_country_hs2_year` has grain `1 row per (country_sk, year_sk, product_sk)` (`106,400` rows), while `fact_country_macro_year` has grain `1 row per (country_sk, year_sk)` (`1,085` rows). Separating them prevents **GDP fan-out**: if GDP were stored on the product fact table, summing GDP across `96` HS2 chapters would inflate world GDP up to `96×`. Our automated test `test_no_gdp_duplication_across_hs2_rows` locks 2024 global GDP at exactly **`$110.5T`**.

**Q27. Explain your surrogate keys and Slowly Changing Dimension (SCD) policy.**  
*Answer:* Each dimension uses an integer surrogate key (`country_sk`, `product_sk`, `year_sk`) decoupled from natural keys (`country_iso3`, `hs2_product_chapter`). `dim_country` applies **SCD Type 1** (standardized canonical country names) while annual macro tiers (`income_tier`, `digital_tier`) live on `fact_country_macro_year` so countries can naturally shift tiers year-over-year without rewriting history.

**Q28. Classify your metrics as Additive, Semi-Additive, or Non-Additive.**  
*Answer:* **Additive (`+`):** `export_value_usd`, `import_value_usd`, `total_trade_usd`, `trade_balance_usd`, flow counts (sum safely across country, product, and time). **Semi-Additive (`~`):** `gdp_current_usd`, `population` (sum across countries within 1 year, NOT across multiple years). **Non-Additive (`÷`):** Trade Openness %, YoY Growth %, Export HHI, `gdp_per_capita_usd`, `internet_users_pct` (never averaged across rows — recomputed from underlying numerators & denominators).

**Q29. How much storage and scan efficiency did ZSTD Parquet and Hive partitioning deliver?**  
*Answer:* Converting the `5.485 MB` raw BACI CSV to ZSTD-compressed Parquet shrunk `fact_trade_country_hs2_year.parquet` to **`2.315 MB` (`2.37×` compression)**, and Hive-partitioning by `year=2020..2024` reduced single-year (`year=2024`) read bytes by **`11.67×`** via partition pruning and column pushdown.

**Q30. Why keep both Star Schema fact/dimension tables AND pre-aggregated Gold KPI Marts?**  
*Answer:* Star Schema tables power flexible BI slicing (Power BI / ad-hoc SQL), while pre-aggregated KPI Marts (`mart_country_year_kpis`, `mart_region_year_kpis`, `mart_sector_year_kpis`) guarantee **single-source-of-truth** `SUM/SUM` ratios, HHI, and YoY `LAG()` metrics so every consumer (HTML dashboard, charts, ML, Power BI) displays identical numbers.

---

## Part 7 — Semantic KPIs & Reconciliation Methodology (Q31–Q35)

**Q31. Why is `AVG(country_trade_openness)` mathematically wrong for regional Trade Openness?**  
*Answer:* Averaging percentages gives a tiny island economy with `150%` openness the exact same weight as Germany or the United States. True regional openness must be **`100 × SUM(total_trade_usd WHERE has_valid_gdp) / SUM(gdp_current_usd)`**. In `tests/test_pipeline.py` and `test_ci_offline.py`, we mathematically prove `SUM/SUM` differs sharply from `AVG(ratio)`.

**Q32. Why do you filter the Trade Openness numerator by `WHERE has_valid_gdp`?**  
*Answer:* **Numerator/denominator population alignment!** If you included Taiwan's (`S19`) `$531.3B` trade in the East Asia numerator while Taiwan's GDP is `NULL` in the denominator, you would artificially inflate East Asia's Trade Openness %. Restricting the numerator to countries with valid GDP ensures an apples-to-apples ratio while preserving Taiwan in total export volume KPIs.

**Q33. Explain Export Product Concentration (HHI) and how analysts use it.**  
*Answer:* The Herfindahl-Hirschman Index is `SUM((chapter_export / country_total_export)^2)` across all 96 HS2 chapters, bounded between `1/96 ≈ 0.010` (perfectly diversified) and `1.000` (single-chapter monopoly). Thresholds (`< 0.15` diversified, `0.15–0.25` moderate, `> 0.25` high risk) immediately distinguish resilient hubs (`DEU 0.085`, `USA 0.082`) from hydrocarbon-concentrated exporters (`SAU`, `NOR`, `ARE > 0.35`).

**Q34. How do you verify Silver-to-Gold reconciliation, and what exact tolerance do you enforce?**  
*Answer:* Both DuckDB (`build_gold.py` + `test_silver_to_gold_exact_reconciliation`) and Google Colab PySpark (`Colab_PySpark_Medallion_Mirror.ipynb`) compare summed Silver exports (`$108.6734T`) against Gold totals using a floating-point tolerance of **`abs(silver - gold) < $1.00` USD** (less than 1 dollar across 108.67 trillion dollars — `< 10⁻¹⁴` relative error!). In DuckDB the measured difference is **`$0.0000`**, and in PySpark it prints **`$0.00 diff vs Silver`**.

**Q35. How is Year-over-Year (YoY) export growth calculated without self-joins?**  
*Answer:* Using SQL & Spark **Window Functions** (`LAG(total_exports_usd) OVER (PARTITION BY country_iso3 ORDER BY year)`), returning `NULL` cleanly for baseline year `2020` rather than dividing by zero or hardcoding `0%`.

---

## Part 8 — Dual-Engine Parity: DuckDB vs. Verified Colab PySpark (Q36–Q40)

**Q36. Why did you use DuckDB locally instead of running Apache Spark on your laptop?**  
*Answer:* Following Day 4 §6.4 (*"choose tools by data size, not by fashion"*): on a `5.8 MB` dataset, DuckDB runs the full Medallion pipeline in **`< 1 second`** (`0.84s`) with zero JVM startup overhead. Spinning up local Spark clusters for 5.8 MB adds latency without analytical benefit.

**Q37. Then why did you ALSO build and execute a Google Colab PySpark mirror?**  
*Answer:* To follow the course's **"Middle Path"** (Day 4, Discussion D6.2): prove that the exact same Bronze → Silver/Quarantine → Gold logic is 100% portable to distributed Apache Spark when data grows past single-node memory (`> 100 GB` bilateral HS6 history).

**Q38. What exact results did your executed Google Colab PySpark notebook confirm?**  
*Answer:* Committed with saved outputs in `notebooks/Colab_PySpark_Medallion_Mirror.ipynb`: Bronze & Silver BACI = **`106,400`** rows, Bronze & Silver WDI = **`1,085`** rows, **`0`** quarantined records from both sources, **`BroadcastHashJoin`** confirmed across all 3 lookup joins, five-year exports = **`$108.6734T`** (`< $1.00` tolerance; `$0.00 diff`), Taiwan (`S19`) = **`$2,466.04B`** (`< $0.5B` tolerance), and matching 2024 regional openness (`Europe & Central Asia 57.78%`, `East Asia & Pacific 44.58%`, `North America 19.32%`).

**Q39. Why does `F.broadcast()` matter in Spark, and how did you prove Spark actually used it?**  
*Answer:* Joining a large fact table with small lookup tables (`235` countries, `96` HS2 chapters, `1,085` WDI rows) via a standard SortMergeJoin triggers an expensive network shuffle of the entire fact table. Wrapping small lookups in `F.broadcast()` sends them to every executor in memory. We printed `silver_baci.explain(False)` in Colab and verified three explicit **`BroadcastHashJoin`** operators in the physical plan.

**Q40. If this dataset grew 10,000× to 60 GB of bilateral HS6 flows, what would change in your architecture?**  
*Answer:* The Medallion layers, Star Schema, 16 quality rules, and `SUM/SUM` KPI definitions would stay identical. Only the execution engine would swap from local DuckDB to distributed Spark (EMR / Databricks / Glue) writing ACID Delta Lake or Apache Iceberg tables on S3 with `year` + `hs2` partitioning and Z-ordering.

---

## Part 9 — Executive BI Dashboard, Power BI Feasibility & Miro (Q41–Q45)

**Q41. Why did you build an offline interactive HTML dashboard instead of Streamlit?**  
*Answer:* A self-contained HTML file with bundled Plotly.js opens instantly in any browser with **zero server startup**, works 100% offline during an academic viva, reads exclusively from verified Gold marts, and supports live Year, Region, Sector, and Country filtering.

**Q42. How did you verify the HTML dashboard's visual quality across screen sizes?**  
*Answer:* We ran a live browser QA across **Desktop (`1440px`)**, **Tablet (`900px`)**, and **Mobile (`414px`)** checking for zero JavaScript console errors and zero horizontal overflow, verified interactive Year/Sector/Country/Reset filters, fixed 6 visual polish issues (legend spacing, mobile pill wrapping, rounding parity), and archived screenshots in `docs/screenshots/`.

**Q43. Why is the Power BI `.pbix` file still marked pending, and how did you address it honestly?**  
*Answer:* Power BI Desktop is **Windows x64 only** (no native macOS version exists), and SRH University blocks self-service Microsoft Fabric/Power BI web signup (`powerbi/POWER_BI_FEASIBILITY_AND_STATUS.md`). Rather than fabricating a fake `.pbix`, I built a complete, tested 3-page implementation package (`12` Gold & DQ CSVs, validated JSON theme, `SUM/SUM` DAX measures, Power Query M scripts, and layout spec) ready for ~20-minute assembly on any Windows lab PC.

**Q44. What is on your Miro Architecture Board, and how did you verify its link?**  
*Answer:* The Miro board (`https://miro.com/app/board/uXjVEBg1n_Q=/`) contains all three high-resolution vector diagrams (`01_end_to_end_architecture`, `02_gold_star_schema_er`, `03_data_lineage_flow`) covering all 12 required elements. An unauthenticated HTTP check returned `HTTP 200 OK` with public title `"Global Trade & Economic Resilience – Big Data Architecture"` (no login redirect), and full local PNG/SVG/Mermaid backups are also included in `miro/`.

**Q45. Why does Page 3 of your Power BI specification focus on Data Quality & Governance?**  
*Answer:* Executive dashboards lose trust when stakeholders cannot see data freshness, missingness, or reconciliation status. Page 3 exposes `dq_source_summary.csv`, `dq_validation_rules.csv`, and `dq_reconciliation.csv` (`$0.00` diff badge + `S19` Taiwan safeguard + WDI null counts) directly alongside business KPIs.

---

## Part 10 — Day 7 ML, Governance, CI/CD & Production Roadmap (Q46–Q50)

**Q46. Why did you pick `k = 4` in K-Means when `k = 3` had a slightly higher Silhouette score (`0.327` vs `0.219`)?**  
*Answer:* Centroid inspection showed `k = 4` separated two operationally distinct high-HHI groups that `k = 3` merged together: **27 small commodity/niche exporters** (median exports `$0.19B`, HHI `0.37`, internet `72%`) vs. **41 lower-digital emerging markets** (median exports `$6.0B`, HHI `0.31`, internet `30%`). That stakeholder trade-off is documented transparently in `docs/ml_model_card.md`.

**Q47. Why did you train K-Means in `scikit-learn` instead of Spark MLlib?**  
*Answer:* Following Day 7's **COST principle**: SQL/DuckDB aggregates the 106,400-row trade table into a compact **`184`-row** country feature table (`StandardScaler` across 6 Gold features). Fitting `scikit-learn` on 184 rows takes `< 0.1s` on one CPU with zero Spark shuffle overhead.

**Q48. Since your data has zero PII, why did you still write a DPIA-lite and Ethics Canvas?**  
*Answer:* GDPR personal-data rules do not apply to national trade aggregates, **but non-PII ethical risks still exist**: geopolitical omission bias (`S19` Taiwan excluded from WDI), ITU reporting lag bias (`16.22%` missing internet data concentrated in developing nations), and cloud credential hygiene. Documenting those in `docs/governance_pack.md` prevents stakeholders from misinterpreting missingness as poor performance.

**Q49. How does your GitHub Actions CI workflow pass without raw datasets or cloud secrets?**  
*Answer:* `.github/workflows/ci.yml` runs `tests/test_ci_offline.py` on Python 3.12 (`Run #49960502875` — **GREEN**). It validates `.gitignore` / `.env.example`, IAM & Power BI JSON schemas, `nbformat` v4 validity of both notebooks, 10-slide PPTX structure + speaker notes, synthetic DuckDB `SUM/SUM` math, and zero embedded secrets across all tracked files — completely offline and credential-free.

**Q50. What are the top three honest limitations of your project, and what would you build next?**  
*Answer:* (1) CEPII BACI covers **physical merchandise goods only**, excluding services trade (software, finance, tourism); (2) country × HS2 grain hides specific bilateral dependencies (e.g., *Germany → China*); (3) 2024 ITU internet data has `16.22%` reporting lag. Next steps: add WTO/UN services trade, scale to bilateral HS6 on S3 Iceberg/Delta via PySpark, attach `docs/iam_least_privilege_policy.json` to a dedicated IAM role, assemble the `.pbix` on Windows, and automate monthly ingestion with Airflow/GitHub Actions.
