# Final 10-Slide Academic Presentation Script (12-Minute Target)

**Student:** Ananya Edara (`BST-CS4BD-08` — Big Data & Business Intelligence, SRH University · Prof. Bharadwaj Pulipati)  
**Editable Deck:** `presentation/Ananya_Edara_Global_Trade_Presentation.pptx`  
**Narrative Arc:** Context (Slides 1–3) → Architecture & Quality Proof (Slides 4–6) → Conflict & Insights (Slides 7–9) → Resolution & Defense (Slide 10).

---

| Slide | Title | Visual Embedded | Target Time | Core Spoken Message |
|---:|---|---|---:|---|
| **1** | Title & Student Details | Executive Navy Title | 0:45 | Introduce Global Merchandise Trade & Economic Resilience (2020–2024) and the 5-layer portfolio scope. |
| **2** | Business Problem & Stakeholder Decision | 3 Executive Cards | 1:15 | State stakeholder decision (resilient export markets vs. HHI risk) and why Excel fails (5 real traps). |
| **3** | Data Sources & Real Integration Traps | Profiling Cards | 1:30 | Present BACI (106,400 rows) + WDI (1,085 docs), quote-sniff bug on line 41,425, 40 name conflicts, and `$2.47T` `S19` Taiwan catch. |
| **4** | Cloud Polyglot & Medallion Architecture | `miro/01_end_to_end_architecture.png` | 1:30 | Walk through live MongoDB Atlas M0 (`eu-central-1`, 1,085 docs) + live Private Amazon S3 (`eu-north-1`, 38 files / 14.75 MB, `AES256`) + DuckDB (`<1s`) + verified Colab PySpark parity (`BroadcastHashJoin`, `$0.00` diff) + Miro board (`uXjVEBg1n_Q=/`). |
| **5** | Data Engineering, Quality & Lineage | `miro/03_data_lineage_flow.png` | 1:15 | Explain SHA-256 Bronze, 16 hard rules + synthetic Quarantine proof, soft flags, live MongoDB verification, and `$0.00` diff across `$108.67T`. |
| **6** | Gold Star Schema & Semantic KPIs | `miro/02_gold_star_schema_er.png` | 1:15 | Explain separate Trade & Macro fact grains (zero GDP fan-out), `SUM/SUM` openness, and `11.67×` Hive scan reduction. |
| **7** | Executive Dashboard & Global Trajectory | `01_global_trade_trend.png` + `dashboard_desktop_overview.png` | 1:15 | Show `$17.16T → $24.18T → $22.86T` trajectory, live offline HTML demo (Year/Region/Sector/Country), and 3-page Power BI package. |
| **8** | Regional Openness, Sectors & HHI Risk | Charts `02`, `03`, `04` | 1:30 | Europe leads openness (`57.8%`), Machinery leads share (`27.0%`), Energy surged `+93%`, digital hubs keep `HHI < 0.15` vs. resource exporters `> 0.35`. |
| **9** | Day 7 ML, Governance & Limitations | `05_ml_country_trade_clusters.png` | 1:15 | Present 4 K-Means archetypes (`184` economies, PCA `66.3%`), verified Colab PySpark parity (`$108.6734T`, `$2,466.04B` Taiwan), zero-PII DPIA-lite, and goods-only scope caveat. |
| **10** | Strategic Recommendations & Conclusion | 2 Resolution Cards + Q&A Banner | 1:00 | Deliver 3 actionable analyst recommendations, summarize verified metrics (`23/23 pytest`, live MongoDB + S3 + Colab PySpark), disclose Power BI `.pbix` Windows dependency honestly, and open live Q&A. |

**Total Planned Duration:** ~12 minutes 30 seconds (ideal for a 10–15 minute academic presentation slot). Full word-for-word speaker notes are embedded directly inside the PowerPoint `.pptx` Notes pane on every slide.
