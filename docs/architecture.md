# Project Architecture & Professor Guide Verification (MongoDB Atlas + Amazon S3)

**Project:** Global Merchandise Trade & Economic Resilience Analytics (2020–2024)  
**Author:** Ananya (`BST-CS4BD-08`, SRH University)  
**Cloud Stack:** **MongoDB Atlas (Free M0 — Mandatory NoSQL)** + **Private Amazon S3 (AWS Free Tier — Boto3 & Least-Privilege IAM)** + **DuckDB Medallion Lakehouse** (with `STORAGE_MODE=local` `$0` offline fallback).

---

## 1. End-to-End Architecture Diagram (Matches Project Guide Page 9)

```mermaid
flowchart LR
    subgraph Sources["Raw Open Data Sources & Reference Lookups"]
        BACI["CEPII BACI Trade CSV<br/>106,400 rows · 226 entities · 96 HS2"]
        WDI["World Bank WDI API JSON<br/>1,085 records · 217 countries"]
        REF["Harmonized Lookups<br/>country_lookup_iso3.csv (235)<br/>hs2_product_lookup.csv (96)"]
    end

    subgraph CloudBronze["Cloud Polyglot Layer (Free Tiers · $0)"]
        S3BRZ["Private Amazon S3 — Bronze Archive<br/>(Block Public Access ON · SSE-S3 AES-256)<br/>• bronze/CEPII_BACI_Trade_2020_2024.csv<br/>• bronze/World_Bank_WDI_2020_2024.json<br/>• bronze/country_lookup_iso3.csv<br/>• bronze/hs2_product_lookup.csv"]
        MDB["MongoDB Atlas (Mandatory · Free M0)<br/>Collection: world_bank_wdi_raw<br/>Unique Index: (country_iso3, year)<br/>• 1,085 World Bank JSON docs"]
    end

    subgraph Medallion["DuckDB Medallion Engine (Python · Local Fallback Default)"]
        BRZ["Local Bronze Staging (data/bronze/)<br/>SHA-256 verified immutable copies"]
        SLV["Silver (data/silver/)<br/>Typed · Units → USD · 16 rules<br/>Soft flags (S19 Taiwan $2.47T kept)"]
        QRN["Quarantine (data/quarantine/)<br/>Failed rows + failed_rules[]"]
        GLD["Gold (data/gold/)<br/>Kimball Star Schema + KPI Marts<br/>Hive-Partitioned ZSTD Parquet"]
    end

    subgraph CloudGold["Cloud Gold Export & Consumption Layer"]
        S3GLD["Private Amazon S3 — Gold Export<br/>s3://bucket/gold/*.parquet & bi_csv/"]
        PBI["Power BI Desktop<br/>(Gold CSV/Parquet + DAX SUM/SUM)"]
        HTML["Executive Offline HTML Dashboard<br/>(Interactive Year/Region/Sector/Country)"]
        ML["Day 7 ML Extension<br/>K-Means Clustering (184 economies)"]
        SPK["Colab PySpark Mirror Notebook<br/>Broadcast Joins + Window Functions"]
    end

    BACI --> S3BRZ
    WDI --> S3BRZ
    WDI --> MDB
    REF --> S3BRZ
    S3BRZ --> BRZ
    MDB --> BRZ
    BRZ --> SLV
    BRZ --> QRN
    SLV --> GLD
    GLD --> S3GLD
    GLD --> PBI
    GLD --> HTML
    GLD --> ML
    BRZ -.-> SPK
```

---

## 2. Verification Against Project Guide & `BST-CS4BD-08` Lecture Notes

