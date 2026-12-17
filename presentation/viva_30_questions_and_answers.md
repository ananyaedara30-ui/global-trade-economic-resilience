# 30 Professor Viva / Defense Questions & Beginner-Friendly Answers

**Student:** Ananya Edara (`BST-CS4BD-08` — Big Data & Business Intelligence, SRH University)  
**Project:** Global Merchandise Trade & Economic Resilience (2020–2024)

Use this guide to confidently defend every architectural, data-engineering, BI, ML, and governance choice in your viva.

---

## Section A — Business Problem, Data & Scoping (Q1–Q5)

**Q1. What is your exact business question and who makes a decision with it?**  
*Answer:* An international trade policy and supply-chain analyst needs to decide which export markets are structurally resilient versus overly dependent on one sector. We measure merchandise exports/imports (USD), YoY growth, true `SUM/SUM` trade openness (% of GDP), and HS2 export concentration (HHI) across 2020–2024 using CEPII BACI and World Bank WDI.

**Q2. Is your 5.8 MB dataset actually "Big Data" by the functional definition?**  
*Answer:* By volume alone, 5.8 MB fits comfortably on one laptop — which is why we chose DuckDB rather than an expensive cluster (`ADR-0001`). However, it exhibits real **Variety** (heterogeneous CSV customs data + semi-structured World Bank REST API JSON with sparse nulls) and **Veracity** challenges (40 country-name conflicts, `$2.47T` unmatched `S19` Taiwan, unit mismatches, and CSV quote-sniffing failures). And our Colab PySpark mirror shows how the exact same design scales if expanded to full multi-decade HS6 bilateral trade (`> 100 GB`).

**Q3. Why did you use an aggregated Country × Year × HS2 BACI file instead of raw bilateral HS6 rows?**  
*Answer:* Raw bilateral HS6 BACI has tens of millions of exporter × importer × 6-digit product rows per year. Our stakeholder decision asks about national export scale, trade openness (% of GDP), and sector diversification (HHI) — not bilateral tariff-line customs clearance. Aggregating to 96 HS2 chapters preserves 100% of national totals and sector concentration accuracy while keeping local iteration fast (`0.72s`) and `$0`.

**Q4. What was the biggest data quality trap you discovered during profiling?**  
*Answer:* Two huge traps: (1) `S19` (*Other Asia, nes* — Taiwan) is missing from World Bank WDI yet accounts for **\$2,466.04 billion (\$2.47T)** in 5-year exports — a naive `INNER JOIN` would silently erase it; (2) DuckDB's CSV auto-sniffer failed on line 41,425 (`"China, Hong Kong SAR"`) because the first 20,480 sampled rows had no quoted commas. We fixed it with explicit `quote='"'`, `escape='"'`, and `hs2_product_chapter='VARCHAR'`.

**Q5. Why did you create `country_lookup_iso3.csv` instead of joining on `country_name`?**  
*Answer:* Phase 1 profiling proved that **40 shared ISO-3 codes** have different country spellings between BACI and WDI (e.g., `BOL`: *"Bolivia (Plurinational State of)"* vs. *"Bolivia"*). Joining on ISO-3 and conforming names in a 235-row master lookup guarantees clean joins and consistent dashboard labels.

---

## Section B — Cloud Architecture: MongoDB Atlas & Amazon S3 (Q6–Q11)

**Q6. Why use BOTH MongoDB Atlas AND Amazon S3 (Polyglot Persistence)?**  
*Answer:* Different data shapes fit different storage families (Days 5–6): **MongoDB Atlas** (Document Store, mandatory per page 9 of the project guide) naturally stores semi-structured World Bank WDI JSON with nullable fields (`internet_users_pct` 16.2% null) and supports fast indexed JSON queries; **Private Amazon S3** (Object Storage) is built for durable, cheap immutable bulk files (`bronze/` raw archive + `gold/` Parquet lakehouse export).

**Q7. How did you prevent duplicate documents when uploading to MongoDB Atlas?**  
*Answer:* Two safeguards: (1) we created a **unique compound index** `country_iso3_1_year_1` (`unique: true`) in MongoDB Atlas, and (2) we used idempotent bulk upserts (`UpdateOne(..., upsert=True)`). We proved it live on `AnanyaCluster`: running the upload a second time kept the document count at **exactly 1,085** (`0` duplicates created).

