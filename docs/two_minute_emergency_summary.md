# Two-Minute Emergency Project Summary (`BST-CS4BD-08`)

**Student:** Ananya Edara · **Professor:** Bharadwaj Pulipati (SRH University)  
**Target Delivery Time:** **1 minute 50 seconds – 2 minutes 05 seconds** *(use if time is cut short during viva or Q&A!)*

---

> "Good morning/afternoon. My individual Big Data & Business Intelligence project analyzes **Global Merchandise Trade and Economic Resilience from 2020 to 2024** to help a trade policy and supply-chain analyst identify **diversified, resilient export markets** and expose **single-sector concentration risk**.
>
> We integrated two heterogeneous open datasets — **CEPII BACI merchandise trade (`106,400` rows, CSV)** and **World Bank WDI macroeconomic indicators (`1,085` JSON records)** — without modifying the originals. Profiling early caught four real traps: a CSV quote-sniffing crash on line `41,425` (`"China, Hong Kong SAR"`), **40 country-name conflicts**, a `1,000×` thousand-USD vs. USD unit mismatch, and **`S19` Taiwan (`$2,466.04B` in five-year exports)** missing from World Bank WDI — which we preserved via **`LEFT JOIN`** and a conformed `235`-row ISO-3 lookup.
>
> Following page 9 of the project guide, we implemented a live **$0 Free-Tier cloud polyglot architecture**: **MongoDB Atlas (`AnanyaCluster`, `eu-central-1`)** stores all `1,085` WDI documents with a unique `(country_iso3, year)` index and `0` duplicates on re-run, while **Private Amazon S3 (`eu-north-1`)** stores `38` verified objects (`14.75 MB`) with Block Public Access ON, `AES256` encryption, and round-trip SHA-256 checks.
>
> For compute, **DuckDB + ZSTD Parquet** runs our Medallion pipeline (`16` hard quarantine rules + soft null flags) in under one second locally (`2.37×` compression, `11.67×` single-year Hive partition scan reduction), and our executed **Google Colab PySpark notebook** proved exact dual-engine parity with **`BroadcastHashJoin`**, **`$108.6734T`** five-year exports, and **`$0.00`** Silver-to-Gold reconciliation (`< $1.00` tolerance), backed by **`23/23` passing `pytest` checks** and green GitHub Actions CI.
>
> Key business findings: global exports surged **`+41%`** from `$17.16T` (2020) to `$24.18T` (2022) before stabilizing at **`$22.86T`** (2024); **Europe & Central Asia** leads both exports (`$8.32T`) and true `SUM/SUM` trade openness (`57.8%`); **Machinery & Electronics** leads sector share (`27.0%`) while **Energy & Fuels** grew **`+93%`**; and **Day 7 K-Means (`k=4`, `184` economies)** separates diversified digital hubs (`HHI < 0.15`) from commodity-concentrated exporters (`HHI > 0.35`).
>
> Finally, our interactive dashboard is live on **GitHub Pages** and works 100% offline, our **Miro board** is guest-verified, and we transparently document that Power BI Desktop `.pbix` remains pending Windows access because macOS is unsupported and the university restricts Microsoft Fabric self-service. Thank you!"