| Requirement | Implementation in This Project | Verification Status |
|---|---|---|
| **Mandatory MongoDB (Project Guide p. 9)** | **MongoDB Atlas (Free M0 Tier)** via `pymongo` storing all 1,085 World Bank WDI JSON documents with unique compound index `(country_iso3, year)` preventing duplicates. | **Verified** |
| **Cloud Object Storage (AWS S3 Bucket, p. 9)** | **Private Amazon S3 — LIVE VERIFIED (`ananya-global-trade-portfolio-2026`, AWS Stockholm `eu-north-1`)** via `boto3` + `awscrt` + AWS CLI temporary browser profile (`ananya-trade-portfolio`). **38 / 38 objects (`14.75 MB`)** verified `AES256` + SHA-256 metadata (`bronze/`: 5, `silver/`: 3, `quarantine/`: 2, `gold/`: 28) and `8/8` round-trip SHA-256 checks passed (`docs/s3_verification_results.json`). *IAM Note:* Live session ran under `AccountFullAccessRole` with strict Python bucket/prefix guardrails; least-privilege IAM policy template documented in `docs/iam_least_privilege_policy.json`. | **Live Verified** |
| **API Extraction & Lookup Requirements** | World Bank WDI JSON (`World_Bank_WDI_2020_2024.json`) originates from the **World Bank Indicators REST API v2** (`api.worldbank.org/v2/country/all/indicator/...?format=json`) and is preserved untouched in local root + archived in S3 Bronze + loaded into MongoDB Atlas. Reference lookups (`country_lookup_iso3.csv` — 235 ISO-3 codes resolving 40 name conflicts & `S19` Taiwan; `hs2_product_lookup.csv` — 96 WCO HS2 chapters) are built deterministically and archived in S3 Bronze. | **Verified** |
| **Medallion Pipeline + Quality + Reconciliation (Day 4)** | DuckDB `Bronze → Silver + Quarantine → Gold` runs in `<1s` (`0.84s`), enforces 16 validation rules, retains `S19` Taiwan (`$2,466.04B`) via `LEFT JOIN`, and reconciles Silver ↔ Gold within `< $1.00` USD tolerance (actual measured diff `$0.0000` across `$108.6734T` exports). | **Verified** |
| **Kimball Star Schema + Parquet Optimization (Day 2)** | 3 conformed dimensions + 2 facts + 3 `SUM/SUM` KPI marts; ZSTD Parquet is `2.37×` smaller than CSV; single-year Hive partition scans `11.67×` less data. | **Verified** |
| **BI Dashboards (GitHub Pages HTML + Tableau Cloud + Power BI Package, Days 5–6)** | **Live GitHub Pages Interactive HTML Dashboard** (`https://ananyaedara30-ui.github.io/global-trade-economic-resilience/`, verified Desktop `1440px` & Mobile `414px`, `0` errors) + **3 Live Verified Tableau Cloud Dashboards** (`tableau/screenshots/` & `tableau/TABLEAU_VALIDATION_REPORT.md`, alternative BI layer) + complete **3-page Power BI Desktop build package** (`powerbi/` + `data/gold/bi_csv/`). Final Power BI `.pbix` assembly remains **pending** Windows access (macOS unsupported, zero local Windows VMs, university blocks Microsoft Fabric self-service). | **HTML & Tableau Verified; Power BI `.pbix` Pending** |
| **Miro Architecture Board** | Three high-resolution diagrams (`miro/01..03`) uploaded to [Miro Board](https://miro.com/app/board/uXjVEBg1n_Q=/); anonymous/public viewing permissions not yet verified. | **Board Created; Anon Access Unverified** |
| **Optional Extensions (Days 3 & 7)** | Day 7 K-Means clustering (`184` economies → `4` archetypes + Model Card) **plus** executed Google Colab PySpark mirror (`notebooks/Colab_PySpark_Medallion_Mirror.ipynb` with saved outputs) confirming `106,400` BACI, `1,085` WDI, `0` quarantined, `BroadcastHashJoin`, `$108.6734T` exports (`assert abs(silver_exp - gold_exp) < 1.0` USD tolerance; displayed `$0.00 diff`), and `$2,466.04B` Taiwan (`S19`) parity (`< $0.5B` tolerance). | **Live Verified (Saved Outputs)** |
| **FinOps & Security ($0 Free Tiers)** | Strictly MongoDB Atlas M0 (`$0`) + AWS Free Plan S3 (`14.75 MB` inside Free Plan) + `23/23` automated `pytest` checks + offline `STORAGE_MODE=local` default. | **Verified** |
