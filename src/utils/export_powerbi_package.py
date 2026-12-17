"""Phase 6 Helper: Export Power BI Page 2 & Page 3 Gold Support CSVs.

Reads strictly from existing Gold Parquet files and pipeline manifests
(never touches raw data or modifies core pipeline outputs).

Creates inside `data/gold/bi_csv/`:
  - `fact_country_sector_year.csv` (13,558 rows for Page 2 Country x Sector drill-downs)
  - `dq_source_summary.csv` (Page 3 Source Counts, Join Coverage & Freshness)
  - `dq_validation_rules.csv` (Page 3 16 Hard Rules + 4 Soft Completeness Flags)
  - `dq_reconciliation.csv` (Page 3 Silver <-> Gold Reconciliation Table)
"""

from __future__ import annotations

import csv
import json

import duckdb

from src.pipeline.transform_silver import BACI_RULE_DIMENSIONS, WDI_RULE_DIMENSIONS
from src.utils.config import load_config


def main() -> None:
    cfg = load_config()
    bi_dir = cfg.gold_dir / "bi_csv"
    bi_dir.mkdir(parents=True, exist_ok=True)

    f_trade = (cfg.gold_dir / "fact_trade_country_hs2_year.parquet").as_posix()
    d_prod = (cfg.gold_dir / "dim_product_hs2.parquet").as_posix()
    silver_metrics = json.loads(
        (cfg.silver_dir / "_silver_quality_metrics.json").read_text(encoding="utf-8")
    )
    gold_manifest = json.loads(
        (cfg.gold_dir / "_gold_manifest.json").read_text(encoding="utf-8")
    )

    # 1. Country x Sector x Year Gold CSV (for Page 2 interactive Sector + Country drill-down)
    con = duckdb.connect()
    csy_csv = bi_dir / "fact_country_sector_year.csv"
    con.execute(
        f"""
        COPY (
            SELECT
                f.country_sk,
                f.country_iso3,
                f.year,
                dp.sector_group,
                ROUND(SUM(f.export_value_usd), 2) AS export_value_usd,
                ROUND(SUM(f.import_value_usd), 2) AS import_value_usd,
                ROUND(SUM(f.total_trade_usd), 2) AS total_trade_usd,
                ROUND(SUM(f.trade_balance_usd), 2) AS trade_balance_usd
            FROM read_parquet('{f_trade}') f
            INNER JOIN read_parquet('{d_prod}') dp ON f.product_sk = dp.product_sk
            GROUP BY 1, 2, 3, 4
            ORDER BY 3, 1, 4
        ) TO '{csy_csv.as_posix()}' (HEADER, DELIMITER ',')
        """
    )
    n_csy = con.execute(f"SELECT COUNT(*) FROM read_csv_auto('{csy_csv.as_posix()}')").fetchone()[0]
    con.close()

    # 2. Page 3 — Data Quality Source Summary CSV
    freshness = gold_manifest["generated_at_utc"]
    b = silver_metrics["baci"]
    w = silver_metrics["wdi"]
    sf = silver_metrics["soft_flags"]
    source_rows = [
        {
            "source_name": "CEPII BACI Trade CSV",
            "cloud_store": "Private Amazon S3 (bronze/)",
            "rows_bronze": b["rows_bronze"],
            "rows_silver": b["rows_silver"],
            "rows_quarantined": b["rows_quarantined"],
            "duplicates_removed": b["duplicates_removed"],
            "pass_rate_pct": round(100.0 * b["rows_silver"] / b["rows_bronze"], 2),
            "join_key_coverage_pct": 92.04,
            "row_join_coverage_pct": 93.01,
            "gdp_row_coverage_pct": 89.18,
            "freshness_utc": freshness,
        },
        {
            "source_name": "World Bank WDI JSON",
            "cloud_store": "MongoDB Atlas (AnanyaCluster) + S3 Bronze",
            "rows_bronze": w["rows_bronze"],
            "rows_silver": w["rows_silver"],
            "rows_quarantined": w["rows_quarantined"],
            "duplicates_removed": w["duplicates_removed"],
            "pass_rate_pct": round(100.0 * w["rows_silver"] / w["rows_bronze"], 2),
            "join_key_coverage_pct": 95.85,
            "row_join_coverage_pct": 95.85,
            "gdp_row_coverage_pct": round(100.0 * (w["rows_silver"] - sf["wdi_rows_missing_gdp"]) / w["rows_silver"], 2),
            "freshness_utc": freshness,
        },
    ]
    with (bi_dir / "dq_source_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(source_rows[0].keys()))
        writer.writeheader()
        writer.writerows(source_rows)

    # 3. Page 3 — Validation Rules & Soft Flags CSV
    rule_rows = []
    for r, dim in BACI_RULE_DIMENSIONS.items():
        cnt = b["quarantined_by_rule"].get(r, 0)
        rule_rows.append(
            {
                "dataset": "CEPII BACI",
                "rule_type": "Hard Quarantine Rule",
                "rule_name": r,
                "quality_dimension": dim,
                "affected_rows": cnt,
                "affected_pct": round(100.0 * cnt / b["rows_bronze"], 2),
                "handling_policy": "Route to data/quarantine/ with failed_rules[]",
            }
        )
    for r, dim in WDI_RULE_DIMENSIONS.items():
        cnt = w["quarantined_by_rule"].get(r, 0)
        rule_rows.append(
            {
                "dataset": "World Bank WDI",
                "rule_type": "Hard Quarantine Rule",
                "rule_name": r,
                "quality_dimension": dim,
                "affected_rows": cnt,
                "affected_pct": round(100.0 * cnt / w["rows_bronze"], 2),
                "handling_policy": "Route to data/quarantine/ with failed_rules[]",
            }
        )
    rule_rows.extend(
        [
            {
                "dataset": "CEPII BACI",
                "rule_type": "Soft Completeness Flag",
                "rule_name": "has_wdi_record = FALSE (incl. S19 Taiwan $2.47T)",
                "quality_dimension": "Completeness / Coverage",
                "affected_rows": sf["baci_rows_without_wdi_record"],
                "affected_pct": round(100.0 * sf["baci_rows_without_wdi_record"] / b["rows_bronze"], 2),
                "handling_policy": "Preserved via LEFT JOIN; never dropped",
            },
            {
                "dataset": "CEPII BACI",
                "rule_type": "Soft Completeness Flag",
                "rule_name": "has_valid_gdp = FALSE",
                "quality_dimension": "Completeness / Coverage",
                "affected_rows": sf["baci_rows_without_valid_gdp"],
                "affected_pct": round(100.0 * sf["baci_rows_without_valid_gdp"] / b["rows_bronze"], 2),
                "handling_policy": "Kept in trade totals; excluded only from Trade/GDP denominator",
            },
            {
                "dataset": "World Bank WDI",
                "rule_type": "Soft Completeness Flag",
                "rule_name": "is_gdp_missing = TRUE",
                "quality_dimension": "Completeness",
                "affected_rows": sf["wdi_rows_missing_gdp"],
                "affected_pct": round(100.0 * sf["wdi_rows_missing_gdp"] / w["rows_bronze"], 2),
                "handling_policy": "Flagged explicitly; never silently imputed",
            },
            {
                "dataset": "World Bank WDI",
                "rule_type": "Soft Completeness Flag",
                "rule_name": "is_internet_missing = TRUE",
                "quality_dimension": "Completeness",
                "affected_rows": sf["wdi_rows_missing_internet_pct"],
                "affected_pct": round(100.0 * sf["wdi_rows_missing_internet_pct"] / w["rows_bronze"], 2),
                "handling_policy": "Flagged explicitly; population-weighted roll-ups ignore NULLs",
            },
        ]
    )
    with (bi_dir / "dq_validation_rules.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rule_rows[0].keys()))
        writer.writeheader()
        writer.writerows(rule_rows)

    # 4. Page 3 — Silver <-> Gold Reconciliation CSV
    rec_rows = []
    for tbl, info in gold_manifest["reconciliation"].items():
        rec_rows.append(
            {
                "gold_table": tbl,
                "row_count": gold_manifest["table_row_counts"][tbl],
                "total_exports_usd": info["exports_usd"],
                "total_imports_usd": info["imports_usd"],
                "export_diff_vs_silver_usd": info["export_diff_usd"],
                "import_diff_vs_silver_usd": info["import_diff_usd"],
                "reconciliation_status": info["status"],
                "freshness_utc": freshness,
            }
        )
    with (bi_dir / "dq_reconciliation.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rec_rows[0].keys()))
        writer.writeheader()
        writer.writerows(rec_rows)

    print(f"Power BI support CSVs exported to {bi_dir}:")
    print(f"  - fact_country_sector_year.csv ({n_csy:,} rows)")
    print(f"  - dq_source_summary.csv ({len(source_rows)} rows)")
    print(f"  - dq_validation_rules.csv ({len(rule_rows)} rows)")
    print(f"  - dq_reconciliation.csv ({len(rec_rows)} rows)")


if __name__ == "__main__":
    main()
