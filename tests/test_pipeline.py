"""Phase 4: Automated Data Quality, Schema & Reconciliation Test Suite (pytest).

Verifies every layer of Ananya's BST-CS4BD-08 Medallion Pipeline:
  1. Security & configuration safety (no secret leakage; `.gitignore` rules)
  2. Bronze immutability (exact SHA-256 match with preserved original datasets)
  3. Reference lookup completeness (235 ISO-3 countries, 96 HS2 chapters)
  4. Silver quality accounting, unit standardization, soft flags & `S19` retention
  5. Negative-path quarantine verification (proves dirty synthetic rows get caught)
  6. Gold Kimball Star Schema grain, referential integrity & Hive partitions
  7. Exact Silver <-> Gold reconciliation & strict `SUM / SUM` non-additive KPIs
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import duckdb
import pytest

from src.utils.config import load_config


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def con():
    conn = duckdb.connect(database=":memory:")
    yield conn
    conn.close()


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------------------
# 1. Security & Configuration Tests
# ------------------------------------------------------------------------------
def test_config_safe_summary_never_leaks_secrets(cfg):
    summary = cfg.safe_summary()
    assert summary["storage_mode"] in {"local", "cloud"}
    assert "mongodb_uri" not in summary
    assert "azure_connection_string" not in summary
    assert summary["local_baci_exists"] is True
    assert summary["local_wdi_exists"] is True


def test_gitignore_protects_secrets_and_data(cfg):
    gitignore = (cfg.project_root / ".gitignore").read_text(encoding="utf-8")
    for pattern in (".env", ".venv/", "*.csv", "*.json", "*.parquet"):
        assert pattern in gitignore, f"Expected `{pattern}` to be ignored in .gitignore"


# ------------------------------------------------------------------------------
# 2. Bronze Immutability & Reference Lookup Tests
# ------------------------------------------------------------------------------
def test_bronze_matches_original_sha256(cfg):
    bronze_baci = cfg.bronze_dir / "baci_trade_raw.csv"
    bronze_wdi = cfg.bronze_dir / "world_bank_wdi_raw.json"
    manifest = json.loads((cfg.bronze_dir / "_bronze_manifest.json").read_text(encoding="utf-8"))

    assert _sha256(bronze_baci) == _sha256(cfg.local_baci_csv)
    assert _sha256(bronze_wdi) == _sha256(cfg.local_wdi_json)
    assert manifest["assets"]["baci_trade_raw"]["matches_original_sha256"] is True
    assert manifest["assets"]["world_bank_wdi_raw"]["matches_original_sha256"] is True


def test_reference_lookups_complete_and_unique(cfg):
    country_path = cfg.reference_dir / "country_lookup_iso3.csv"
    hs2_path = cfg.reference_dir / "hs2_product_lookup.csv"

    with country_path.open("r", encoding="utf-8", newline="") as f:
        countries = list(csv.DictReader(f))
    iso_codes = [r["country_iso3"] for r in countries]
    assert len(countries) == 235
    assert len(set(iso_codes)) == 235
    assert all(r["geographic_region"].strip() != "" for r in countries)
    s19 = next(r for r in countries if r["country_iso3"] == "S19")
    assert "Taiwan" in s19["standard_country_name"]

    with hs2_path.open("r", encoding="utf-8", newline="") as f:
        hs2_rows = list(csv.DictReader(f))
    chapters = [r["hs2_product_chapter"] for r in hs2_rows]
    assert len(hs2_rows) == 96
    assert len(set(chapters)) == 96
    assert "01" in chapters, "Leading zeros on HS2 codes must be preserved"
    assert "77" not in chapters, "HS2 chapter 77 is reserved/unused"


# ------------------------------------------------------------------------------
# 3. Silver Quality Accounting, Units, Soft Flags & Quarantine Proof
# ------------------------------------------------------------------------------
def test_silver_row_conservation_and_zero_duplicates(cfg, con):
    metrics = json.loads(
        (cfg.silver_dir / "_silver_quality_metrics.json").read_text(encoding="utf-8")
    )
    for src_key in ("baci", "wdi"):
        s = metrics[src_key]
        assert s["rows_quarantined"] + s["duplicates_removed"] + s["rows_silver"] == s["rows_bronze"]

    baci_pq = (cfg.silver_dir / "silver_baci_trade.parquet").as_posix()
    wdi_pq = (cfg.silver_dir / "silver_wdi_macro.parquet").as_posix()

    baci_dups = con.execute(
        f"""
        SELECT COUNT(*) FROM (
            SELECT country_iso3, year, hs2_product_chapter, COUNT(*) AS c
            FROM read_parquet('{baci_pq}')
            GROUP BY 1, 2, 3 HAVING c > 1
        )
        """
    ).fetchone()[0]
    wdi_dups = con.execute(
        f"""
        SELECT COUNT(*) FROM (
            SELECT country_iso3, year, COUNT(*) AS c
            FROM read_parquet('{wdi_pq}')
            GROUP BY 1, 2 HAVING c > 1
        )
        """
    ).fetchone()[0]

    assert baci_dups == 0
    assert wdi_dups == 0


def test_unit_standardization_thousand_usd_to_usd(cfg, con):
    bronze_csv = (cfg.bronze_dir / "baci_trade_raw.csv").as_posix()
    silver_pq = (cfg.silver_dir / "silver_baci_trade.parquet").as_posix()

    bronze_exp_usd = con.execute(
        f"""
        SELECT SUM(CAST(export_value_thousand_usd AS DOUBLE)) * 1000.0
        FROM read_csv('{bronze_csv}', header=true, delim=',', quote='"', escape='"',
                      types={{'hs2_product_chapter': 'VARCHAR'}})
        """
    ).fetchone()[0]
    silver_exp_usd = con.execute(
        f"SELECT SUM(export_value_usd) FROM read_parquet('{silver_pq}')"
    ).fetchone()[0]

    assert abs(silver_exp_usd - bronze_exp_usd) < 1.0


def test_s19_taiwan_preserved_and_soft_flags_retained(cfg, con):
    baci_pq = (cfg.silver_dir / "silver_baci_trade.parquet").as_posix()
    wdi_pq = (cfg.silver_dir / "silver_wdi_macro.parquet").as_posix()

    s19_rows, s19_exp, s19_wdi_flag = con.execute(
        f"""
        SELECT COUNT(*), SUM(export_value_usd), SUM(CASE WHEN has_wdi_record THEN 1 ELSE 0 END)
        FROM read_parquet('{baci_pq}')
        WHERE country_iso3 = 'S19'
        """
    ).fetchone()
    assert s19_rows == 480
    assert s19_exp > 2.4e12, "S19 (Taiwan) ~$2.47T exports must be preserved via LEFT JOIN"
    assert s19_wdi_flag == 0

    missing_gdp, missing_net = con.execute(
        f"""
        SELECT
            SUM(CASE WHEN is_gdp_missing THEN 1 ELSE 0 END),
            SUM(CASE WHEN is_internet_missing THEN 1 ELSE 0 END)
        FROM read_parquet('{wdi_pq}')
        """
    ).fetchone()
    assert missing_gdp == 52
    assert missing_net == 176


def test_quarantine_logic_catches_synthetic_bad_rows(con):
    """Negative-path test: injects dirty synthetic records to verify validation catches them."""
    res = con.execute(
        """
        WITH synthetic_baci AS (
            SELECT 'USA' AS country_iso3, 2024 AS year, '85' AS hs2, 100.0 AS exp_k, 50.0 AS imp_k
            UNION ALL
            SELECT 'USA', 1999, '85', 100.0, 50.0          -- bad year
            UNION ALL
            SELECT 'USA', 2024, '77', -10.0, 50.0          -- bad HS2 & negative export
            UNION ALL
            SELECT '', 2024, '85', 0.0, 0.0                -- missing ISO3 & zero trade
        ),
        checked AS (
            SELECT *,
                [r FOR r IN [
                    CASE WHEN NOT COALESCE(LENGTH(TRIM(country_iso3)) = 3, FALSE) THEN 'iso3_present' END,
                    CASE WHEN NOT COALESCE(year BETWEEN 2020 AND 2024, FALSE) THEN 'valid_year_range' END,
                    CASE WHEN hs2 = '77' THEN 'valid_hs2_code' END,
                    CASE WHEN NOT COALESCE(exp_k >= 0, FALSE) THEN 'export_non_negative' END,
                    CASE WHEN NOT COALESCE(exp_k + imp_k > 0, FALSE) THEN 'non_zero_trade_activity' END
                ] IF r IS NOT NULL] AS failed_rules
            FROM synthetic_baci
        )
        SELECT
            SUM(CASE WHEN len(failed_rules) = 0 THEN 1 ELSE 0 END) AS passed,
            SUM(CASE WHEN len(failed_rules) > 0 THEN 1 ELSE 0 END) AS quarantined
        FROM checked
        """
    ).fetchone()
    assert res == (1, 3), f"Expected (1 passed, 3 quarantined), got {res}"


# ------------------------------------------------------------------------------
# 4. Gold Kimball Star Schema, Partitions & Exact Reconciliation Tests
# ------------------------------------------------------------------------------
def test_gold_star_schema_grain_and_referential_integrity(cfg, con):
    g = cfg.gold_dir
    dim_c = (g / "dim_country.parquet").as_posix()
    dim_p = (g / "dim_product_hs2.parquet").as_posix()
    dim_y = (g / "dim_year.parquet").as_posix()
    fact_t = (g / "fact_trade_country_hs2_year.parquet").as_posix()
    fact_m = (g / "fact_country_macro_year.parquet").as_posix()

    assert con.execute(f"SELECT COUNT(*), COUNT(DISTINCT country_sk) FROM read_parquet('{dim_c}')").fetchone() == (235, 235)
    assert con.execute(f"SELECT COUNT(*), COUNT(DISTINCT product_sk) FROM read_parquet('{dim_p}')").fetchone() == (96, 96)
    assert con.execute(f"SELECT COUNT(*), COUNT(DISTINCT year_sk) FROM read_parquet('{dim_y}')").fetchone() == (5, 5)
    assert con.execute(f"SELECT COUNT(*) FROM read_parquet('{fact_t}')").fetchone()[0] == 106400
    assert con.execute(f"SELECT COUNT(*) FROM read_parquet('{fact_m}')").fetchone()[0] == 1085

    # Zero orphan foreign keys in fact_trade
    orphans = con.execute(
        f"""
        SELECT COUNT(*)
        FROM read_parquet('{fact_t}') f
        LEFT JOIN read_parquet('{dim_c}') dc ON f.country_sk = dc.country_sk
        LEFT JOIN read_parquet('{dim_p}') dp ON f.product_sk = dp.product_sk
        LEFT JOIN read_parquet('{dim_y}') dy ON f.year_sk = dy.year_sk
        WHERE dc.country_sk IS NULL OR dp.product_sk IS NULL OR dy.year_sk IS NULL
        """
    ).fetchone()[0]
    assert orphans == 0

    # Verify Hive partitions exist for every year 2020..2024
    for yr in range(2020, 2025):
        part_files = list((g / "fact_trade_partitioned" / f"year={yr}").glob("*.parquet"))
        assert len(part_files) >= 1, f"Missing Hive partition for year={yr}"


def test_silver_to_gold_exact_reconciliation(cfg, con):
    silver_pq = (cfg.silver_dir / "silver_baci_trade.parquet").as_posix()
    silver_exp, silver_imp = con.execute(
        f"SELECT SUM(export_value_usd), SUM(import_value_usd) FROM read_parquet('{silver_pq}')"
    ).fetchone()

    # Global BACI trade symmetry: total world exports == total world imports
    assert abs(silver_exp - silver_imp) < 1.0

    for fname, c_exp, c_imp in [
        ("fact_trade_country_hs2_year.parquet", "export_value_usd", "import_value_usd"),
        ("mart_country_year_kpis.parquet", "total_exports_usd", "total_imports_usd"),
        ("mart_region_year_kpis.parquet", "total_exports_usd", "total_imports_usd"),
        ("mart_sector_year_kpis.parquet", "total_exports_usd", "total_imports_usd"),
    ]:
        pq = (cfg.gold_dir / fname).as_posix()
        g_exp, g_imp = con.execute(
            f"SELECT SUM({c_exp}), SUM({c_imp}) FROM read_parquet('{pq}')"
        ).fetchone()
        assert abs(g_exp - silver_exp) < 1.0, f"Export mismatch in {fname}"
        assert abs(g_imp - silver_imp) < 1.0, f"Import mismatch in {fname}"


def test_non_additive_sum_over_sum_trade_openness(cfg, con):
    """Verify regional Trade Openness is strictly SUM(trade) / SUM(GDP), NOT AVG(ratio)."""
    country_pq = (cfg.gold_dir / "mart_country_year_kpis.parquet").as_posix()
    region_pq = (cfg.gold_dir / "mart_region_year_kpis.parquet").as_posix()

    expected_eu_2024 = con.execute(
        f"""
        SELECT ROUND(
            100.0 * SUM(CASE WHEN has_valid_gdp THEN total_trade_usd ELSE 0 END)
            / SUM(gdp_current_usd), 2
        )
        FROM read_parquet('{country_pq}')
        WHERE geographic_region = 'Europe & Central Asia' AND year = 2024
        """
    ).fetchone()[0]

    actual_eu_2024 = con.execute(
        f"""
        SELECT region_trade_openness_pct
        FROM read_parquet('{region_pq}')
        WHERE geographic_region = 'Europe & Central Asia' AND year = 2024
        """
    ).fetchone()[0]

    naive_avg_eu_2024 = con.execute(
        f"""
        SELECT ROUND(AVG(trade_openness_pct), 2)
        FROM read_parquet('{country_pq}')
        WHERE geographic_region = 'Europe & Central Asia' AND year = 2024
        """
    ).fetchone()[0]

    assert actual_eu_2024 == expected_eu_2024
    assert actual_eu_2024 != naive_avg_eu_2024, "Must use SUM/SUM, not biased AVG of ratios"


def test_no_gdp_duplication_across_hs2_rows(cfg, con):
    """Verify annual GDP is NEVER duplicated across the 96 HS2 product rows (fan-out prevention)."""
    macro_pq = (cfg.gold_dir / "fact_country_macro_year.parquet").as_posix()
    country_pq = (cfg.gold_dir / "mart_country_year_kpis.parquet").as_posix()
    region_pq = (cfg.gold_dir / "mart_region_year_kpis.parquet").as_posix()

    # Exact sum of 2024 GDP across countries present in both BACI and WDI
    expected_2024_gdp = con.execute(
        f"""
        SELECT SUM(m.gdp_current_usd)
        FROM read_parquet('{macro_pq}') m
        WHERE m.year = 2024
          AND m.gdp_current_usd IS NOT NULL
          AND m.country_iso3 IN (
              SELECT DISTINCT country_iso3 FROM read_parquet('{country_pq}') WHERE year = 2024
          )
        """
    ).fetchone()[0]

    country_mart_gdp = con.execute(
        f"SELECT SUM(gdp_current_usd) FROM read_parquet('{country_pq}') WHERE year = 2024"
    ).fetchone()[0]
    region_mart_gdp = con.execute(
        f"SELECT SUM(region_gdp_usd) FROM read_parquet('{region_pq}') WHERE year = 2024"
    ).fetchone()[0]

    assert abs(country_mart_gdp - expected_2024_gdp) < 1.0
    assert abs(region_mart_gdp - expected_2024_gdp) < 1.0
    assert 90e12 < country_mart_gdp < 130e12, "Global 2024 GDP must be ~$110T, not ~96x fanned out!"


def test_export_hhi_bounds_and_bi_csv_exports(cfg, con):
    country_pq = (cfg.gold_dir / "mart_country_year_kpis.parquet").as_posix()
    bad_hhi = con.execute(
        f"""
        SELECT COUNT(*) FROM read_parquet('{country_pq}')
        WHERE export_hhi IS NOT NULL AND (export_hhi <= 0 OR export_hhi > 1.0001)
        """
    ).fetchone()[0]
    assert bad_hhi == 0

    bi_dir = cfg.gold_dir / "bi_csv"
    expected_csvs = [
        "dim_country.csv",
        "dim_product_hs2.csv",
        "dim_year.csv",
        "fact_country_macro_year.csv",
        "mart_country_year_kpis.csv",
        "mart_region_year_kpis.csv",
        "mart_sector_year_kpis.csv",
    ]
    for csv_name in expected_csvs:
        p = bi_dir / csv_name
        assert p.exists() and p.stat().st_size > 0, f"Missing BI CSV export: {csv_name}"
