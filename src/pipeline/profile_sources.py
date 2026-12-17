"""Phase 1: Read-Only Local Dataset Profiler (BST-CS4BD-08, Day 4 C6.1 & C6.3).

Inspects the original CEPII BACI CSV and World Bank WDI JSON files WITHOUT
modifying, overwriting, or merging them. Generates `docs/source_profile_report.md`.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from src.utils.config import load_config


def sha256_file(path: Path) -> str:
    """Compute a SHA-256 fingerprint so we can prove raw source files stay untouched."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def profile_table(con: duckdb.DuckDBPyConnection, view_name: str, path: Path) -> dict:
    """Profile a single DuckDB view: size, rows, columns, nulls, distincts, ranges."""
    cols = con.execute(f"DESCRIBE {view_name}").fetchall()
    row_count = con.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()[0]

    col_profiles = []
    for col_name, col_type, *_ in cols:
        null_cnt, distinct_cnt = con.execute(
            f"""
            SELECT
                SUM(CASE WHEN "{col_name}" IS NULL THEN 1 ELSE 0 END),
                COUNT(DISTINCT "{col_name}")
            FROM {view_name}
            """
        ).fetchone()
        null_pct = (100.0 * null_cnt / row_count) if row_count else 0.0
        col_profiles.append(
            {
                "column": col_name,
                "type": col_type,
                "nulls": int(null_cnt),
                "null_pct": round(null_pct, 2),
                "distinct": int(distinct_cnt),
            }
        )

    worst = max(col_profiles, key=lambda c: c["nulls"])
    single_keys = [c["column"] for c in col_profiles if c["distinct"] == row_count]

    return {
        "file_name": path.name,
        "size_mb": round(path.stat().st_size / 1_000_000, 3),
        "sha256": sha256_file(path),
        "rows": int(row_count),
        "num_columns": len(cols),
        "worst_null_col": f"{worst['column']} ({worst['null_pct']:.2f}%)",
        "single_col_keys": ", ".join(single_keys) if single_keys else "None (composite key required)",
        "columns": col_profiles,
    }