**Q8. Why are MongoDB Atlas in Frankfurt (`eu-central-1`) and Amazon S3 in Stockholm (`eu-north-1`)?**  
*Answer:* Both live cloud stores reside inside **European Union AWS regions** on `$0` free allocations (`AnanyaCluster` M0 Free in `eu-central-1`, private S3 bucket `ananya-global-trade-portfolio-2026` in `eu-north-1`). Keeping both within EU AWS regions aligns with European data-residency hygiene; for a large-scale production deployment with heavy cross-service transfers, co-locating both in one region would further minimize cross-region egress fees (Days 5–6 *FinOps*).

**Q9. How do you keep AWS and MongoDB credentials secure — and is IAM least privilege already enforced live?**  
*Answer:* `.env` is excluded by `.gitignore` and locked to `chmod 600` (owner-only), and our automated `pytest` CI scanner verifies zero leaked secrets across all tracked files. For AWS S3, we **never** store `AWS_ACCESS_KEY_ID` or `AWS_SECRET_ACCESS_KEY` in `.env`, code, or permanent IAM keys — Boto3 authenticates through temporary browser-based AWS CLI profile `ananya-trade-portfolio` (via `botocore[crt]`). To be completely transparent: the current AWS CLI browser login assumes `AccountFullAccessRole`, so IAM-level least privilege is **not** yet enforced in AWS IAM; instead, runtime write safety is enforced via strict Python bucket and prefix guardrails (`bronze/`, `silver/`, `quarantine/`, `gold/`) in `src/pipeline/verify_s3_sync.py`, while `docs/iam_least_privilege_policy.json` provides the exact target S3-only IAM policy for production hardening. Bucket security (`Block All Public Access = ON`, `SSE-S3 AES256`) is live-verified on all 38 objects.

**Q10. Why did you keep `STORAGE_MODE=local` as the default fallback?**  
*Answer:* Reproducibility and `$0` FinOps discipline. Any grader can run the complete pipeline and all 23 `pytest` checks offline in under 2 seconds without needing my cloud credentials, while switching `STORAGE_MODE=cloud` or running `verify_s3_sync.py` targets live MongoDB Atlas (`eu-central-1`) and Private Amazon S3 (`eu-north-1`).

**Q11. Why did your live MongoDB Atlas connection need `certifi` on macOS?**  
*Answer:* Python 3.14 installed from python.org on macOS does not automatically link the macOS system certificate store, causing `SSL: CERTIFICATE_VERIFY_FAILED`. Passing `tlsCAFile=certifi.where()` keeps full TLS verification enabled securely using Mozilla's trusted CA bundle — we never disabled SSL verification.

---

## Section C — Medallion Pipeline, Quarantine & Data Quality (Q12–Q17)

**Q12. Why keep Bronze immutable instead of cleaning raw files in place?**  
*Answer:* If we discover a bug in Silver logic (like an income threshold or CSV parsing rule), immutable Bronze lets us fix the code and re-run `python -m src.pipeline.run` cleanly in `0.72s` without ever re-downloading or losing raw history. We verify Bronze immutability with SHA-256 checksums (`_bronze_manifest.json`).

**Q13. What is the difference between your Hard Quarantine Rules and Soft Completeness Flags?**  
*Answer:* **Hard rules** (16 total — e.g., negative trade, year outside `2020–2024`, missing ISO-3, population `<= 0`) indicate corrupt/impossible data and route failing rows to `data/quarantine/` with `failed_rules[]`. **Soft flags** (`is_gdp_missing`, `is_internet_missing`, `has_wdi_record = FALSE`) represent honest real-world gaps; we flag and keep those rows so we never silently delete valid trade (`S19` Taiwan) or fabricate missing macro statistics.

**Q14. Since 0 production rows were quarantined, how do you know your Quarantine logic actually works?**  
*Answer:* We built a **negative-path automated test** (`test_quarantine_logic_catches_synthetic_bad_rows` in `tests/test_pipeline.py`) that injects fake dirty rows (year `1999`, negative exports, reserved HS2 `'77'`, missing ISO-3) and asserts that all 3 dirty rows get caught and tagged while the 1 valid row passes.

