# One-Page Viva Revision Sheet (`BST-CS4BD-08`)

**Student:** Ananya Edara · **Professor:** Bharadwaj Pulipati · **Module:** Big Data & Business Intelligence (SRH University)  
**Project:** Global Merchandise Trade & Economic Resilience (2020–2024)  
**GitHub:** `https://github.com/ananyaedara30-ui/global-trade-economic-resilience` · **Live Dashboard:** `https://ananyaedara30-ui.github.io/global-trade-economic-resilience/` · **Miro:** `https://miro.com/app/board/uXjVEBg1n_Q=/`

---

## 1. Stakeholder Decision (30-Second Pitch)
Help an **international trade policy & supply-chain analyst** identify **resilient, diversified export markets** (`HHI < 0.15`) and **single-sector concentration risks** (`HHI > 0.25`) across **2020–2024** using **CEPII BACI merchandise trade** + **World Bank WDI**, without falling into Excel traps (40 name conflicts, `1,000×` unit mismatch, `$2.47T` `S19` drop, biased `AVG(ratio)`, or `96×` GDP fan-out).

---

## 2. Exact Verified Numbers to Memorize

| Category | Verified Figure | Key Defense Point |
|---|---|---|
| **Raw BACI CSV** | **`106,400`** rows · `9` cols · `5.485 MB` · `226` entities × `96` HS2 | Line **`41,425`** quote-sniff bug (`"China, Hong Kong SAR"`) fixed with explicit `quote='"'` & `VARCHAR` HS2; `×1,000` → USD |
| **Raw WDI JSON** | **`1,085`** records · `8` fields · `0.303 MB` · `217` economies | `CC-BY-4.0`; **`52`** GDP nulls (`4.79%`) & **`176`** internet nulls (`16.22%`) soft-flagged, never imputed |
| **Join Coverage & `S19`** | `208/226` (`92.04%` keys · `93.01%` rows) · **`S19` Taiwan = `$2,466.04B`** (`$531.3B` in 2024) | `LEFT JOIN` retains Taiwan; `country_lookup_iso3.csv` (`235` rows) resolves **40 name conflicts** |
| **MongoDB Atlas (LIVE)** | `AnanyaCluster` (`M0 Free`, AWS `eu-central-1`) · **`1,085`** docs | Unique index `country_iso3_1_year_1`; **`0` duplicates** on re-run; `certifi` TLS; read-only verified |
| **Amazon S3 (LIVE)** | `ananya-global-trade-portfolio-2026` (`eu-north-1`, Free Plan) · **`38` files (`14.75 MB`)** | Block Public Access **ON**; `38/38` **`AES256`** & SHA-256 metadata; `8/8` round-trip checks; `bronze/`(5), `silver/`(3), `quarantine/`(2), `gold/`(28) |
| **IAM Honesty** | Live session = temporary browser `AccountFullAccessRole` | Zero permanent keys; Python prefix guardrails active; target S3-only IAM policy ready in `docs/iam_least_privilege_policy.json` |
| **Medallion & Quality** | `16` hard rules (`0` prod quarantined; synthetic bad rows proven caught in `pytest`) | Reconciliation tolerance `< $1.00` USD across **`$108.6734T`** exports; DuckDB diff = **`$0.0000`** |
| **Star Schema & Parquet** | 3 Dims + **2 Separate Facts** (`fact_trade` 106.4k & `fact_macro` 1,085) | Zero GDP fan-out (**`$110.5T`** 2024 global GDP); ZSTD Parquet **`2.37×`** smaller; Hive `year=2024` **`11.67×`** less scan |
| **Dual-Engine Parity** | **DuckDB (`< 1s`, `$0`)** + **Executed Colab PySpark (Saved Outputs)** | Spark verified `106,400` / `1,085` / `0` quarantined / **`BroadcastHashJoin`** / `$108.6734T` (`< $1` tol.) / `$2,466.04B` Taiwan (`< $0.5B` tol.) |
| **Global Trade Findings** | `$17.16T` (2020) → **`$24.18T`** peak (2022, `+41%`) → **`$22.86T`** (2024, `-0.3% YoY`) | 2024 Global `SUM/SUM` openness = **`40.5%`** (195 GDP economies) |
| **Regional & Sector** | Europe & Central Asia leads exports (**`$8.32T`**) & openness (**`57.8%`**) | Machinery & Electronics **`27.0%`** (`$6.17T`); Energy & Fuels **`+93%`** (`$3.02T`); Digital hubs `HHI < 0.15` vs. resource hubs `> 0.35` |
| **Day 7 ML (K-Means)** | **`184`** economies → **`k = 4`** archetypes (`PCA 66.3%` var.) | `k=4` chosen over `k=3` (`Sil 0.219` vs `0.327`) for strategic split of 27 niche/commodity vs. 41 developing markets; 42 incomplete territories excluded |
| **Tests & CI** | **`23 / 23` `pytest` passing** · **GitHub Actions CI GREEN** (Python 3.12) | Zero raw data or credentials in GitHub (`0` secret hits across full Git history) |

---

## 3. Honest Disclosures & Limitations (Say These Proactively!)
1. **Power BI `.pbix` Pending:** Power BI Desktop is Windows x64 only (macOS unsupported) and SRH University blocks Microsoft Fabric self-service signup. Complete 3-page package (`12` CSVs, DAX, Power Query M, JSON theme, layout guide) is ready in `powerbi/` — no synthetic `.pbix` was fabricated.
2. **Merchandise Goods Only:** CEPII BACI excludes trade in services (software, finance, tourism) and country × HS2 grain hides bilateral partner flows (e.g., *Germany → USA*).
3. **WDI Missingness:** `16.22%` ITU internet reporting lag in 2024 & `S19` omitted from WDI — handled via soft flags & transparent exclusion from ML rather than imputation.
4. **AI & Assistance Disclosure:** Public aggregate schemas only were used with AI coding/documentation assistance (`docs/ai_use_log.md`); every calculation, pipeline run, cloud verification, and test was executed and verified independently.
