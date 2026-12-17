# Conceptual Portfolio Q&A (Day 2 Assessment Preparation)

**Author:** Ananya (`BST-CS4BD-08`, SRH University)  
Concise 150–250 word answers to all eight conceptual portfolio questions from **Day 2 (`index.html`)**, grounded directly in this project's schema, architecture, and measured pipeline numbers.

---

### Q1. Why use a Warehouse / Lakehouse instead of reporting directly from operational stores?
Reporting directly from our two operational source stores — **MongoDB Atlas** (storing semi-structured `World_Bank_WDI_2020_2024.json` documents) and **Private Amazon S3** (storing raw `CEPII_BACI_Trade_2020_2024.csv` files) — triggers all four classic operational-reporting failures from Day 2 Part 1:
1. **Cross-source integration:** MongoDB holds macroeconomic documents while Amazon S3 holds 106,400 tabular trade rows with **40 conflicting country names** and mismatched units (thousand USD vs. USD). Operational stores cannot cleanly join or conform across polyglot systems.
2. **Workload & format mismatch:** Operational document stores and row-oriented CSVs are inefficient for analytical scans (`SUM`, `GROUP BY`, `LAG` across 5 years × 96 HS2 chapters). Converting to columnar ZSTD Parquet in Gold reduced storage **2.37×** and cut single-year scan volume **11.67×**.
3. **Lack of historical & quality governance:** Raw files lack validation rules, quarantine isolation, and guaranteed reconciliation. Our Medallion lakehouse enforces 16 rules and proves `$0.00` reconciliation across `\$108.67T` of exports.
4. **Inconsistent business definitions:** Without a Gold semantic layer, analysts inevitably compute biased `AVG(trade_openness)` instead of `SUM / SUM` or silently drop Taiwan (`S19`, `\$2.47T`).

---

### Q2. Declare the grain of your main fact table. What can/cannot it answer, and why not a coarser grain?
Our primary fact table, `fact_trade_country_hs2_year` (106,400 rows), has the exact declared grain: **one row per `(country_sk, year_sk, product_sk)`** — i.e., one country/territory's annual merchandise exports and imports for one 2-digit HS product chapter (`2020–2024`).

- **What it CAN answer:** Country-level export/import trends, regional trade shares, product-sector trajectories (12 sectors across 96 chapters), export diversification/concentration risk (**Export HHI**), and YoY sector shifts (e.g., Energy & Fuels surging `+93%` from 2020 to 2024).
- **What it CANNOT answer:** Bilateral partner-to-partner flows (e.g., *Germany → USA* specifically), monthly seasonality, sub-chapter 6-digit product detail (HS6), or trade in services — because the source BACI CSV is pre-aggregated to country × year × HS2.
- **Why not a coarser grain (e.g., country × year)?** A country × year fact table would make it impossible to calculate **Export HHI**, identify a country's top export sector, or explain *why* 2022 global trade spiked (`\$24.18T` driven largely by Energy & Fuels). We still serve fast country-level BI via the pre-aggregated Gold mart `mart_country_year_kpis` (1,130 rows), derived strictly from the finer fact table.

---

### Q3. Classify every measure as additive, semi-additive, or non-additive, and explain non-additive KPIs.
- **Additive measures** (can be summed freely across country, product, and year):
  - `export_value_usd`, `import_value_usd`, `total_trade_usd`, `trade_balance_usd`, `export_flow_count`, `import_flow_count` in `fact_trade_country_hs2_year`.
- **Semi-additive measures** (additive across countries within one year, but **cannot** be summed across years):
  - `gdp_current_usd` (a flow per year; summing 2020–2024 gives 5-year cumulative GDP, not annual GDP) and `population` (a point-in-time snapshot; summing 5 years of population double-counts every person five times!).
- **Non-additive measures** (cannot be summed *or* simply averaged across rows):
  - **Trade Openness (% of GDP):** Computed strictly as `100 × SUM(total_trade_usd WHERE has_valid_gdp) / SUM(gdp_current_usd)`. Averaging country percentages gives micro-states the same weight as China or Germany (verified by `pytest`: Europe & Central Asia 2024 `SUM/SUM` openness is **57.8%**, distinct from the biased country average).
  - **Export-to-Import Ratio:** `SUM(export_value_usd) / NULLIF(SUM(import_value_usd), 0)`.
  - **Regional GDP per Capita:** `SUM(gdp_current_usd) / SUM(population WHERE has_valid_gdp)`.
  - **Export HHI & YoY Growth %:** Always recomputed from summed Gold numerators/denominators, never averaged.

---

### Q4. Choose an SCD type for two dimension attributes and justify each from the business perspective.
1. **`dim_country.standard_country_name` → SCD Type 1 (Overwrite in place):**
   - *Justification:* Country naming fixes (e.g., harmonizing BACI's `"Bolivia (Plurinational State of)"` and WDI's `"Bolivia"`, or correcting `"Turkey"` → `"Türkiye"`) are editorial standardizations, not historical business events. Analysts comparing 2020 vs. 2024 want all five years grouped under one consistent label rather than split across two rows.
