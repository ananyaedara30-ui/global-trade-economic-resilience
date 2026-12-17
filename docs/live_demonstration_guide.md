# 5-Minute Live Viva Demonstration Guide (`BST-CS4BD-08`)

**Student:** Ananya Edara  
**Project:** Global Merchandise Trade & Economic Resilience (2020–2024)  
**GitHub Repository:** `https://github.com/ananyaedara30-ui/global-trade-economic-resilience`  
**Live Public Dashboard (GitHub Pages):** `https://ananyaedara30-ui.github.io/global-trade-economic-resilience/`  
**Miro Board (Anonymous View-Only Verified):** `https://miro.com/app/board/uXjVEBg1n_Q=/`

> Follow this exact 5-step sequence during your viva Q&A. **Steps 1 & 2 work 100% offline** (zero Wi-Fi dependency!), so even if classroom internet drops, your live demo never fails.

---

## Pre-Demo 60-Second Prep Checklist (Before You Start Presenting)
- Open a macOS Terminal in `~/Downloads/Ananya_Big_Data_Project` with `source .venv/bin/activate`.
- Open 4 browser tabs in advance (hide bookmark bars / private info):
  1. **Tab 1 (Live Public Dashboard — Offline Backup Ready):** `https://ananyaedara30-ui.github.io/global-trade-economic-resilience/` *(offline backup: `dashboard/global_trade_analytics_report.html`)*
  2. **Tab 2 (GitHub Live Repo + Green CI):** `https://github.com/ananyaedara30-ui/global-trade-economic-resilience`
  3. **Tab 3 (Miro Board — Guest View Verified):** `https://miro.com/app/board/uXjVEBg1n_Q=/`
  4. **Tab 4 (Optional Cloud Tabs):** MongoDB Atlas Data Explorer (`AnanyaCluster`) & AWS S3 Console (`ananya-global-trade-portfolio-2026`, `eu-north-1`)

---

## Demo Step 1 — Offline Executive Interactive HTML Dashboard *(1 min 15 sec · 100% Offline)*

```bash
open ~/Downloads/Ananya_Big_Data_Project/dashboard/global_trade_analytics_report.html
```

**What to click and say:**
1. Point to the **top trust bar**: *"Notice our `$0.00` Silver ↔ Gold reconciliation badge, DuckDB Parquet metrics (`2.37×` compression, `11.67×` 1-yr scan cut), and our `S19` Taiwan `$2.47T` safeguard."*
2. Point to the **5 KPI cards (2024 Global)**: `$22.86T` exports (`-0.3% YoY`), `1.00×` balanced ratio, `40.5%` true `SUM/SUM` openness across `$110.5T` GDP, `27.0%` Machinery & Electronics, and `$531.3B` `S19` Taiwan.
3. Click **Year → `2022`**: Show global exports jumping to `$24.18T` (`+12.3% YoY`) during the energy surge.
4. Click **HS2 Product Sector → `Energy & Fuels`**: Show `+93%` growth from 2020 to 2024.
5. Click **Country Spotlight → `Taiwan (S19)`**: Show `$531.3B` (2024) preserved via `LEFT JOIN` with transparent missing-GDP note.
6. Click **Reset Filters** to return cleanly to the 2024 global view.

---

## Demo Step 2 — Local DuckDB Pipeline & `23/23` Automated Tests *(1 min · 100% Offline)*

Run these two commands live in Terminal (takes **`< 3 seconds`** total!):

```bash
cd ~/Downloads/Ananya_Big_Data_Project && source .venv/bin/activate
python -m src.pipeline.run
pytest -v
```

**What to point out on screen:**
- `src.pipeline.run` finishes end-to-end in **`< 1 second`**: `106,400` BACI + `1,085` WDI → `0` quarantined → `$0.0000` Silver ↔ Gold diff across `$108.6734T`.
- `pytest -v` shows **`23 passed in ~1.4s`**, highlighting:
  - `test_s19_taiwan_preserved_and_soft_flags_retained`
  - `test_quarantine_logic_catches_synthetic_bad_rows`
  - `test_no_gdp_duplication_across_hs2_rows`
  - `test_non_additive_sum_over_sum_trade_openness`
  - `test_ci_zero_embedded_secrets_in_tracked_files`

---

## Demo Step 3 — Live GitHub Repository, Green CI & Executed Colab PySpark *(1 min)*

1. Switch to **Tab 2** (`https://github.com/ananyaedara30-ui/global-trade-economic-resilience`).
2. Show the clean `README.md` with embedded architecture diagram, dashboard screenshot, and badges.
3. Click **Actions** → show **green checkmark** on `Portfolio CI (Offline Data-Free & Credential-Free Tests)` (proving CI runs cleanly with zero raw datasets or secrets).
4. Open **`notebooks/Colab_PySpark_Medallion_Mirror.ipynb`** directly on GitHub → scroll to the **saved Colab outputs**:
   - `Bronze BACI rows: 106,400 | Bronze WDI rows: 1,085`
   - Physical plan showing **`BroadcastHashJoin`**
   - `ALL SPARK <-> DUCKDB PARITY ASSERTIONS PASSED! Total 5-yr Exports: $108.6734 Trillion ($0.00 diff vs Silver) | S19 Taiwan Preserved: $2,466.04 Billion`

---

## Demo Step 4 — Live Cloud Evidence: MongoDB Atlas & Private Amazon S3 *(1 min 15 sec)*

### Option A — Browser UI (Recommended for Visual Clarity)
- **MongoDB Atlas Data Explorer (`AnanyaCluster`, `eu-central-1`):**
  - Open `ananya_big_data_trade` → `world_bank_wdi_raw` → point to **`1,085` documents**.
  - Click **Indexes** tab → point to unique compound index **`country_iso3_1_year_1`** (`UNIQUE`).
  - Paste `{ "gdp_current_usd": null }` in Filter → shows **`52`** preserved missing-GDP docs (no silent imputation!).
- **AWS S3 Console (`ananya-global-trade-portfolio-2026`, `eu-north-1`):**
  - Show prefixes `bronze/` (`5`), `silver/` (`3`), `quarantine/` (`2`), `gold/` (`28`) — **`38` objects (`14.75 MB`)**.
  - Click **Permissions** tab → show **Block all public access = ON**.
  - Click any object → **Properties** → show **Server-side encryption = `AES256`** and custom **`x-amz-meta-sha256`** checksum metadata.

### Option B — Offline Proof Fallback (If Classroom Wi-Fi Drops)
Open these two saved, credential-free verification artifacts directly in VS Code / Terminal:
- `docs/mongodb_verification_results.json`
- `docs/s3_verification_results.json`

---

## Demo Step 5 — Miro Architecture Board *(30 sec)*
- Switch to **Tab 3** (`https://miro.com/app/board/uXjVEBg1n_Q=/`) and zoom smoothly across the 3 frames:
  1. End-to-End 12-Component Cloud & Medallion Architecture
  2. Gold Kimball Star Schema ER Diagram (separate Trade & Macro facts)
  3. Data Lineage, 16 Hard Rules, Soft Flags & `$0.00` Reconciliation
- *(Offline fallback: open `miro/01_end_to_end_architecture.png`, `02_gold_star_schema_er.png`, `03_data_lineage_flow.png` locally.)*