def main() -> None:
    cfg = load_config()
    baci_path = cfg.local_baci_csv
    wdi_path = cfg.local_wdi_json

    if not baci_path.exists():
        raise FileNotFoundError(f"Missing original BACI CSV: {baci_path}")
    if not wdi_path.exists():
        raise FileNotFoundError(f"Missing original WDI JSON: {wdi_path}")

    # In-memory DuckDB connection (read-only profiling; no output tables persisted)
    con = duckdb.connect(database=":memory:")

    # Explicit CSV parsing options: quotes appear past DuckDB's default 20,480-row
    # sniff window (e.g., line 41425: "China, Hong Kong SAR"), and hs2_product_chapter
    # must stay VARCHAR so leading zeros ('01'..'09') are preserved.
    con.execute(
        f"""
        CREATE VIEW baci_raw AS
        SELECT * FROM read_csv(
            '{baci_path.as_posix()}',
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
        CREATE VIEW wdi_raw AS
        SELECT * FROM read_json_auto('{wdi_path.as_posix()}')
        """
    )

    baci_prof = profile_table(con, "baci_raw", baci_path)
    wdi_prof = profile_table(con, "wdi_raw", wdi_path)

    # Composite grain uniqueness & domain sanity checks (independent per source)
    baci_grain_dups = con.execute(
        """
        SELECT COUNT(*) FROM (
            SELECT country_iso3, year, hs2_product_chapter, COUNT(*) AS c
            FROM baci_raw
            GROUP BY 1, 2, 3
            HAVING c > 1
        )
        """
    ).fetchone()[0]

    baci_neg_or_zero = con.execute(
        """
        SELECT
            SUM(CASE WHEN export_value_thousand_usd < 0 THEN 1 ELSE 0 END) AS neg_exp,
            SUM(CASE WHEN import_value_thousand_usd < 0 THEN 1 ELSE 0 END) AS neg_imp,
            SUM(CASE WHEN export_value_thousand_usd = 0 AND import_value_thousand_usd = 0 THEN 1 ELSE 0 END) AS both_zero,
            MIN(year) AS min_year,
            MAX(year) AS max_year
        FROM baci_raw
        """
    ).fetchone()

    wdi_grain_dups = con.execute(
        """
        SELECT COUNT(*) FROM (
            SELECT country_iso3, year, COUNT(*) AS c
            FROM wdi_raw
            GROUP BY 1, 2
            HAVING c > 1
        )
        """
    ).fetchone()[0]

    wdi_ranges = con.execute(
        """
        SELECT
            MIN(year), MAX(year),
            SUM(CASE WHEN gdp_current_usd <= 0 THEN 1 ELSE 0 END),
            SUM(CASE WHEN population <= 0 THEN 1 ELSE 0 END),
            SUM(CASE WHEN internet_users_pct < 0 OR internet_users_pct > 100 THEN 1 ELSE 0 END),
            SUM(CASE WHEN urban_population_pct < 0 OR urban_population_pct > 100 THEN 1 ELSE 0 END)
        FROM wdi_raw
        """
    ).fetchone()

    # Annual global trade totals in BACI (sanity & reconciliation baseline)
    baci_yearly = con.execute(
        """
        SELECT
            year,
            COUNT(*) AS rows,
            ROUND(SUM(export_value_thousand_usd) / 1e9, 3) AS total_exports_trillion_usd,
            ROUND(SUM(import_value_thousand_usd) / 1e9, 3) AS total_imports_trillion_usd
        FROM baci_raw
        GROUP BY year
        ORDER BY year
        """
    ).fetchall()

    # Read-only join-key coverage check (Day 4 C6.3 — NO merged output created!)
    cov = con.execute(
        """
        WITH wdi_keys AS (
            SELECT DISTINCT country_iso3, year,
                   (gdp_current_usd IS NOT NULL) AS has_gdp
            FROM wdi_raw
        ),
        probe AS (
            SELECT
                b.country_iso3,
                b.country_name,
                b.year,
                b.export_value_thousand_usd,
                (w.country_iso3 IS NOT NULL) AS key_matched,
                COALESCE(w.has_gdp, FALSE) AS gdp_matched
            FROM baci_raw b
            LEFT JOIN wdi_keys w
              ON b.country_iso3 = w.country_iso3 AND b.year = w.year
        )
        SELECT
            COUNT(*) AS total_rows,
            SUM(CASE WHEN key_matched THEN 1 ELSE 0 END) AS matched_rows,
            SUM(CASE WHEN gdp_matched THEN 1 ELSE 0 END) AS matched_gdp_rows,
            COUNT(DISTINCT country_iso3) AS total_baci_countries,
            COUNT(DISTINCT CASE WHEN key_matched THEN country_iso3 END) AS matched_countries
        FROM probe
        """
    ).fetchone()

    top_unmatched = con.execute(
        """
        SELECT
            b.country_iso3,
            MAX(b.country_name) AS country_name,
            COUNT(*) AS row_count,
            ROUND(SUM(b.export_value_thousand_usd) / 1e6, 2) AS total_exports_billion_usd
        FROM baci_raw b
        LEFT JOIN (SELECT DISTINCT country_iso3 FROM wdi_raw) w
          ON b.country_iso3 = w.country_iso3
        WHERE w.country_iso3 IS NULL
        GROUP BY b.country_iso3
        ORDER BY total_exports_billion_usd DESC
        LIMIT 8
        """
    ).fetchall()

    wdi_only_countries = con.execute(
        """
        SELECT DISTINCT w.country_iso3, w.country_name
        FROM wdi_raw w
        LEFT JOIN (SELECT DISTINCT country_iso3 FROM baci_raw) b
          ON w.country_iso3 = b.country_iso3
        WHERE b.country_iso3 IS NULL
        ORDER BY w.country_iso3
        """
    ).fetchall()

    name_conflicts = con.execute(
        """
        SELECT DISTINCT b.country_iso3, b.country_name AS baci_name, w.country_name AS wdi_name
        FROM (SELECT DISTINCT country_iso3, country_name FROM baci_raw) b
        INNER JOIN (SELECT DISTINCT country_iso3, country_name FROM wdi_raw) w
          ON b.country_iso3 = w.country_iso3
        WHERE b.country_name <> w.country_name
        ORDER BY b.country_iso3
        """
    ).fetchall()

    # Build Markdown report
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    row_cov_pct = 100.0 * cov[1] / cov[0]
    gdp_cov_pct = 100.0 * cov[2] / cov[0]
    key_cov_pct = 100.0 * cov[4] / cov[3]

    lines = [
        "# Phase 1 — Local Source Profile Report (Read-Only)",
        "",
        f"- **Generated:** {now_utc}",
        "- **Mode:** Read-only local inspection (original datasets preserved; no files modified or merged)",
        f"- **Config summary:** `{cfg.safe_summary()}`",
        "",
        "---",
        "",
        "## 1. Source Overview Table (Day 4, Exercise C6.1 Format)",
        "",
        "| Source File | Target Cloud Store | Size (MB) | Rows | Columns | Worst Null Column | Single-Column Key | SHA-256 (first 12 chars) |",
        "|---|---|---:|---:|---:|---|---|---|",
        f"| `{baci_prof['file_name']}` | Private Amazon S3 (`bronze/`) | {baci_prof['size_mb']} | {baci_prof['rows']:,} | {baci_prof['num_columns']} | {baci_prof['worst_null_col']} | {baci_prof['single_col_keys']} | `{baci_prof['sha256'][:12]}` |",
        f"| `{wdi_prof['file_name']}` | MongoDB Atlas (M0) + S3 Bronze Archive | {wdi_prof['size_mb']} | {wdi_prof['rows']:,} | {wdi_prof['num_columns']} | {wdi_prof['worst_null_col']} | {wdi_prof['single_col_keys']} | `{wdi_prof['sha256'][:12]}` |",
        "",
        "---",
        "",
        "## 2. Schema & Column Quality — CEPII BACI Trade CSV",
        "",
        f"- **Composite Grain:** `(country_iso3, year, hs2_product_chapter)` — Duplicates found: **{baci_grain_dups}**",
        f"- **Year Range:** `{baci_neg_or_zero[3]}` to `{baci_neg_or_zero[4]}`",
        f"- **Domain Checks:** Negative exports = `{baci_neg_or_zero[0]}`, Negative imports = `{baci_neg_or_zero[1]}`, Both-zero rows = `{baci_neg_or_zero[2]}`",
        "- **Unit Note:** `export_value_thousand_usd` and `import_value_thousand_usd` are expressed in **thousand USD** (must multiply by `1,000` in Silver to match WDI `gdp_current_usd`).",
        "",
        "| Column | DuckDB Type | Nulls | Null % | Distinct Values |",
        "|---|---|---:|---:|---:|",
    ]
    for c in baci_prof["columns"]:
        lines.append(f"| `{c['column']}` | `{c['type']}` | {c['nulls']:,} | {c['null_pct']:.2f}% | {c['distinct']:,} |")

    lines += [
        "",
        "### Annual Global Trade Totals (Reconciliation Baseline)",
        "",
        "| Year | Rows | Total Exports (USD Trillions) | Total Imports (USD Trillions) |",
        "|---:|---:|---:|---:|",
    ]
    for yr, rcnt, exp_t, imp_t in baci_yearly:
        lines.append(f"| {yr} | {rcnt:,} | ${exp_t:,.3f}T | ${imp_t:,.3f}T |")

    lines += [
        "",
        "---",
        "",
        "## 3. Schema & Column Quality — World Bank WDI JSON",
        "",
        f"- **Composite Grain:** `(country_iso3, year)` — Duplicates found: **{wdi_grain_dups}**",
        f"- **Year Range:** `{wdi_ranges[0]}` to `{wdi_ranges[1]}`",
        f"- **Domain Checks:** Non-positive GDP = `{wdi_ranges[2]}`, Non-positive population = `{wdi_ranges[3]}`, Out-of-range internet % = `{wdi_ranges[4]}`, Out-of-range urban % = `{wdi_ranges[5]}`",
        "",
        "| Column | DuckDB Type | Nulls | Null % | Distinct Values |",
        "|---|---|---:|---:|---:|",
    ]
    for c in wdi_prof["columns"]:
        lines.append(f"| `{c['column']}` | `{c['type']}` | {c['nulls']:,} | {c['null_pct']:.2f}% | {c['distinct']:,} |")

    lines += [
        "",
        "---",
        "",
        "## 4. Read-Only Join-Readiness Diagnostics (Day 4, Exercise C6.3)",
        "",
        "*Note: Datasets are **not** merged in Phase 1. These counts inspect join-key compatibility ahead of Phase 2–3.*",
        "",
        f"- **Country Key Coverage (`country_iso3`):** `{cov[4]} / {cov[3]}` BACI countries match WDI (**{key_cov_pct:.2f}%**).",
        f"- **Row Coverage on `(country_iso3, year)`:** `{cov[1]:,} / {cov[0]:,}` BACI rows match a WDI record (**{row_cov_pct:.2f}%**).",
        f"- **Row Coverage with Non-Null GDP:** `{cov[2]:,} / {cov[0]:,}` BACI rows (**{gdp_cov_pct:.2f}%**).",
        f"- **Country Name Discrepancies for Shared ISO-3 Codes:** **{len(name_conflicts)} countries** have different names across the two sources (requires harmonized `country_lookup_iso3.csv` + conformed `dim_country`).",
        "",
        "### Top Unmatched BACI Territories (Absent from World Bank WDI)",
        "",
        "| ISO-3 | BACI Country Name | Rows | 5-Year Exports (USD Billions) |",
        "|---|---|---:|---:|",
    ]
    for iso, cname, rcnt, exp_b in top_unmatched:
        lines.append(f"| `{iso}` | {cname} | {rcnt:,} | ${exp_b:,.2f}B |")

    lines += [
        "",
        f"### WDI-Only Countries (Absent from BACI, total = {len(wdi_only_countries)})",
        "",
        ", ".join(f"`{iso}` ({cname})" for iso, cname in wdi_only_countries),
        "",
        "### Sample Country Name Conflicts (First 10 of " + str(len(name_conflicts)) + ")",
        "",
        "| ISO-3 | CEPII BACI Name | World Bank WDI Name |",
        "|---|---|---|",
    ]
    for iso, bn, wn in name_conflicts[:10]:
        lines.append(f"| `{iso}` | {bn} | {wn} |")

    report_path = cfg.docs_dir / "source_profile_report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("=" * 72)
    print("Phase 1 Local Dataset Profiling Complete (Read-Only, No Merge)")
    print("=" * 72)
    print(f"BACI CSV : {baci_prof['rows']:,} rows | {baci_prof['size_mb']} MB | SHA256={baci_prof['sha256'][:12]} | dups={baci_grain_dups}")
    print(f"WDI JSON : {wdi_prof['rows']:,} rows | {wdi_prof['size_mb']} MB | SHA256={wdi_prof['sha256'][:12]} | dups={wdi_grain_dups}")
    print(f"Join Key Coverage : {cov[4]}/{cov[3]} countries ({key_cov_pct:.2f}%) | {cov[1]:,}/{cov[0]:,} rows ({row_cov_pct:.2f}%)")
    print(f"GDP Non-Null Cov. : {cov[2]:,}/{cov[0]:,} rows ({gdp_cov_pct:.2f}%)")
    print(f"Name Conflicts    : {len(name_conflicts)} shared ISO-3 codes with different names")
    print(f"Report written to : {report_path}")


if __name__ == "__main__":
    main()