2. **`dim_country.income_tier` (and `digital_tier`) → SCD Type 2 (Track history) or Fact-level annual snapshot:**
   - *Justification:* A country's economic classification genuinely changes over time as GDP per capita or internet penetration rises (for example, moving from *Lower-Middle* to *Upper-Middle Income* or crossing `75%` internet adoption). Overwriting with Type 1 would retroactively misclassify a country's 2020 tier using 2024 wealth (look-ahead bias). In our Gold design, we preserve annual historical tiers in `fact_country_macro_year` (full history per year) while keeping `latest_income_tier` in `dim_country` for convenient current-state slicing.

---

### Q5. Design Bronze, Silver, and Gold for your project, including how a bug in Silver would be fixed.
- **Bronze (`data/bronze/` & `s3://<bucket>/bronze/`):** Immutable raw copies of `baci_trade_raw.csv`, `world_bank_wdi_raw.json`, and reference lookups ingested from local or cloud sources (MongoDB Atlas + Private Amazon S3), verified by SHA-256 checksums in `_bronze_manifest.json`.
- **Silver (`data/silver/`) + Quarantine (`data/quarantine/`):** Applies explicit schema typing, unit conversion (`thousand USD × 1,000 → USD`), deduplication, and 16 hard validation rules. Failing rows route to Quarantine with `failed_rules[]`; soft gaps (missing WDI GDP/internet, `S19` Taiwan) are flagged rather than dropped.
- **Gold (`data/gold/`):** Conformed Kimball Star Schema (`dim_country`, `dim_product_hs2`, `dim_year`, `fact_trade_country_hs2_year`, `fact_country_macro_year`) and pre-aggregated KPI marts in ZSTD Parquet + BI CSV exports, reconciled mathematically to Silver (`$0.00` diff).
- **How a bug in Silver is fixed:** Because Bronze is strictly read-only and our pipeline is idempotent, fixing a bug (e.g., a wrong income-tier threshold or CSV quote option) requires **zero manual patching**: we fix the SQL/Python logic in `src/pipeline/transform_silver.py`, re-run `python -m src.pipeline.run` (takes `0.71s`), and run `pytest` (`12/12` checks) to verify clean regeneration of Silver, Gold, and the Quality Report.

---

### Q6. Would your project benefit from an open table format (Delta Lake / Iceberg)?
For the **current 5.8 MB annual batch scope**, plain **ZSTD Parquet + Hive partitioning** is simpler and avoids extra JVM/runtime dependencies while delivering fast, zero-cost local execution. However, if this platform scaled to **production** (e.g., full bilateral HS6 BACI data at tens of millions of rows per year with monthly customs revisions), an open table format like **Delta Lake or Apache Iceberg** on Amazon S3 would add three major benefits:
1. **ACID transactions:** Prevents BI dashboards from reading half-written Parquet partitions during concurrent pipeline refreshes.
2. **Time travel & auditability:** Lets trade economists query exact historical snapshots (*"what did 2023 trade look like before the UN Comtrade revision?"*) for reproducible policy research.
3. **In-place `MERGE` / `DELETE`:** Enables updating only revised country-year partitions instead of rewriting entire files. *(Note: GDPR right-to-erasure does not apply here because the dataset contains zero personal data, but revision `MERGE` support is still highly valuable.)*

---

### Q7. Propose a file layout (format, codec, partitioning, sort order) and estimate data read.
- **Format & Codec:** **Apache Parquet with ZSTD compression** — columnar projection lets queries read only needed columns (e.g., 3 of 14 columns), and ZSTD compresses numeric trade tables tightly while decompressing rapidly in DuckDB.
- **Partitioning:** **Hive-partitioned by `year`** (`data/gold/fact_trade_partitioned/year=2020/` … `year=2024/`), creating 5 balanced partitions (~21,280 rows each) with zero small-file problem.
- **Sort Order:** Sorted by `(year, country_sk, product_sk)` so Parquet min/max row-group statistics efficiently skip irrelevant countries.
- **Measured scan reduction (from `docs/data_quality_report.md`):**
  - Raw CSV full scan: **5.485 MB**
  - Unpartitioned Gold ZSTD Parquet: **2.315 MB** (**2.37× smaller**)
  - Partition-pruned single-year query (`WHERE year = 2024`): **0.470 MB** (**11.67× less data scanned** before column projection!). Reading just 3 of 14 columns for 2024 further cuts bytes read to **~0.10 MB** (~50× reduction vs. raw CSV).

---

### Q8. Compare a Warehouse-Only vs. Lakehouse Architecture for this project.
- **Warehouse-Only (e.g., Snowflake / BigQuery / Azure Synapse):**
  - *Pros:* Excellent SQL governance, managed BI performance, minimal file-layout tuning.
  - *Cons:* Proprietary storage lock-in, cloud billing risk for a student project, and awkward handling of semi-structured JSON or Python ML workflows without exporting data back out.
- **Lakehouse (Polyglot Cloud Object Storage + Open Parquet + DuckDB / PySpark):**
  - *Pros:* **\$0 cost** locally (and free-tier cloud landing on MongoDB Atlas M0 + Private Amazon S3), open Parquet files readable directly by DuckDB, PySpark (Colab), Power BI, and `scikit-learn` ML from **one single copy of Gold** without duplicating data, plus full transparency via Git-tracked code, ADRs, and `pytest`.
  - *Cons:* Requires explicit engineering discipline for schema enforcement, partitioning, and quality checks — which we solved cleanly in our Medallion pipeline.
- **Verdict:** The **Lakehouse** is the stronger fit for this portfolio project because it serves SQL BI, Python visual analytics, and Day 7 ML from one open Gold layer at \$0 cost.
