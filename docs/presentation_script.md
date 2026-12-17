# Final 10-Slide Academic Presentation — Full Timed Speaking Script (12–13 Minutes)

**Student:** Ananya Edara (`BST-CS4BD-08` — Big Data & Business Intelligence, SRH University · Prof. Bharadwaj Pulipati)  
**Presentation Deck:** [Ananya_Edara_Global_Trade_Presentation.pdf](../presentation/Ananya_Edara_Global_Trade_Presentation.pdf) · [Ananya_Edara_Global_Trade_Presentation.pptx](../presentation/Ananya_Edara_Global_Trade_Presentation.pptx)  
**Target Duration:** **12 minutes 30 seconds** (leaves 3–5 minutes for live demo & Q&A inside a 15–20 minute viva slot).

---

## Pacing Overview

| Slide | Section | Target Time | Cumulative | Key Visual / Pointer |
|---:|---|---:|---:|---|
| 1 | Title & Scope | 0:45 | 0:45 | Executive Title Slide |
| 2 | Business Problem & 5 Excel Traps | 1:15 | 2:00 | 3 Executive Cards |
| 3 | Data Sources & Profiling Traps | 1:30 | 3:30 | Line 41,425 Bug + `$2.47T` `S19` |
| 4 | Cloud Polyglot & Medallion Architecture | 1:30 | 5:00 | 12-Component Architecture Diagram |
| 5 | Data Quality, Quarantine & Lineage | 1:15 | 6:15 | Data Lineage + `23/23 pytest` |
| 6 | Gold Star Schema & `SUM/SUM` KPIs | 1:15 | 7:30 | Kimball Star Schema ER Diagram |
| 7 | Executive Dashboard & Global Trajectory | 1:15 | 8:45 | 5-Year Chart + Desktop UI Screenshot |
| 8 | Regional Openness, Sectors & HHI Risk | 1:30 | 10:15 | Regional, Sector & HHI Scatter Charts |
| 9 | Day 7 ML, Colab PySpark & Governance | 1:15 | 11:30 | PCA Cluster Plot + Model Card Caveats |
| 10 | Recommendations & Live Demo Handoff | 1:00 | 12:30 | Actionable Guidance + Verified Outcomes |

---

## Slide-by-Slide Word-for-Word Script

### Slide 1 — Title & Student Details *(0:45)*
> "Good morning/afternoon Professor Pulipati and everyone. I am Ananya Edara, presenting my individual portfolio project for `BST-CS4BD-08`: **Global Merchandise Trade and Economic Resilience from 2020 to 2024**.
>
> Over the next twelve minutes, I will walk you through the stakeholder decision we designed for, the real data-integration traps we uncovered before writing a single transformation, our live MongoDB Atlas and Private Amazon S3 cloud lakehouse backed by DuckDB and verified Google Colab PySpark parity, our executive BI findings, our Day 7 machine learning archetypes, and our governance lessons learned."

### Slide 2 — Business Problem & Stakeholder Decision *(1:15)*
> "Everything starts with a clear stakeholder decision. Our user is an **international trade policy and supply-chain analyst** who needs to identify **resilient, diversified export markets** and flag **single-sector concentration risk** across 2020 to 2024.
>
> *[Gesture to left card]* Why can't an analyst simply download two CSVs into Excel? Our profiling exposed five classic traps: **40 country-name conflicts** break VLOOKUPs; **thousand-USD versus exact-USD** units create `1,000×` ratio errors; a naive inner join silently deletes **Taiwan (`S19`)** — erasing **`$2.47 trillion`** in exports; averaging country openness percentages gives micro-states the same weight as Germany or China; and joining GDP onto 96 product chapters duplicates national GDP up to **`96×`**.
>
> *[Gesture to right card]* Our five-year window captures three distinct macroeconomic regimes: the **2020 COVID shock** at `$17.16T`, the **2021–2022 rebound and energy surge** peaking at `$24.18T`, and **2023–2024 stabilization** at `$22.86T`."

