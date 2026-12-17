# ADR-0002: ISO-3 Country Harmonization & `S19` (Taiwan) Retention Policy

## Status
Accepted (2026-12-16)

## Context
Phase 1 read-only profiling (`docs/source_profile_report.md`) uncovered two critical integration risks between `CEPII_BACI_Trade_2020_2024.csv` and `World_Bank_WDI_2020_2024.json`:

1. **40 Country-Name Discrepancies:** 40 shared ISO-3 codes use different names across the two sources (e.g., `BOL` is `"Bolivia (Plurinational State of)"` in BACI vs `"Bolivia"` in WDI; `BHS` is `"Bahamas"` vs `"Bahamas, The"`). Joining on `country_name` would fail or silently drop countries.
2. **Unmatched Trade Territories (`S19` = \$2.47 Trillion):** 18 BACI territories are absent from World Bank WDI (92.04% country key coverage, 93.01% row coverage). One single code — **`S19` ("Other Asia, nes", which represents Taiwan in UN Comtrade / CEPII BACI)** — accounts for **\$2,466.04 billion (\$2.47 trillion)** in exports over 2020–2024 (heavily concentrated in semiconductors and electronics, HS chapters 84–85).

## Options Considered
1. **Use an `INNER JOIN` on `(country_iso3, year)` and drop unmatched territories:** Simplest, but silently erases \$2.47T of global merchandise trade and breaks global export = import reconciliation.
2. **Join on `country_name`:** Fails on 40 countries due to punctuation/naming differences.
3. **Create a conformed ISO-3 lookup table (`country_lookup_iso3.csv`) archived in Private Amazon S3 Bronze, join strictly on `country_iso3`, and retain all BACI trade flows via `LEFT JOIN` with explicit `has_wdi_macro` quality flags:** Preserves 100% of valid trade value while making missing macro indicators transparent.

## Decision
We adopt **Option 3**:
- Generate `country_lookup_iso3.csv` covering all **235** distinct ISO-3 codes across BACI and WDI, assigning a single `standard_country_name`, a `geographic_region`, source-presence flags (`in_baci`, `in_wdi`), and an explicit note for `S19` (`Taiwan (Other Asia, nes)`).
- Archive `country_lookup_iso3.csv` alongside `CEPII_BACI_Trade_2020_2024.csv` and `World_Bank_WDI_2020_2024.json` in Private Amazon S3 Bronze (with local Bronze fallback).
- In Phase 3 (Silver & Gold), join trade and macro tables strictly on `(country_iso3, year)` using a **`LEFT JOIN`** (never dropping `S19` from trade totals) and compute GDP-based ratios (such as Trade Openness `% of GDP`) only across records where `has_valid_gdp = TRUE`, transparently reporting coverage in the Data Quality Report.

## Consequences
- **Positive:** Zero silent revenue/trade loss; global BACI exports reconcile cleanly to Gold; dashboards display clean, consistent country names and geographic regions.
- **Negative / Risks:** Trade-to-GDP KPIs cover 89.18% of BACI rows rather than 100%. Mitigated by showing exact GDP coverage in the KPI glossary and quality badge.
