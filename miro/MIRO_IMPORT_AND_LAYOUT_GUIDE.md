# Miro Architecture Board — Assets & Import Guide

**Student:** Ananya Edara (`BST-CS4BD-08`, SRH University)  
**Miro Board URL:** `https://miro.com/app/board/uXjVEBg1n_Q=/`  
**Status:** All three high-resolution diagrams (`PNG` + vector `SVG` + `Mermaid`) are generated locally inside `miro/` **and uploaded to the Miro board above**. *Pending verification:* anonymous/public viewing access (`Anyone with the link can view`) has not yet been tested in an incognito browser window.

---

## 1. Generated Local Visual Assets (`miro/`)

| Asset | Formats | Coverage |
|---|---|---|
| `miro/01_end_to_end_architecture` | `.png` (300 DPI) & `.svg` (vector) | All **12 required items**: Business Problem, Sources, World Bank REST API, MongoDB Atlas (`AnanyaCluster` LIVE), Private Amazon S3, Medallion, Validation & Quarantine, DuckDB & Parquet, Gold Star Schema, Power BI + HTML, Day 7 ML + PySpark, Governance & Security |
| `miro/02_gold_star_schema_er` | `.png` (300 DPI) & `.svg` (vector) | Complete **Kimball Star Schema ER diagram** with PK/FK surrogate keys, declared grains, additivity markers (`+`, `~`, `÷`), and `$0.00` reconciliation strip |
| `miro/03_data_lineage_flow` | `.png` (300 DPI) & `.svg` (vector) | End-to-end **Data Lineage** tracking exact row counts (`106,400`, `1,085`), SHA-256 checkpoints, `×1,000` unit conversion, `LEFT JOIN` `S19` retention, Quarantine, and Gold consumers |
| `miro/architecture_diagrams.mmd` | Mermaid source | Editable Mermaid code for Miro's native **Mermaid Diagram** plugin |

---

## 2. How to Assemble Your Miro Board in 5 Minutes

1. Sign in at [miro.com](https://miro.com) and create a new board named **`Ananya Edara — Global Trade Big Data Architecture (BST-CS4BD-08)`**.
2. Create **3 horizontal frames** (size `16:9` each):
   - **Frame 1: End-to-End Cloud & Medallion Architecture** → Drag and drop `miro/01_end_to_end_architecture.svg` (or `.png`).
   - **Frame 2: Gold Kimball Star Schema (ER Diagram)** → Drag and drop `miro/02_gold_star_schema_er.svg`.
   - **Frame 3: Data Lineage, Quality Gates & Reconciliation** → Drag and drop `miro/03_data_lineage_flow.svg`.
3. Add **4 quick color-coded Miro Sticky Notes** underneath Frame 1 for live professor Q&A callouts:
   - *Yellow (Business Decision):* "Identify resilient, diversified digital export markets (HHI < 0.15) & expose commodity/single-sector concentration risks."
   - *Green (Live MongoDB Evidence):* "AnanyaCluster (M0 Free, AWS Frankfurt): 1,085 WDI docs, 217 economies, unique index `country_iso3_1_year_1`, 0 duplicates on re-run."
   - *Blue (Engineering Trade-Off):* "DuckDB + ZSTD Parquet runs 5.8 MB in <1s locally (11.67× 1-yr scan cut); Google Colab PySpark verified exact parity (106,400 BACI, 1,085 WDI, BroadcastHashJoin, $0.00 diff)."
   - *Orange (Data Quality Catch):* "LEFT JOIN retains `S19` Taiwan ($2.47T 5-yr exports) & soft-flags missing GDP (4.79%) / internet (16.22%) instead of silent deletion."
4. Click **Share → Export board → Save as PDF / Image** for your final portfolio submission!