### Slide 3 — Data Sources, Profiling & Real Integration Traps *(1:30)*
> "Before building any pipeline, we profiled both heterogeneous raw datasets read-only and verified their SHA-256 checksums so originals are never modified.
>
> **Source A** is CEPII BACI merchandise trade in CSV: **`106,400` rows**, `5.485 MB`, covering `226` reporting entities across `96` WCO HS2 chapters in thousand USD. On our very first profile run, we caught a real schema-inference crash on **line `41,425`**, where `"China, Hong Kong SAR"` introduced the first quoted comma past DuckDB's `20,480`-row sniff window. We fixed it permanently with explicit CSV quoting and `VARCHAR` HS2 codes so leading zeros `'01'` to `'09'` are preserved.
>
> **Source B** is World Bank WDI JSON from the World Bank REST API v2: **`1,085` records** across `217` economies under `CC-BY-4.0`, with real missingness — **`52` GDP nulls (4.79%)** and **`176` internet nulls (16.22%)** — which we flag transparently rather than silently imputing.
>
> Measuring join coverage at `92.04%` revealed our biggest catch: code **`S19` (Taiwan)** is absent from World Bank WDI yet represents **`$2,466.04 billion`** in five-year exports. Using a **`LEFT JOIN`** plus a conformed `235`-row ISO-3 lookup solved both the 40 name conflicts and Taiwan retention."

### Slide 4 — Cloud Polyglot & Medallion Lakehouse Architecture *(1:30)*
> "Our architecture follows page 9 of the module project guide — combining **mandatory MongoDB** with **Amazon S3** feeding a Medallion lakehouse, published across three vector diagrams on our Miro board.
>
> *[Point left-to-right across Stages B & C]* First, **MongoDB Atlas** (`AnanyaCluster`, M0 Free in AWS Frankfurt `eu-central-1`) stores all **`1,085` World Bank WDI JSON documents** with a unique compound index on `(country_iso3, year)` — live-verified with **`0` duplicates** on re-run and `100%` value and null parity.
>
> Second, **Private Amazon S3** (`ananya-global-trade-portfolio-2026` in AWS Stockholm `eu-north-1`) archives untouched raw files in `bronze/` and exports `silver/`, `quarantine/`, and `gold/` — **`38` objects (`14.75 MB`)** verified live with **Block All Public Access ON**, **`AES256`** encryption, and **`8/8` round-trip SHA-256 checks**. To be completely transparent on IAM: live sync ran via temporary browser-based login (`AccountFullAccessRole`) with strict Python bucket and prefix guardrails, while our target S3-only IAM policy is prepared in `docs/iam_least_privilege_policy.json`.
>
> Third, for compute we chose tools by data size: **DuckDB + ZSTD Parquet** runs end-to-end in under one second locally at `$0`, and we also executed our **Google Colab PySpark mirror** end-to-end — confirming **`BroadcastHashJoin`** and exact parity with DuckDB."

### Slide 5 — Data Engineering, Quality Gates & Reconciliation *(1:15)*
> "Here is the end-to-end data lineage. Untouched raw files land in immutable **Bronze** with SHA-256 manifests.
>
> In **Silver**, **16 hard validation rules** check every BACI and WDI row; failing records route to **Quarantine** with a `failed_rules[]` array. Because our real datasets had `0` hard failures, we built a negative-path automated test injecting synthetic corrupt rows to prove Quarantine catches them reliably.
>
> Meanwhile, soft completeness gaps — `S19` Taiwan and the 52 GDP / 176 internet nulls — are flagged rather than deleted. Every Gold fact table and KPI mart reconciles to Silver within a `< $1.00` USD tolerance, with an actual measured difference of **`$0.0000`** across **`$108.6734 trillion`** in five-year exports, verified across **`23 / 23` passing `pytest` checks** and green GitHub Actions CI."

### Slide 6 — Gold Kimball Star Schema & Semantic KPI Layer *(1:15)*
> "Our Gold layer implements Kimball dimensional modeling with one critical architectural safeguard: **two separate fact grains**.
>
> `fact_trade_country_hs2_year` (`106,400` rows) holds trade at `country × year × HS2`, while `fact_country_macro_year` (`1,085` rows) holds GDP, population, and digital indicators at `country × year`, sharing conformed dimensions `dim_country`, `dim_year`, and `dim_product_hs2`. Separating these grains makes GDP fan-out impossible — locked by an automated test verifying 2024 global GDP at **`$110.5 trillion`**.
>
> All non-additive ratios — especially Trade Openness — are computed strictly as **`SUM(trade WHERE has_valid_gdp) / SUM(GDP)`**, never `AVG` of percentages. Storing Gold as ZSTD Parquet compressed trade data **`2.37×`**, and Hive-partitioning by `year` cut single-year query scans by **`11.67×`**."