**Q15. How did you handle unit conversion between BACI and World Bank WDI?**  
*Answer:* BACI reports trade in **thousand USD**, while WDI reports GDP in **current USD**. In Silver, we multiply BACI trade values by `1,000.0` into `export_value_usd` and `import_value_usd`, and verify exact conversion in `test_unit_standardization_thousand_usd_to_usd`.

**Q16. How do you prove no money was lost or double-counted between Silver and Gold?**  
*Answer:* Both `build_gold.py` and `test_silver_to_gold_exact_reconciliation` assert that `SUM(exports)` and `SUM(imports)` across all 4 Gold fact/mart tables match Silver within `< $1.00` — our actual measured difference is **`$0.0000`** across **`$108.6734 Trillion`** of 5-year exports.

**Q17. What happened to the 4.79% missing GDP and 16.22% missing internet rows?**  
*Answer:* They remain in Silver and Gold macro tables with `is_gdp_missing = TRUE` / `is_internet_missing = TRUE` and `'Unclassified'` tiers. In Trade Openness calculations, rows without valid GDP are excluded from **both** numerator and denominator so ratios stay apples-to-apples; in ML clustering, the 42 incomplete economies are transparently excluded and documented in the Model Card rather than silently imputed.

---

## Section D — Star Schema, Parquet & Performance (Q18–Q22)

**Q18. Why separate `fact_trade_country_hs2_year` and `fact_country_macro_year` instead of one flat table?**  
*Answer:* Because they have **different grains**: trade is `country × year × HS2 chapter` (106,400 rows), while GDP/population is `country × year` (1,085 rows). Putting GDP onto the HS2 table would replicate each country's GDP up to 96 times and inflate `SUM(GDP)` by ~96×! Our automated test `test_no_gdp_duplication_across_hs2_rows` proves 2024 global GDP stays at the true **`$110.5T`**.

**Q19. Explain additive, semi-additive, and non-additive measures using examples from your schema.**  
*Answer:* **Additive** (`export_value_usd`, `import_value_usd`) can be summed across country, product, and year. **Semi-additive** (`population`, `gdp_current_usd`) can be summed across countries within one year, but summing population across 5 years double-counts people 5 times! **Non-additive** (`trade_openness_pct`, `export_import_ratio`, `export_hhi`) can never be summed or simply averaged — they must be computed as `SUM / SUM` from Gold totals.

**Q20. Why is `AVG(trade_openness_pct)` wrong for a region, and how did you verify you didn't do it?**  
*Answer:* Averaging country percentages gives a tiny island economy the same weight as Germany or China. Instead, we compute `100 × SUM(trade WHERE has_valid_gdp) / SUM(gdp_current_usd)`. Our automated test `test_non_additive_sum_over_sum_trade_openness` proves Europe & Central Asia's 2024 openness (**57.8%**) equals `SUM / SUM` and explicitly differs from naive `AVG`.

**Q21. What SCD types did you choose for `dim_country` attributes?**  
*Answer:* `standard_country_name` uses **SCD Type 1** (overwrite spelling conflicts so 2020–2024 stay grouped under one clean name). `income_tier` and `digital_tier` preserve full annual historical classification inside `fact_country_macro_year` (avoiding look-ahead bias where 2024 wealth retroactively labels 2020) while also storing `latest_income_tier` on `dim_country`.

**Q22. How much storage and scan volume did Parquet and Hive partitioning actually save?**  
*Answer:* Measured directly on our data: Raw Bronze CSV is **5.485 MB** → Gold ZSTD Parquet is **2.315 MB** (**2.37× smaller**) → single-year Hive partition `year=2024/` is **0.470 MB** (**11.67× less data scanned** before columnar projection!).

---

## Section E — BI, Dashboard, Power BI & Insights (Q23–Q26)

**Q23. What is Export HHI and what business insight did it reveal?**  
*Answer:* The Herfindahl-Hirschman Index (`SUM((chapter_export / total_export)^2)` across 96 HS2 chapters) measures export product concentration from `0` (perfectly diversified) to `1` (single-chapter dependent). We found that major digital industrial hubs (`DEU 0.085`, `USA 0.082`, `CHN 0.129`, `JPN 0.127`) stay well below `0.15`, whereas resource-heavy exporters (`SAU`, `NOR`, `ARE`) exceed `0.35`, signaling higher commodity-shock vulnerability.

