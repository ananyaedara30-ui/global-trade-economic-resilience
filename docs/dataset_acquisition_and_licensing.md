# Dataset Acquisition, Provenance & Licensing Guide

**Student:** Ananya Edara (`BST-CS4BD-08`, SRH University)  
Because raw and processed datasets are intentionally excluded from Git (`.gitignore` blocks `*.csv`, `*.json`, `*.parquet`), follow these steps to reproduce both datasets legally and cleanly.

---

## 1. Licensing & Attribution

| Dataset | Publisher | Licence | Required Attribution |
|---|---|---|---|
| **CEPII BACI** (`CEPII_BACI_Trade_2020_2024.csv`) | CEPII (Centre d'Études Prospectives et d'Informations Internationales) | Open academic/research data | Cite: *Gaulier, G. & Zignago, S. (2010). BACI: International Trade Database at the Product-Level. CEPII Working Paper 2010-23.* |
| **World Bank WDI** (`World_Bank_WDI_2020_2024.json`) | The World Bank Open Data | **CC-BY-4.0** (Creative Commons Attribution 4.0) | Cite: *World Bank, World Development Indicators (WDI), accessed via World Bank REST API v2.* |
| **HS2 Product Classification** (`hs2_product_lookup.csv`) | World Customs Organization (WCO) | Public international tariff standard | Standard 2-digit Harmonized System chapter titles (01–97, excl. reserved 77). |

---

## 2. How to Reproduce the Two Input Files Locally

1. **CEPII BACI Trade CSV (`CEPII_BACI_Trade_2020_2024.csv`):**
   - Download the **BACI HS17 / HS22** release covering **2020–2024** plus `country_codes_V202501.csv` from [cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37](https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37).
   - Aggregate bilateral HS6 flows (`t`, `i`, `j`, `k`, `v`) to `(country_iso3, year, hs2_product_chapter)` summing exporter flows (`export_value_thousand_usd`, `export_flow_count`) and importer flows (`import_value_thousand_usd`, `import_flow_count`), where `hs2_product_chapter = substr(lpad(k, 6, '0'), 1, 2)`.
   - Place the file in the project root as `CEPII_BACI_Trade_2020_2024.csv`.

2. **World Bank WDI JSON (`World_Bank_WDI_2020_2024.json`):**
   - Query the public **World Bank Indicators REST API v2** (`https://api.worldbank.org/v2/country/all/indicator/<CODE>?date=2020:2024&format=json&per_page=20000`) for the 5 indicators:
     - `NY.GDP.MKTP.CD` (`gdp_current_usd`)
     - `NY.GDP.PCAP.CD` (`gdp_per_capita_usd`)
     - `SP.POP.TOTL` (`population`)
     - `IT.NET.USER.ZS` (`internet_users_pct`)
     - `SP.URB.TOTL.IN.ZS` (`urban_population_pct`)
   - Filter out regional/income aggregate codes (keeping the 217 sovereign economies/territories), pivot into one JSON record per `(country_iso3, year)` preserving `null` for missing observations, and save as `World_Bank_WDI_2020_2024.json` in the project root.

3. **Run the Full Pipeline Offline (`$0`):**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python -m src.pipeline.run
   python -m dashboard.build_bi_report
   python -m src.ml.country_clustering
   pytest
   ```
