# Model Card — Country Trade-Profile Clustering (Day 7 ML Extension)

- **Generated:** 2026-12-16 23:56:20 UTC
- **Author:** Ananya (`BST-CS4BD-08`, SRH University)
- **Model Type:** Unsupervised K-Means Clustering (`scikit-learn`, `k = 4`, `StandardScaler` preprocessing, `random_state = 42`)
- **Training Data Source:** Strictly Gold Parquet Mart (`data/gold/mart_country_year_kpis.parquet`, 2020–2024 country-level feature aggregation)

---

## 1. Intended Use & Out-of-Scope Uses

- **Intended Use:** Exploratory market segmentation to help trade & supply-chain analysts group economies by structural export scale, diversification risk (HHI), macro openness, and digital readiness.
- **Out-of-Scope Uses:** Not intended for sovereign credit scoring, tariff setting, lending decisions, or automated sanctions/compliance screening. Unsupervised clusters summarize historical merchandise patterns (2020–2024) and exclude services trade.

---

## 2. Features & Data Coverage

- **Economies clustered:** **184** countries with complete 2020–2024 non-null macro & trade features.
- **Economies excluded (transparently flagged):** **42** territories lacking World Bank WDI GDP or internet series (most notably `S19` Taiwan, plus small island/remote territories).
- **Six Standardized Input Features:**
  1. `log1p(avg_exports_usd / 1e6)` — log-scaled merchandise export size (prevents mega-economies from dominating Euclidean distances).
  2. `log1p(avg_gdp_per_capita_usd)` — log-scaled economic prosperity.
  3. `log1p(openness_5y_pct)` — log-scaled 5-year `SUM / SUM` trade openness (% of GDP).
  4. `avg_export_hhi` — average HS2 product concentration index (`0` = diversified, `1` = concentrated).
  5. `avg_internet_users_pct` — average population internet penetration (%).
  6. `avg_active_chapters` — average number of active exported HS2 product chapters (out of 96).

---

## 3. Model Selection & Evaluation (Elbow & Silhouette Analysis)

| `k` (Clusters) | Inertia (WCSS) | Silhouette Score |
|---:|---:|---:|
| 2 | 745.9 | 0.3294 |
| 3 | 605.9 | 0.3272 |
| 4 **(selected)** | 529.3 | 0.2185 |
| 5 | 458.7 | 0.2439 |
| 6 | 407.9 | 0.2575 |
| 7 | 366.3 | 0.2616 |

- **Selected `k = 4`:** Silhouette score = **0.2185** (while `k = 3` maximizes raw Silhouette at 0.3272, `k = 4` separates niche/commodity micro-exporters from low-internet developing markets for stronger stakeholder interpretability); 2D PCA explains **66.3%** of standardized feature variance (PC1 = 45.4%, PC2 = 20.9%).

---

## 4. Discovered Trade Archetypes (Cluster Centroid Profiles)

| Trade Archetype | Countries | Median Exports ($B/yr) | Median GDP/Capita | Median Openness (%) | Median HHI | Median Internet (%) | Median Active HS2 | Top Examples |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Diversified Digital & Industrial Hubs** | 57 | $182.42B | $33,291 | 68.3% | 0.113 | 92.0% | 96 | China, United States, Germany, Japan, South Korea |
| **Connected Mid-Size Economies** | 59 | $10.66B | $6,058 | 66.7% | 0.122 | 75.1% | 95 | India, Indonesia, South Africa, Philippines, Argentina |
| **Emerging & Developing Markets** | 41 | $5.99B | $1,112 | 48.5% | 0.308 | 29.6% | 92 | Iraq, Nigeria, Bangladesh, Algeria, Angola |
| **Commodity & Niche-Concentrated Exporters** | 27 | $0.19B | $6,060 | 63.5% | 0.370 | 72.0% | 73 | Libya, Equatorial Guinea, Suriname, Marshall Islands, Seychelles |

---

## 5. Ethical & Methodological Caveats

- **Coverage exclusion:** Excluding 42 territories without complete WDI series (including `S19` Taiwan) prevents imputed fabrication but means analysts must still monitor Taiwan separately in semiconductor sourcing (already highlighted in our Gold BI dashboard).
- **Merchandise-only bias:** Service-oriented economies (e.g., Luxembourg, Ireland, India IT services) appear less export-diverse in goods-only customs data than in total balance-of-payments trade.
- **Day 7 Big Data Principle:** Feature engineering runs inside the analytical SQL engine (DuckDB / Spark on Gold), while K-Means trains in `< 0.1s` on one machine over the compact 184-row feature table — avoiding unnecessary distributed MLlib overhead (COST principle, Day 3 & Day 7).