**Q24. How did you validate your Executive HTML Dashboard visually and functionally?**  
*Answer:* We tested it in a live browser across **Desktop (`1440px`)**, **Tablet (`900px`)**, and **Mobile (`414px`)** with zero console errors and zero horizontal page overflow, tested Year (`2022`), Sector (`Energy & Fuels`), Country (`S19` Taiwan), and Reset filters, and fixed 6 visual polish issues (mobile pill wrapping, HHI scatter label spacing, threshold backing box, `-0.3%` rounding parity, `$0 Balanced`, and mobile x-axis tick spacing).

**Q25. Why didn't you include a `.pbix` file yet, and how is Power BI prepared?**  
*Answer:* Because Power BI Desktop only runs natively on Windows (I developed on macOS) and our university tenant blocks Microsoft Fabric self-service registration — and I refused to fabricate a fake `.pbix`. Instead, I prepared a complete 3-page implementation package in `powerbi/` (all Gold CSVs including Page 3 Data Quality tables, custom JSON theme, full `SUM/SUM` DAX measures, Power Query M scripts, Star Schema relationships, and visual layout spec) ready to assemble in ~20 minutes on a Windows PC.

**Q26. Why is the difference between mocked cloud tests and live cloud verification important?**  
*Answer:* Mocked unit tests (`tests/test_cloud_integration.py`) run fast offline in CI to verify serialization, encryption headers, and duplicate logic without credentials. Live cloud verification proves real network, TLS, bucket security, and database connectivity. We report both honestly: **both MongoDB Atlas (`eu-central-1`, `1,085` docs, read-only verified) AND Private Amazon S3 (`eu-north-1`, `38` objects / `14.75 MB`, `AES256`, `8/8` SHA-256 round-trip checks) are live-verified** (`docs/mongodb_verification_results.json`, `docs/s3_verification_results.json`), alongside verified Google Colab PySpark parity (`BroadcastHashJoin`, `$0.00` diff).

---

## Section F — ML Extension, PySpark, Governance & Limitations (Q27–Q30)

**Q27. Why did you choose `k = 4` in K-Means when `k = 3` had a higher Silhouette score (`0.327` vs `0.219`)?**  
*Answer:* Great data-science trade-off! While `k = 3` maximized mathematical Silhouette, inspecting centroids showed `k = 4` cleanly separated two very different high-HHI groups: **27 small commodity/niche exporters** (median exports `$0.19B`, HHI `0.37`, internet `72%`) versus **41 lower-digital emerging markets** (median exports `$6.0B`, HHI `0.31`, internet `30%`). For a trade strategist, those two groups need completely different engagement strategies — documented transparently in our Model Card.

**Q28. Why did you train K-Means locally in `scikit-learn` instead of Spark MLlib?**  
*Answer:* Following Day 7's best practice (*COST principle*): SQL/DuckDB (or Spark at scale) handles heavy feature aggregation over raw/Gold tables, producing a compact **184-row** country feature table. Training `scikit-learn` on 184 rows takes `< 0.1 seconds` on one CPU — distributing 184 rows across a Spark cluster would only add shuffle and serialization overhead.

**Q29. Does GDPR apply to your datasets, and why did you still write a DPIA-lite?**  
*Answer:* GDPR personal-data rules do not apply because both sources contain purely national-level aggregates with zero individuals, firms, or re-identification risk. However, following Day 1 Task 7.6, a DPIA-lite still identifies non-PII ethical risks — specifically geopolitical omission bias (`S19` Taiwan), ITU statistical reporting lags (16.2% missing internet data), and credential security.

**Q30. What are the biggest honest limitations of your project, and what would you build next?**  
*Answer:* Three honest limitations: (1) CEPII BACI measures **merchandise goods only** and excludes services trade (software, finance, tourism); (2) country-level HS2 aggregation hides bilateral partner dependencies (e.g., *Germany → China* specifically); and (3) World Bank WDI has reporting lags in 2024 internet penetration. Next steps in production would be ingesting WTO/UN services trade, moving to bilateral HS6 on Apache Iceberg/Delta Lake in S3 via PySpark, and adding automated monthly refresh orchestration.
