# ADR-0003: Hard Quarantine vs. Soft Flagging & Non-Additive Ratio Policy

## Status
Accepted (2026-12-16)

## Context
During Silver transformation (`src/pipeline/transform_silver.py`) and Gold KPI modelling (`src/pipeline/build_gold.py`), two data-quality trade-offs directly impact KPI trustworthiness:

1. **Missing World Bank WDI Values:** `gdp_current_usd` is NULL in 52 of 1,085 records (4.79%) and `internet_users_pct` is NULL in 176 records (16.22%). If these rows were quarantined, we would lose valid population and urbanization figures for those countries and silently reduce macro coverage.
2. **Non-Additive Ratios in Regional Roll-Ups (Day 2 & Days 5–6):** Metrics like **Trade Openness (% of GDP)**, **Export-to-Import Ratio**, and **GDP per Capita** cannot be averaged across countries (`AVG(trade_openness_pct)` gives Aruba the same weight as China or Germany!).

## Options Considered
1. **Quarantine any row with any NULL value & average country ratios in BI:** Causes heavy data loss (16%+ of WDI rows dropped) and mathematically biased regional KPIs.
2. **Impute missing GDP/internet values using regional means:** Invents macroeconomic statistics for non-reporting states, violating data-veracity governance.
3. **Separate Hard Validity Rules (Quarantine) from Soft Completeness Flags (Retain & Flag), and enforce strict `SUM / SUM` formulas in Gold:** Preserves all honest observations while guaranteeing zero silent distortion.

## Decision
We adopt **Option 3**:
- **Hard Quarantine Rules (16 total — 8 BACI, 8 WDI):** Any structurally invalid record (missing ISO-3, out-of-range year, negative trade/population, out-of-bounds percentage, or unmapped code) is routed to `data/quarantine/` with its exact `failed_rules[]` list.
- **Soft Completeness Flags:** Missing WDI `gdp_current_usd` and `internet_users_pct` stay in Silver with explicit boolean flags (`is_gdp_missing`, `is_internet_missing`) and `'Unclassified'` tiers.
- **Strict `SUM / SUM` Semantic Ratios:** Regional Trade Openness is computed strictly as `100 * SUM(trade_usd WHERE has_valid_gdp) / SUM(gdp_current_usd)`, matching the numerator and denominator scope exactly.

## Consequences
- **Positive:** Zero fabricated values; exact mathematical reconciliation between Silver and all Gold tables; directly satisfies Day 4 §5.3 and Days 5–6 Part 6 anti-mistake rules.
- **Negative / Risks:** Downstream analysts must filter or check `has_valid_gdp` when building custom GDP charts. Mitigated by providing pre-validated Gold KPI marts and documenting every rule in `docs/data_quality_report.md`.
