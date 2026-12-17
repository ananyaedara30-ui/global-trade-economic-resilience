"""Phase 3A: Bronze -> Silver + Quarantine Transformation (DuckDB + Parquet).

Reads strictly from `data/bronze/` (never modifying Bronze or original files).
Applies explicit data-quality rules modelled on BST-CS4BD-08 Day 4 (Section 5.4):
- Hard validity/integrity failures route to `data/quarantine/` with `failed_rules[]`.
- Soft missing macro indicators (WDI GDP 4.79%, Internet 16.22%) and unmatched
  trade territories (e.g., `S19` Taiwan = $2.47T exports) are FLAGGED, never dropped.
- Trade values are standardized from thousand USD -> USD to align with WDI GDP.
- Outputs typed, deduplicated, sorted Parquet tables in `data/silver/`.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import duckdb

from src.utils.config import load_config

# Explicit rule registry with data-quality dimensions (Day 4, Part 4)
BACI_RULE_DIMENSIONS: dict[str, str] = {
    "iso3_present": "Completeness",
    "valid_year_range": "Validity",
    "valid_hs2_code": "Referential Integrity",
    "country_in_lookup": "Referential Integrity",
    "export_non_negative": "Validity",
    "import_non_negative": "Validity",
    "non_zero_trade_activity": "Validity",
    "flow_counts_non_negative": "Validity",
}

WDI_RULE_DIMENSIONS: dict[str, str] = {
    "iso3_present": "Completeness",
    "valid_year_range": "Validity",
    "country_in_lookup": "Referential Integrity",
    "population_positive": "Validity",
    "gdp_positive_when_present": "Validity",
    "gdp_pc_positive_when_present": "Validity",
    "internet_pct_in_bounds": "Validity",
    "urban_pct_in_bounds": "Validity",
}


def main() -> dict:
    cfg = load_config()
    cfg.silver_dir.mkdir(parents=True, exist_ok=True)
    cfg.quarantine_dir.mkdir(parents=True, exist_ok=True)

    bronze_baci = cfg.bronze_dir / "baci_trade_raw.csv"
    bronze_wdi = cfg.bronze_dir / "world_bank_wdi_raw.json"
    bronze_country = cfg.bronze_dir / "country_lookup_iso3.csv"
    bronze_hs2 = cfg.bronze_dir / "hs2_product_lookup.csv"

    for p in (bronze_baci, bronze_wdi, bronze_country, bronze_hs2):
        if not p.exists():
            raise FileNotFoundError(
                f"Missing Bronze asset: {p}. Run `python -m src.pipeline.ingest_bronze` first."
            )

    con = duckdb.connect(database=":memory:")

    # Load Bronze views (explicit CSV options prevent quote-sniffing bugs past row 20,480)
    con.execute(
        f"""
        CREATE VIEW bronze_baci AS
        SELECT * FROM read_csv(
            '{bronze_baci.as_posix()}',
            header=true,
            delim=',',
            quote='"',
            escape='"',
            types={{'hs2_product_chapter': 'VARCHAR'}}
        )
        """
    )
    con.execute(
        f"""
        CREATE VIEW bronze_wdi AS
        SELECT * FROM read_json_auto('{bronze_wdi.as_posix()}')
        """
    )
    con.execute(
        f"""
        CREATE VIEW bronze_country AS
        SELECT * FROM read_csv(
            '{bronze_country.as_posix()}',
            header=true,
            delim=',',
            quote='"',
            escape='"'
        )
        """
    )
    con.execute(
        f"""
        CREATE VIEW bronze_hs2 AS
        SELECT * FROM read_csv(
            '{bronze_hs2.as_posix()}',
            header=true,
            delim=',',
            quote='"',
            escape='"',
            types={{'hs2_product_chapter': 'VARCHAR'}}
        )
        """
    )

    # -------------------------------------------------------------------------
    # 1. Validate World Bank WDI (Bronze -> Silver + Quarantine)
    # -------------------------------------------------------------------------
    con.execute(
        """
        CREATE TABLE wdi_validated AS
        SELECT
            UPPER(TRIM(CAST(w.country_iso3 AS VARCHAR))) AS country_iso3,
            CAST(w.year AS INTEGER) AS year,
            TRIM(CAST(w.country_name AS VARCHAR)) AS source_country_name,
            CAST(w.gdp_current_usd AS DOUBLE) AS gdp_current_usd,
            CAST(w.gdp_per_capita_usd AS DOUBLE) AS gdp_per_capita_usd,
            CAST(w.population AS BIGINT) AS population,
            CAST(w.internet_users_pct AS DOUBLE) AS internet_users_pct,
            CAST(w.urban_population_pct AS DOUBLE) AS urban_population_pct,
            [r FOR r IN [
                CASE WHEN NOT COALESCE(LENGTH(TRIM(CAST(w.country_iso3 AS VARCHAR))) = 3, FALSE)
                     THEN 'iso3_present' END,
                CASE WHEN NOT COALESCE(CAST(w.year AS INTEGER) BETWEEN 2020 AND 2024, FALSE)
                     THEN 'valid_year_range' END,
                CASE WHEN c.country_iso3 IS NULL
                     THEN 'country_in_lookup' END,
                CASE WHEN NOT COALESCE(CAST(w.population AS BIGINT) > 0, FALSE)
                     THEN 'population_positive' END,
                CASE WHEN w.gdp_current_usd IS NOT NULL AND NOT COALESCE(CAST(w.gdp_current_usd AS DOUBLE) > 0, FALSE)
                     THEN 'gdp_positive_when_present' END,
                CASE WHEN w.gdp_per_capita_usd IS NOT NULL AND NOT COALESCE(CAST(w.gdp_per_capita_usd AS DOUBLE) > 0, FALSE)
                     THEN 'gdp_pc_positive_when_present' END,
                CASE WHEN w.internet_users_pct IS NOT NULL AND NOT COALESCE(CAST(w.internet_users_pct AS DOUBLE) BETWEEN 0 AND 100, FALSE)
                     THEN 'internet_pct_in_bounds' END,
                CASE WHEN w.urban_population_pct IS NOT NULL AND NOT COALESCE(CAST(w.urban_population_pct AS DOUBLE) BETWEEN 0 AND 100, FALSE)
                     THEN 'urban_pct_in_bounds' END
            ] IF r IS NOT NULL] AS failed_rules
        FROM bronze_wdi w
        LEFT JOIN bronze_country c
          ON UPPER(TRIM(CAST(w.country_iso3 AS VARCHAR))) = c.country_iso3
        """
    )

    con.execute(
        """
        CREATE TABLE wdi_passed_pre_dedup AS
        SELECT * EXCLUDE (failed_rules)
        FROM wdi_validated
        WHERE len(failed_rules) = 0
        """
    )

    # Deduplicate on composite grain (country_iso3, year) and enrich with clean flags/tiers
    con.execute(
        """
        CREATE TABLE silver_wdi_macro AS
        SELECT DISTINCT ON (w.country_iso3, w.year)
            w.country_iso3,
            w.year,
            c.standard_country_name,
            c.geographic_region,
            w.gdp_current_usd,
            w.gdp_per_capita_usd,
            w.population,
            w.internet_users_pct,
            w.urban_population_pct,
            (w.gdp_current_usd IS NULL) AS is_gdp_missing,
            (w.internet_users_pct IS NULL) AS is_internet_missing,
            CASE
                WHEN w.gdp_per_capita_usd IS NULL THEN 'Unclassified (No GDP)'
                WHEN w.gdp_per_capita_usd >= 14005 THEN 'High Income'
                WHEN w.gdp_per_capita_usd >= 4516 THEN 'Upper-Middle Income'
                WHEN w.gdp_per_capita_usd >= 1146 THEN 'Lower-Middle Income'
                ELSE 'Low Income'
            END AS income_tier,
            CASE
                WHEN w.internet_users_pct IS NULL THEN 'Unclassified (No Internet Data)'
                WHEN w.internet_users_pct >= 75.0 THEN 'High Digital (>=75%)'
                WHEN w.internet_users_pct >= 40.0 THEN 'Medium Digital (40-75%)'
                ELSE 'Low Digital (<40%)'
            END AS digital_tier
        FROM wdi_passed_pre_dedup w
        INNER JOIN bronze_country c
          ON w.country_iso3 = c.country_iso3
        ORDER BY w.year, w.country_iso3
        """
    )

    con.execute(
        """
        CREATE TABLE quarantine_wdi_macro AS
        SELECT * FROM wdi_validated WHERE len(failed_rules) > 0
        """
    )

    # -------------------------------------------------------------------------
    # 2. Validate CEPII BACI Trade (Bronze -> Silver + Quarantine)
    # -------------------------------------------------------------------------
    con.execute(
        """
        CREATE TABLE baci_validated AS
        SELECT
            UPPER(TRIM(CAST(b.country_iso3 AS VARCHAR))) AS country_iso3,
            CAST(b.year AS INTEGER) AS year,
            CAST(b.baci_country_code AS INTEGER) AS baci_country_code,
            TRIM(CAST(b.country_name AS VARCHAR)) AS source_country_name,
            LPAD(TRIM(CAST(b.hs2_product_chapter AS VARCHAR)), 2, '0') AS hs2_product_chapter,
            CAST(b.export_value_thousand_usd AS DOUBLE) AS export_value_thousand_usd,
            CAST(b.import_value_thousand_usd AS DOUBLE) AS import_value_thousand_usd,
            CAST(b.export_flow_count AS BIGINT) AS export_flow_count,
            CAST(b.import_flow_count AS BIGINT) AS import_flow_count,
            [r FOR r IN [
                CASE WHEN NOT COALESCE(LENGTH(TRIM(CAST(b.country_iso3 AS VARCHAR))) = 3, FALSE)
                     THEN 'iso3_present' END,
                CASE WHEN NOT COALESCE(CAST(b.year AS INTEGER) BETWEEN 2020 AND 2024, FALSE)
                     THEN 'valid_year_range' END,
                CASE WHEN h.hs2_product_chapter IS NULL
                     THEN 'valid_hs2_code' END,
                CASE WHEN c.country_iso3 IS NULL
                     THEN 'country_in_lookup' END,
                CASE WHEN NOT COALESCE(CAST(b.export_value_thousand_usd AS DOUBLE) >= 0, FALSE)
                     THEN 'export_non_negative' END,
                CASE WHEN NOT COALESCE(CAST(b.import_value_thousand_usd AS DOUBLE) >= 0, FALSE)
                     THEN 'import_non_negative' END,
                CASE WHEN NOT COALESCE(
                        CAST(b.export_value_thousand_usd AS DOUBLE)
                      + CAST(b.import_value_thousand_usd AS DOUBLE) > 0, FALSE)
                     THEN 'non_zero_trade_activity' END,
                CASE WHEN NOT COALESCE(
                        CAST(b.export_flow_count AS BIGINT) >= 0
                    AND CAST(b.import_flow_count AS BIGINT) >= 0, FALSE)
                     THEN 'flow_counts_non_negative' END
            ] IF r IS NOT NULL] AS failed_rules
        FROM bronze_baci b
        LEFT JOIN bronze_country c
          ON UPPER(TRIM(CAST(b.country_iso3 AS VARCHAR))) = c.country_iso3
        LEFT JOIN bronze_hs2 h
          ON LPAD(TRIM(CAST(b.hs2_product_chapter AS VARCHAR)), 2, '0') = h.hs2_product_chapter
        """
    )

    con.execute(
        """
        CREATE TABLE baci_passed_pre_dedup AS
        SELECT * EXCLUDE (failed_rules)
        FROM baci_validated
        WHERE len(failed_rules) = 0
        """
    )

    # Standardize units (thousand USD -> USD), deduplicate on composite grain,
    # and LEFT JOIN WDI flags so S19 (Taiwan, $2.47T exports) is preserved!
    con.execute(
        """
        CREATE TABLE silver_baci_trade AS
        SELECT DISTINCT ON (b.country_iso3, b.year, b.hs2_product_chapter)
            b.country_iso3,
            b.year,
            b.hs2_product_chapter,
            c.standard_country_name,
            c.geographic_region,
            h.hs2_description,
            h.sector_group,
            ROUND(b.export_value_thousand_usd * 1000.0, 2) AS export_value_usd,
            ROUND(b.import_value_thousand_usd * 1000.0, 2) AS import_value_usd,
            ROUND((b.export_value_thousand_usd + b.import_value_thousand_usd) * 1000.0, 2) AS total_trade_usd,
            ROUND((b.export_value_thousand_usd - b.import_value_thousand_usd) * 1000.0, 2) AS trade_balance_usd,
            b.export_flow_count,
            b.import_flow_count,
            (w.country_iso3 IS NOT NULL) AS has_wdi_record,
            COALESCE(NOT w.is_gdp_missing, FALSE) AS has_valid_gdp,
            COALESCE(NOT w.is_internet_missing, FALSE) AS has_valid_internet_pct
        FROM baci_passed_pre_dedup b
        INNER JOIN bronze_country c
          ON b.country_iso3 = c.country_iso3
        INNER JOIN bronze_hs2 h
          ON b.hs2_product_chapter = h.hs2_product_chapter
        LEFT JOIN silver_wdi_macro w
          ON b.country_iso3 = w.country_iso3 AND b.year = w.year
        ORDER BY b.year, b.country_iso3, b.hs2_product_chapter
        """
    )

    con.execute(
        """
        CREATE TABLE quarantine_baci_trade AS
        SELECT * FROM baci_validated WHERE len(failed_rules) > 0
        """
    )

    # -------------------------------------------------------------------------
    # 3. Export Silver & Quarantine Parquet files (ZSTD compressed)
    # -------------------------------------------------------------------------
    silver_baci_path = cfg.silver_dir / "silver_baci_trade.parquet"
    silver_wdi_path = cfg.silver_dir / "silver_wdi_macro.parquet"
    quar_baci_path = cfg.quarantine_dir / "quarantine_baci_trade.parquet"
    quar_wdi_path = cfg.quarantine_dir / "quarantine_wdi_macro.parquet"

    con.execute(
        f"COPY silver_baci_trade TO '{silver_baci_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)"
    )
    con.execute(
        f"COPY silver_wdi_macro TO '{silver_wdi_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)"
    )
    con.execute(
        f"COPY quarantine_baci_trade TO '{quar_baci_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)"
    )
    con.execute(
        f"COPY quarantine_wdi_macro TO '{quar_wdi_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)"
    )

    # -------------------------------------------------------------------------
    # 4. Collect Quality Accounting Metrics & Assert Exact Conservation
    # -------------------------------------------------------------------------
    def _counts(validated_tbl: str, pre_dedup_tbl: str, silver_tbl: str, quar_tbl: str) -> dict:
        n_bronze = con.execute(f"SELECT COUNT(*) FROM {validated_tbl}").fetchone()[0]
        n_quar = con.execute(f"SELECT COUNT(*) FROM {quar_tbl}").fetchone()[0]
        n_pre = con.execute(f"SELECT COUNT(*) FROM {pre_dedup_tbl}").fetchone()[0]
        n_silver = con.execute(f"SELECT COUNT(*) FROM {silver_tbl}").fetchone()[0]
        n_dups = n_pre - n_silver
        assert n_quar + n_dups + n_silver == n_bronze, (
            f"Row accounting mismatch on {silver_tbl}: "
            f"{n_quar} + {n_dups} + {n_silver} != {n_bronze}"
        )
        by_rule_rows = con.execute(
            f"""
            SELECT rule, COUNT(*) AS cnt
            FROM (SELECT UNNEST(failed_rules) AS rule FROM {quar_tbl})
            GROUP BY rule
            ORDER BY cnt DESC
            """
        ).fetchall()
        return {
            "rows_bronze": int(n_bronze),
            "rows_quarantined": int(n_quar),
            "duplicates_removed": int(n_dups),
            "rows_silver": int(n_silver),
            "quarantined_by_rule": {r: int(c) for r, c in by_rule_rows},
        }

    baci_stats = _counts(
        "baci_validated", "baci_passed_pre_dedup", "silver_baci_trade", "quarantine_baci_trade"
    )
    wdi_stats = _counts(
        "wdi_validated", "wdi_passed_pre_dedup", "silver_wdi_macro", "quarantine_wdi_macro"
    )

    # Soft completeness flags (flagged, NOT removed)
    soft_flags = con.execute(
        """
        SELECT
            (SELECT SUM(CASE WHEN NOT has_wdi_record THEN 1 ELSE 0 END) FROM silver_baci_trade) AS baci_no_wdi_rows,
            (SELECT SUM(CASE WHEN NOT has_valid_gdp THEN 1 ELSE 0 END) FROM silver_baci_trade) AS baci_no_gdp_rows,
            (SELECT SUM(CASE WHEN country_iso3 = 'S19' THEN export_value_usd ELSE 0 END) FROM silver_baci_trade) AS s19_preserved_exports_usd,
            (SELECT SUM(CASE WHEN is_gdp_missing THEN 1 ELSE 0 END) FROM silver_wdi_macro) AS wdi_missing_gdp_rows,
            (SELECT SUM(CASE WHEN is_internet_missing THEN 1 ELSE 0 END) FROM silver_wdi_macro) AS wdi_missing_internet_rows,
            (SELECT SUM(export_value_usd) FROM silver_baci_trade) AS silver_total_exports_usd,
            (SELECT SUM(import_value_usd) FROM silver_baci_trade) AS silver_total_imports_usd
        """
    ).fetchone()

    metrics = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "baci": baci_stats,
        "wdi": wdi_stats,
        "soft_flags": {
            "baci_rows_without_wdi_record": int(soft_flags[0]),
            "baci_rows_without_valid_gdp": int(soft_flags[1]),
            "s19_taiwan_preserved_exports_usd": round(float(soft_flags[2]), 2),
            "wdi_rows_missing_gdp": int(soft_flags[3]),
            "wdi_rows_missing_internet_pct": int(soft_flags[4]),
        },
        "silver_totals": {
            "total_exports_usd": round(float(soft_flags[5]), 2),
            "total_imports_usd": round(float(soft_flags[6]), 2),
        },
        "storage_bytes": {
            "bronze_baci_csv": bronze_baci.stat().st_size,
            "silver_baci_parquet": silver_baci_path.stat().st_size,
            "bronze_wdi_json": bronze_wdi.stat().st_size,
            "silver_wdi_parquet": silver_wdi_path.stat().st_size,
        },
    }

    metrics_path = cfg.silver_dir / "_silver_quality_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    print("=" * 72)
    print("Phase 3A Silver + Quarantine Complete (DuckDB + ZSTD Parquet)")
    print("=" * 72)
    print(
        f"BACI : bronze={baci_stats['rows_bronze']:,} -> silver={baci_stats['rows_silver']:,} "
        f"| quarantined={baci_stats['rows_quarantined']:,} | dups={baci_stats['duplicates_removed']:,}"
    )
    print(
        f"WDI  : bronze={wdi_stats['rows_bronze']:,} -> silver={wdi_stats['rows_silver']:,} "
        f"| quarantined={wdi_stats['rows_quarantined']:,} | dups={wdi_stats['duplicates_removed']:,}"
    )
    print(
        f"Soft flags preserved: S19 exports=${metrics['soft_flags']['s19_taiwan_preserved_exports_usd']/1e9:,.2f}B "
        f"| WDI missing GDP={metrics['soft_flags']['wdi_rows_missing_gdp']} "
        f"| WDI missing Internet={metrics['soft_flags']['wdi_rows_missing_internet_pct']}"
    )
    print(
        f"Compression (BACI): CSV {bronze_baci.stat().st_size/1e6:.2f} MB -> "
        f"Parquet {silver_baci_path.stat().st_size/1e6:.2f} MB "
        f"({bronze_baci.stat().st_size / silver_baci_path.stat().st_size:.2f}x smaller)"
    )
    return metrics


if __name__ == "__main__":
    main()