### Slide 7 — Executive BI Dashboard & Global Trajectory *(1:15)*
> "Turning to business insights: *[Point to left chart]* global merchandise exports jumped **`+41%`** from `$17.16T` in 2020 to `$24.18T` in 2022 before stabilizing at `$22.86T` (`-0.3% YoY`) in 2024, totaling **`$108.67T`** over five years. Global `SUM/SUM` trade openness reached **`40.5%`** across `195` GDP-reporting economies, while `S19` Taiwan contributed **`$531.3B`** in 2024 exports alone.
>
> *[Point to right screenshot]* On the right is our offline interactive executive HTML dashboard — visually QA'd across desktop (`1440px`), tablet (`900px`), and mobile (`414px`) with live Year, Region, Sector, and Country filters and a `$0.00` reconciliation trust bar.
>
> On Power BI: because Power BI Desktop is Windows-only and I developed on macOS — and SRH University blocks self-service Microsoft Fabric registration — final `.pbix` assembly remains honestly marked **pending Windows access**, with the complete 3-page implementation package (12 Gold CSVs, DAX, Power Query M, JSON theme, layout guide) ready in `powerbi/`."

### Slide 8 — Regional Openness, Sector Drivers & HHI Risk *(1:30)*
> "Digging into trade drivers: *[Point top-left]* **Europe & Central Asia** leads both 2024 export volume (`$8.32T`) and GDP trade openness (`57.8%`), closely matched in volume by **East Asia & Pacific** (`$8.20T`, `44.6%`), while **North America** is far more domestically oriented (`19.3%` openness).
>
> *[Point top-right]* Across our 12 product sectors, **Machinery & Electronics** leads world share at **`27.0%` (`$6.17T`)**, while **Energy & Fuels** posted the fastest four-year growth at **`+93%` (`$3.02T`)**.
>
> *[Point bottom scatter]* Plotting Export Concentration (HHI) against Internet Penetration exposes a clear structural divide: major digital industrial hubs — **USA (`0.082`)**, **Germany (`0.085`)**, **Japan (`0.127`)**, **China (`0.129`)**, and **South Korea (`0.150`)** — keep HHI well below `0.15`, whereas hydrocarbon-heavy exporters like **Saudi Arabia, Norway, and the UAE** cluster above `0.35`."

### Slide 9 — Day 7 ML, Colab PySpark & Governance *(1:15)*
> "For our Day 7 ML extension, we engineered 6 standardized Gold features and ran K-Means (`k = 4`) across **`184` economies** with complete macro data (PCA explains `66.3%` variance). Although `k = 3` peaked slightly higher on raw Silhouette (`0.327` vs. `0.219`), `k = 4` gave far stronger strategic clarity by separating **27 small commodity/niche exporters** (median HHI `0.37`) from **41 lower-digital emerging markets** (median internet `30%`).
>
> From a governance standpoint, there is zero personal data under GDPR, yet our DPIA-lite and Mitchell Model Card disclose three honest caveats: `42` territories missing WDI GDP or internet series (including `S19`) are excluded transparently rather than imputed, BACI covers physical goods only (excluding services), and our executed Google Colab PySpark notebook is committed with saved outputs proving exact dual-engine parity."

### Slide 10 — Strategic Recommendations & Live Demo Handoff *(1:00)*
> "To close with concrete actions for our trade analyst:
> 1. **Anchor multi-sector sourcing** in low-HHI digital industrial hubs (`HHI < 0.15`, internet `> 75%`).
> 2. **Hedge commodity-concentrated exposures** above `0.25` HHI and Energy & Fuels volatility (`+93%`).
> 3. **Track Taiwan (`S19`, `$531B` in 2024) explicitly** in semiconductor supply chains via conformed ISO-3 lookups.
> 4. **Enforce `SUM/SUM` semantic ratios** so executive roll-ups never distort regional openness.
>
> Overall, this project proves that disciplined data quality, explicit schema handling, honest soft-flagging, live cloud verification on `$0` free tiers, and `23/23` automated tests deliver trustworthy BI at zero unnecessary cost. Thank you — I am ready for your questions and can run a live 3-minute demo of our dashboard, MongoDB/S3 cloud data, or `pytest` suite!"
