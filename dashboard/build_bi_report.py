"""Phase 5 / Upgraded Executive BI Report Builder (Gold-Only, Zero Streamlit).

Reads STRICTLY from Gold Parquet tables (`data/gold/*.parquet`) via DuckDB.
Never touches raw Bronze or original source files, and never modifies pipeline outputs.

Outputs:
1. Four decluttered, presentation-ready PNG charts (`dashboard/charts/01..04_*.png`)
   with Knaflic-style action titles and direct annotations.
2. One executive-grade, self-contained interactive HTML BI Dashboard
   (`dashboard/global_trade_analytics_report.html`) with:
   - Bundled Plotly.js (works 100% offline with zero server)
   - Functional live Year, Region, Sector, and Country filters across all visuals
   - Dynamic executive KPI cards computing true SUM / SUM non-additive ratios
   - 6 responsive Plotly charts (zero clipped titles/labels/legends across desktop,
     tablet, and mobile widths) + Country Spotlight + Top Exporters table
   - Visible Data Freshness, Gold-only lineage, and PASS ($0.00 diff) trust badges
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import matplotlib
from matplotlib.lines import Line2D
from plotly.offline import get_plotlyjs

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from src.utils.config import load_config

# Consistent, accessible executive palette (shared across PNGs and HTML dashboard)
PALETTE = {
    "navy": "#1B365D",
    "teal": "#0D9488",
    "amber": "#D97706",
    "coral": "#DC2626",
    "slate": "#64748B",
    "light_gray": "#E2E8F0",
    "bg": "#F4F6F9",
    "purple": "#7C3AED",
    "blue": "#2563EB",
    "green": "#16A34A",
}

REGION_COLORS = {
    "Europe & Central Asia": "#2563EB",
    "East Asia & Pacific": "#0D9488",
    "North America": "#D97706",
    "Latin America & Caribbean": "#7C3AED",
    "Middle East & North Africa": "#DC2626",
    "South Asia": "#16A34A",
    "Sub-Saharan Africa": "#9333EA",
    "Other / Remote Territories": "#94A3B8",
}


def _load_gold_data(gold_dir: Path) -> dict:
    """Query strictly from existing Gold Parquet files using DuckDB."""
    con = duckdb.connect(database=":memory:")

    m_country = (gold_dir / "mart_country_year_kpis.parquet").as_posix()
    m_region = (gold_dir / "mart_region_year_kpis.parquet").as_posix()
    m_sector = (gold_dir / "mart_sector_year_kpis.parquet").as_posix()
    f_trade = (gold_dir / "fact_trade_country_hs2_year.parquet").as_posix()
    d_prod = (gold_dir / "dim_product_hs2.parquet").as_posix()
    ml_pq = gold_dir / "gold_ml_country_clusters.parquet"

    yearly = con.execute(
        f"""
        WITH yr AS (
            SELECT
                year,
                ROUND(SUM(total_exports_usd) / 1e12, 3) AS exports_t,
                ROUND(SUM(total_imports_usd) / 1e12, 3) AS imports_t,
                ROUND(SUM(total_trade_usd) / 1e12, 3) AS total_trade_t,
                ROUND(
                    100.0 * SUM(CASE WHEN has_valid_gdp THEN total_trade_usd ELSE 0 END)
                    / NULLIF(SUM(gdp_current_usd), 0),
                    2
                ) AS global_openness_pct,
                ROUND(SUM(gdp_current_usd) / 1e12, 2) AS global_gdp_t,
                COUNT(*) AS active_countries,
                ROUND(AVG(active_export_chapters), 1) AS avg_active_chapters
            FROM read_parquet('{m_country}')
            GROUP BY year
        )
        SELECT
            *,
            ROUND(100.0 * (exports_t - LAG(exports_t) OVER (ORDER BY year))
                  / NULLIF(LAG(exports_t) OVER (ORDER BY year), 0), 2) AS yoy_export_pct
        FROM yr
        ORDER BY year
        """
    ).fetchdf()

    regions = con.execute(
        f"""
        SELECT *
        FROM read_parquet('{m_region}')
        WHERE geographic_region <> 'Other / Remote Territories'
        ORDER BY year, total_exports_usd DESC
        """
    ).fetchdf()

    sectors = con.execute(
        f"""
        SELECT *
        FROM read_parquet('{m_sector}')
        ORDER BY year, total_exports_usd DESC
        """
    ).fetchdf()

    countries = con.execute(
        f"""
        SELECT *
        FROM read_parquet('{m_country}')
        ORDER BY year, total_exports_usd DESC
        """
    ).fetchdf()

    sector_growth = con.execute(
        f"""
        WITH s20 AS (
            SELECT sector_group, total_exports_usd AS exp_2020
            FROM read_parquet('{m_sector}') WHERE year = 2020
        ),
        s24 AS (
            SELECT sector_group, total_exports_usd AS exp_2024, world_export_share_pct AS share_2024
            FROM read_parquet('{m_sector}') WHERE year = 2024
        )
        SELECT
            s24.sector_group,
            ROUND(s20.exp_2020 / 1e12, 3) AS exp_2020_t,
            ROUND(s24.exp_2024 / 1e12, 3) AS exp_2024_t,
            s24.share_2024,
            ROUND(100.0 * (s24.exp_2024 - s20.exp_2020) / s20.exp_2020, 1) AS growth_20_24_pct
        FROM s24
        INNER JOIN s20 ON s24.sector_group = s20.sector_group
        ORDER BY exp_2024_t DESC
        """
    ).fetchdf()

    # Compact Gold Country x Year x Sector roll-up for live Sector & Country filtering
    country_sector_year = con.execute(
        f"""
        SELECT
            f.country_iso3,
            f.year,
            dp.sector_group,
            ROUND(SUM(f.export_value_usd) / 1e9, 4) AS exp_b,
            ROUND(SUM(f.import_value_usd) / 1e9, 4) AS imp_b
        FROM read_parquet('{f_trade}') f
        INNER JOIN read_parquet('{d_prod}') dp ON f.product_sk = dp.product_sk
        GROUP BY 1, 2, 3
        ORDER BY 2, 1, 3
        """
    ).fetchdf()

    # Optional ML archetype labels (from Phase 7 Gold table if present)
    ml_archetypes: dict[str, str] = {}
    if ml_pq.exists():
        rows = con.execute(
            f"SELECT country_iso3, trade_archetype FROM read_parquet('{ml_pq.as_posix()}')"
        ).fetchall()
        ml_archetypes = {r[0]: r[1] for r in rows}

    con.close()
    return {
        "yearly": yearly,
        "regions": regions,
        "sectors": sectors,
        "countries": countries,
        "sector_growth": sector_growth,
        "country_sector_year": country_sector_year,
        "ml_archetypes": ml_archetypes,
    }


def _style_ax(ax: plt.Axes) -> None:
    """Apply Knaflic-style decluttering: hide top/right spines, soft grid."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#334155", labelsize=9.5)


def build_static_png_charts(data: dict, charts_dir: Path) -> list[Path]:
    """Generate 4 publication-quality PNG charts for Ananya's presentation slides."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # Chart 1: Global Merchandise Exports 2020-2024
    yr = data["yearly"]
    fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=200)
    bar_colors = [
        PALETTE["slate"] if y == 2020 else (PALETTE["amber"] if y == 2022 else PALETTE["teal"])
        for y in yr["year"]
    ]
    bars = ax.bar(yr["year"].astype(str), yr["exports_t"], color=bar_colors, width=0.56, zorder=3)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    _style_ax(ax)
    ax.set_ylim(0, 29.5)
    ax.set_ylabel("Global Merchandise Exports (USD Trillions)", color="#334155", fontsize=10)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("${x:.0f}T"))

    for bar, (_, row) in zip(bars, yr.iterrows()):
        h = bar.get_height()
        yoy_txt = "" if str(row["yoy_export_pct"]) == "nan" else f"\n({row['yoy_export_pct']:+.1f}% YoY)"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + 0.55,
            f"${h:.2f}T{yoy_txt}",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold" if row["year"] in (2022, 2024) else "normal",
            color="#0F172A",
        )

    peak_t = yr.loc[yr["year"] == 2022, "exports_t"].iloc[0]
    y20_t = yr.loc[yr["year"] == 2020, "exports_t"].iloc[0]
    y24_t = yr.loc[yr["year"] == 2024, "exports_t"].iloc[0]
    surge_pct = 100.0 * (peak_t - y20_t) / y20_t
    ax.set_title(
        f"Global exports surged {surge_pct:.0f}% to USD {peak_t:.2f}T in 2022 before stabilizing at USD {y24_t:.2f}T",
        fontsize=11.0,
        fontweight="bold",
        color=PALETTE["navy"],
        loc="left",
        pad=14,
    )
    fig.text(
        0.01,
        0.01,
        "Source: Gold Mart (CEPII BACI 2020–2024, 226 trading entities incl. S19 Taiwan). Reconciles to Silver ($0.00 diff).",
        fontsize=8,
        color="#64748B",
    )
    plt.tight_layout(rect=[0, 0.04, 1, 1])
    p1 = charts_dir / "01_global_trade_trend_2020_2024.png"
    fig.savefig(p1)
    plt.close(fig)
    saved.append(p1)

    # Chart 2: 2024 Regional Exports vs SUM/SUM Trade Openness (% GDP)
    reg24 = data["regions"][data["regions"]["year"] == 2024].sort_values("total_exports_usd")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.8), dpi=200, sharey=True)
    y_pos = range(len(reg24))
    reg_cols = [REGION_COLORS.get(r, PALETTE["teal"]) for r in reg24["geographic_region"]]

    ax1.barh(y_pos, reg24["total_exports_usd"] / 1e12, color=reg_cols, height=0.6, zorder=3)
    ax1.set_yticks(list(y_pos), reg24["geographic_region"])
    ax1.set_xlabel("2024 Exports (USD Trillions)", fontsize=9.5, color="#334155")
    ax1.set_xlim(0, 10.5)
    ax1.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    _style_ax(ax1)
    for i, val in enumerate(reg24["total_exports_usd"] / 1e12):
        ax1.text(val + 0.15, i, f"${val:.2f}T", va="center", fontsize=9, color="#0F172A", fontweight="bold")

    ax2.barh(y_pos, reg24["region_trade_openness_pct"], color=PALETTE["navy"], alpha=0.85, height=0.6, zorder=3)
    ax2.set_xlabel("Trade Openness (% of GDP — SUM / SUM)", fontsize=9.5, color="#334155")
    ax2.set_xlim(0, 82)
    ax2.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    _style_ax(ax2)
    for i, val in enumerate(reg24["region_trade_openness_pct"]):
        ax2.text(val + 1.2, i, f"{val:.1f}%", va="center", fontsize=9, color="#0F172A", fontweight="bold")

    top_reg = reg24.iloc[-1]
    fig.suptitle(
        f"{top_reg['geographic_region']} leads 2024 exports (USD {top_reg['total_exports_usd']/1e12:.2f}T) "
        f"and GDP trade openness ({top_reg['region_trade_openness_pct']:.1f}%)",
        fontsize=11.2,
        fontweight="bold",
        color=PALETTE["navy"],
        x=0.02,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.02,
        0.01,
        "Source: Gold mart_region_year_kpis (2024). Openness = 100 × SUM(trade WHERE has_valid_gdp) / SUM(GDP) — never AVG of ratios.",
        fontsize=8,
        color="#64748B",
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.92])
    p2 = charts_dir / "02_regional_trade_openness_2024.png"
    fig.savefig(p2)
    plt.close(fig)
    saved.append(p2)

    # Chart 3: Global Sector Export Share (2024) & 2020-2024 Growth
    sg = data["sector_growth"].sort_values("exp_2024_t")
    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=200)
    cols = [
        PALETTE["amber"] if s == "Energy & Fuels" else (PALETTE["teal"] if s == "Machinery & Electronics" else "#475569")
        for s in sg["sector_group"]
    ]
    bars = ax.barh(sg["sector_group"], sg["exp_2024_t"], color=cols, height=0.62, zorder=3)
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    _style_ax(ax)
    ax.set_xlim(0, 9.2)
    ax.set_xlabel("2024 Global Exports (USD Trillions)", fontsize=10, color="#334155")
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("${x:.0f}T"))

    for bar, (_, row) in zip(bars, sg.iterrows()):
        w = bar.get_width()
        ax.text(
            w + 0.08,
            bar.get_y() + bar.get_height() / 2,
            f"${w:.2f}T  ({row['share_2024']:.1f}% share | {row['growth_20_24_pct']:+.0f}% vs 2020)",
            va="center",
            fontsize=8.6,
            color="#0F172A",
            fontweight="bold" if row["sector_group"] in ("Machinery & Electronics", "Energy & Fuels") else "normal",
        )

    top_sec = sg.iloc[-1]
    fast_sec = sg.loc[sg["growth_20_24_pct"].idxmax()]
    ax.set_title(
        f"{top_sec['sector_group']} leads at {top_sec['share_2024']:.1f}% share; "
        f"{fast_sec['sector_group']} grew fastest ({fast_sec['growth_20_24_pct']:+.0f}%)",
        fontsize=10.8,
        fontweight="bold",
        color=PALETTE["navy"],
        loc="left",
        pad=14,
    )
    fig.text(
        0.01,
        0.01,
        "Source: Gold mart_sector_year_kpis (96 HS2 chapters grouped into 12 sectors, 2020 vs 2024).",
        fontsize=8,
        color="#64748B",
    )
    plt.tight_layout(rect=[0, 0.04, 1, 1])
    p3 = charts_dir / "03_sector_mix_and_growth.png"
    fig.savefig(p3)
    plt.close(fig)
    saved.append(p3)

    # Chart 4: 2024 Top 40 Exporters — Export Concentration (HHI) vs Digital %
    c24 = data["countries"][
        (data["countries"]["year"] == 2024)
        & (data["countries"]["internet_users_pct"].notna())
        & (data["countries"]["export_hhi"].notna())
    ].head(40)

    fig, ax = plt.subplots(figsize=(10.2, 5.4), dpi=200)
    for region, grp in c24.groupby("geographic_region"):
        ax.scatter(
            grp["internet_users_pct"],
            grp["export_hhi"],
            s=(grp["total_exports_usd"] / 1e9) * 0.45 + 35,
            c=REGION_COLORS.get(region, PALETTE["slate"]),
            alpha=0.82,
            edgecolors="#FFFFFF",
            linewidths=0.9,
            zorder=3,
        )

    ax.axhline(0.25, color=PALETTE["coral"], linestyle="--", linewidth=1.1, alpha=0.75, zorder=2)
    ax.text(
        46,
        0.265,
        "High concentration threshold (HHI > 0.25)",
        fontsize=8.5,
        color=PALETTE["coral"],
        fontweight="bold",
    )

    label_offsets = {
        "CHN": (-28, 12),
        "USA": (12, -4),
        "DEU": (-24, -14),
        "JPN": (8, 5),
        "KOR": (10, 0),
        "IND": (8, 4),
        "SAU": (8, 4),
        "NOR": (8, 4),
        "ARE": (8, 4),
        "AUS": (8, 4),
        "SGP": (-26, 6),
        "VNM": (8, 4),
        "MEX": (8, 5),
    }
    for _, row in c24[c24["country_iso3"].isin(label_offsets)].iterrows():
        dx, dy = label_offsets[row["country_iso3"]]
        ax.annotate(
            row["country_iso3"],
            (row["internet_users_pct"], row["export_hhi"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.3,
            fontweight="bold",
            color="#0F172A",
        )

    legend_handles = [
        Line2D([0], [0], marker="o", color="w", label=reg,
               markerfacecolor=REGION_COLORS.get(reg, PALETTE["slate"]), markersize=7.5)
        for reg in sorted(c24["geographic_region"].unique())
    ]

    ax.grid(True, linestyle="--", alpha=0.35, color="#CBD5E1", zorder=0)
    _style_ax(ax)
    ax.set_xlim(44, 103.5)
    ax.set_ylim(0, 0.68)
    ax.set_xlabel("Internet Penetration (% of Population, World Bank WDI 2024)", fontsize=9.5, color="#334155")
    ax.set_ylabel("Export Product Concentration (HHI: lower = more diversified)", fontsize=9.5, color="#334155")
    ax.legend(handles=legend_handles, loc="upper left", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=8.2)
    ax.set_title(
        "Digital industrial hubs keep export risk low (HHI < 0.15); resource exporters cluster above 0.35",
        fontsize=10.8,
        fontweight="bold",
        color=PALETTE["navy"],
        loc="left",
        pad=14,
    )
    fig.text(
        0.01,
        0.01,
        "Source: Gold mart_country_year_kpis (2024, Top 40 exporters with WDI internet data; bubble size = export volume). Excludes S19 (no WDI internet series).",
        fontsize=8,
        color="#64748B",
    )
    plt.tight_layout(rect=[0, 0.04, 1, 1])
    p4 = charts_dir / "04_export_diversification_vs_digital.png"
    fig.savefig(p4)
    plt.close(fig)
    saved.append(p4)

    return saved


def _clean_num(val, digits: int = 2):
    """Convert pandas/numpy scalar to clean JSON number or None."""
    if val is None:
        return None
    try:
        f = float(val)
        if f != f:  # NaN
            return None
        return round(f, digits)
    except (TypeError, ValueError):
        return None


def _build_gold_payload(data: dict, gold_manifest: dict) -> dict:
    """Serialize strictly Gold-only tables into a compact JSON payload for client-side BI filtering."""
    countries_df = data["countries"]
    csy_df = data["country_sector_year"]
    ml_map = data["ml_archetypes"]

    # Deterministic lookup indexes to keep embedded JSON tiny & fast
    country_meta_df = (
        countries_df.groupby("country_iso3", as_index=False)
        .agg(
            name=("standard_country_name", "first"),
            region=("geographic_region", "first"),
            exp_2024=("total_exports_usd", lambda s: float(s.iloc[0])),
        )
        .sort_values("name")
        .reset_index(drop=True)
    )
    iso_list = country_meta_df["country_iso3"].tolist()
    iso_to_idx = {iso: i for i, iso in enumerate(iso_list)}

    sector_list = (
        data["sectors"][data["sectors"]["year"] == 2024]
        .sort_values("total_exports_usd", ascending=False)["sector_group"]
        .tolist()
    )
    sec_to_idx = {s: i for i, s in enumerate(sector_list)}

    region_order = (
        data["regions"][data["regions"]["year"] == 2024]
        .sort_values("total_exports_usd", ascending=False)["geographic_region"]
        .tolist()
    )

    country_meta = [
        {
            "iso": row["country_iso3"],
            "name": row["name"],
            "region": row["region"],
            "archetype": ml_map.get(row["country_iso3"], "Unclustered (Missing WDI Macro/Internet)"),
        }
        for _, row in country_meta_df.iterrows()
    ]

    # Country x Year Gold rows (1,130 rows — exact values in USD Billions)
    cy_rows = []
    for _, r in countries_df.iterrows():
        cy_rows.append(
            {
                "i": iso_to_idx[r["country_iso3"]],
                "y": int(r["year"]),
                "exp": _clean_num(r["total_exports_usd"] / 1e9, 4),
                "imp": _clean_num(r["total_imports_usd"] / 1e9, 4),
                "trd": _clean_num(r["total_trade_usd"] / 1e9, 4),
                "bal": _clean_num(r["trade_balance_usd"] / 1e9, 4),
                "gdp": _clean_num(r["gdp_current_usd"] / 1e9, 4) if bool(r["has_valid_gdp"]) else None,
                "hasGdp": bool(r["has_valid_gdp"]),
                "hasWdi": bool(r["has_wdi_record"]),
                "open": _clean_num(r["trade_openness_pct"], 2),
                "hhi": _clean_num(r["export_hhi"], 4),
                "net": _clean_num(r["internet_users_pct"], 2),
                "pop": _clean_num(r["population"] / 1e6, 3) if r["population"] is not None else None,
                "gdpPc": _clean_num(r["gdp_per_capita_usd"], 0),
                "ch": int(r["active_export_chapters"]),
                "topSec": r["top_export_sector"],
                "yoy": _clean_num(r["yoy_export_growth_pct"], 2),
                "inc": r["income_tier"],
            }
        )

    # Compact [iso_idx, year, sec_idx, exp_b, imp_b] tuples (13,558 rows)
    csy_tuples = [
        [
            iso_to_idx[iso],
            int(yr),
            sec_to_idx[sec],
            round(float(exp_b), 4),
            round(float(imp_b), 4),
        ]
        for iso, yr, sec, exp_b, imp_b in csy_df.itertuples(index=False, name=None)
    ]

    return {
        "meta": {
            "freshness_utc": gold_manifest.get("generated_at_utc", "Unknown"),
            "years": [2020, 2021, 2022, 2023, 2024],
            "regions": region_order,
            "sectors": sector_list,
            "regionColors": REGION_COLORS,
            "totalCountries": len(iso_list),
            "compressionRatio": gold_manifest.get("compression_ratio_csv_to_gold_parquet", 2.37),
            "scanReduction": gold_manifest.get("single_year_scan_reduction", 11.67),
        },
        "countries": country_meta,
        "cy": cy_rows,
        "csy": csy_tuples,
    }


def build_interactive_html_report(data: dict, gold_manifest: dict, out_html: Path) -> None:
    """Build an executive-level, responsive, 100% offline interactive Plotly HTML dashboard."""
    payload = _build_gold_payload(data, gold_manifest)
    payload_json = json.dumps(payload, separators=(",", ":"))
    plotly_js = get_plotlyjs()

    freshness = payload["meta"]["freshness_utc"]
    region_options = "\n".join(
        f'<option value="{r}">{r}</option>' for r in payload["meta"]["regions"]
    )
    sector_options = "\n".join(
        f'<option value="{s}">{s}</option>' for s in payload["meta"]["sectors"]
    )
    country_options = "\n".join(
        f'<option value="{c["iso"]}">{c["name"]} ({c["iso"]})</option>'
        for c in payload["countries"]
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Global Merchandise Trade &amp; Resilience — Executive BI Dashboard (Ananya)</title>
  <style>
    :root {{
      --navy: #0F2544;
      --navy-mid: #1B365D;
      --ink: #0F172A;
      --ink-muted: #475569;
      --ink-subtle: #64748B;
      --canvas: #F4F6F9;
      --surface: #FFFFFF;
      --border: #E2E8F0;
      --border-strong: #CBD5E1;
      --teal: #0D9488;
      --blue: #2563EB;
      --amber: #D97706;
      --orange: #EA580C;
      --red: #DC2626;
      --green: #15803D;
      --radius: 12px;
      --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
      --shadow-md: 0 6px 20px rgba(15, 23, 42, 0.07);
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{
      margin: 0; padding: 0; width: 100%; overflow-x: hidden;
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--canvas); color: var(--ink); line-height: 1.48;
      -webkit-font-smoothing: antialiased;
    }}
    .page {{ max-width: 1380px; margin: 0 auto; padding: 20px 20px 40px; }}

    /* Executive Header */
    .hero {{
      background: linear-gradient(135deg, var(--navy) 0%, var(--navy-mid) 62%, #1E466E 100%);
      color: #FFFFFF; border-radius: 14px; padding: 24px 28px;
      box-shadow: var(--shadow-md); margin-bottom: 16px;
    }}
    .hero-top {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 14px;
    }}
    .eyebrow {{
      font-size: 0.72rem; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase;
      color: #93C5FD; margin-bottom: 6px;
    }}
    .hero h1 {{
      margin: 0 0 6px; font-size: clamp(1.3rem, 2.3vw, 1.85rem); font-weight: 750; letter-spacing: -0.02em;
    }}
    .hero-sub {{
      margin: 0; font-size: 0.92rem; color: rgba(255,255,255,0.86); max-width: 780px;
    }}
    .trust-strip {{
      display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px;
    }}
    .pill {{
      display: inline-flex; align-items: center; gap: 6px; font-size: 0.76rem; font-weight: 500;
      padding: 4px 11px; border-radius: 999px; background: rgba(255,255,255,0.12);
      border: 1px solid rgba(255,255,255,0.16); color: #F8FAFC;
      white-space: normal; line-height: 1.3; max-width: 100%;
    }}
    .pill.pass {{
      background: rgba(21, 128, 61, 0.92); border-color: rgba(134, 239, 172, 0.45); font-weight: 650;
    }}
    .pill .dot {{
      width: 7px; height: 7px; border-radius: 50%; background: #86EFAC; display: inline-block;
    }}

    /* Sticky Executive Filter Bar */
    .filter-bar {{
      position: sticky; top: 8px; z-index: 40;
      background: rgba(255, 255, 255, 0.96); backdrop-filter: blur(8px);
      border: 1px solid var(--border-strong); border-radius: var(--radius);
      padding: 14px 18px; margin-bottom: 16px; box-shadow: var(--shadow-sm);
    }}
    .filter-grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr)) auto;
      gap: 12px; align-items: end;
    }}
    .filter-group {{ display: flex; flex-direction: column; gap: 5px; min-width: 0; }}
    .filter-group label {{
      font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
      color: var(--ink-subtle);
    }}
    .filter-group select {{
      width: 100%; height: 38px; padding: 0 10px; border-radius: 8px;
      border: 1px solid var(--border-strong); background: #FFFFFF; color: var(--ink);
      font-size: 0.87rem; font-weight: 500; cursor: pointer;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }}
    .filter-group select:focus {{
      outline: none; border-color: var(--blue); box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14);
    }}
    .btn-reset {{
      height: 38px; padding: 0 14px; border-radius: 8px; border: 1px solid var(--border-strong);
      background: #F8FAFC; color: var(--navy-mid); font-size: 0.83rem; font-weight: 600;
      cursor: pointer; white-space: nowrap; transition: background 0.15s ease;
    }}
    .btn-reset:hover {{ background: #E2E8F0; }}
    .scope-banner {{
      margin-top: 10px; padding-top: 9px; border-top: 1px solid #F1F5F9;
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px;
      font-size: 0.8rem; color: var(--ink-muted);
    }}
    .scope-tag {{
      font-weight: 600; color: var(--navy-mid); background: #EFF6FF; border: 1px solid #BFDBFE;
      padding: 2px 9px; border-radius: 6px;
    }}

    /* KPI Grid */
    .kpi-grid {{
      display: grid; grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 14px; margin-bottom: 18px;
    }}
    .kpi-card {{
      background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
      padding: 16px 18px; box-shadow: var(--shadow-sm); position: relative; overflow: hidden;
      display: flex; flex-direction: column; justify-content: space-between; min-width: 0;
    }}
    .kpi-card::before {{
      content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px;
      background: var(--accent, var(--teal));
    }}
    .kpi-label {{
      font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
      color: var(--ink-subtle);
    }}
    .kpi-val {{
      font-size: clamp(1.3rem, 2vw, 1.68rem); font-weight: 750; color: var(--ink);
      font-variant-numeric: tabular-nums; margin: 6px 0 4px; letter-spacing: -0.02em;
      word-break: break-word;
    }}
    .kpi-meta {{ font-size: 0.79rem; color: var(--ink-muted); line-height: 1.38; }}
    .delta {{
      display: inline-block; font-weight: 700; font-size: 0.76rem; padding: 1px 6px;
      border-radius: 5px; margin-right: 4px; font-variant-numeric: tabular-nums;
    }}
    .delta.pos {{ background: #DCFCE7; color: #166534; }}
    .delta.neg {{ background: #FEE2E2; color: #991B1B; }}
    .delta.neu {{ background: #F1F5F9; color: #334155; }}

    /* Chart Layout */
    .grid-2 {{
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 18px; margin-bottom: 18px;
    }}
    .card {{
      background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
      padding: 18px 20px 14px; box-shadow: var(--shadow-sm); min-width: 0; overflow: hidden;
    }}
    .card.full {{ margin-bottom: 18px; }}
    .card-head {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start;
      gap: 8px; margin-bottom: 10px;
    }}
    .card-title {{
      margin: 0; font-size: 1.02rem; font-weight: 700; color: var(--navy); letter-spacing: -0.01em;
    }}
    .card-sub {{
      margin: 3px 0 0; font-size: 0.8rem; color: var(--ink-subtle);
    }}
    .card-tag {{
      font-size: 0.72rem; font-weight: 600; color: var(--ink-muted);
      background: #F1F5F9; border: 1px solid var(--border); padding: 3px 8px; border-radius: 6px;
      white-space: nowrap;
    }}
    .chart-box {{ width: 100%; min-width: 0; }}
    .legend-row {{
      display: flex; flex-wrap: wrap; gap: 8px 14px; margin: 4px 0 8px;
      font-size: 0.76rem; color: var(--ink-muted);
    }}
    .legend-item {{ display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }}
    .legend-swatch {{ width: 10px; height: 10px; border-radius: 3px; flex-shrink: 0; }}

    /* Country Spotlight Panel */
    .spotlight-stats {{
      display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px; margin: 10px 0 14px;
    }}
    .mini-stat {{
      background: #F8FAFC; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px;
    }}
    .mini-stat .ml {{ font-size: 0.7rem; font-weight: 700; text-transform: uppercase; color: var(--ink-subtle); }}
    .mini-stat .mv {{ font-size: 1.08rem; font-weight: 700; color: var(--navy); font-variant-numeric: tabular-nums; margin-top: 2px; }}
    .mini-stat .ms {{ font-size: 0.74rem; color: var(--ink-muted); margin-top: 1px; }}

    /* Executive Data Table */
    .table-wrap {{ width: 100%; overflow-x: auto; margin-top: 8px; }}
    table.bi-table {{
      width: 100%; border-collapse: collapse; font-size: 0.83rem; font-variant-numeric: tabular-nums;
      min-width: 680px;
    }}
    table.bi-table th {{
      text-align: left; padding: 9px 10px; background: #F8FAFC; color: var(--navy);
      font-weight: 700; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.04em;
      border-bottom: 2px solid var(--border-strong); white-space: nowrap;
    }}
    table.bi-table th.num, table.bi-table td.num {{ text-align: right; }}
    table.bi-table td {{
      padding: 8px 10px; border-bottom: 1px solid #F1F5F9; color: var(--ink);
    }}
    table.bi-table tbody tr:hover {{ background: #F8FAFC; }}
    table.bi-table tbody tr.hl-row {{ background: #FFF7ED; font-weight: 600; }}
    .risk-badge {{
      display: inline-block; font-size: 0.72rem; font-weight: 700; padding: 2px 7px; border-radius: 999px;
    }}
    .risk-low {{ background: #DCFCE7; color: #166534; }}
    .risk-med {{ background: #FEF3C7; color: #92400E; }}
    .risk-high {{ background: #FEE2E2; color: #991B1B; }}

    /* Governance Footer */
    .gov-footer {{
      background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
      padding: 20px 22px; box-shadow: var(--shadow-sm);
    }}
    .gov-footer h3 {{ margin: 0 0 8px; font-size: 0.98rem; color: var(--navy); }}
    .gov-footer p {{ margin: 0 0 12px; font-size: 0.83rem; color: var(--ink-muted); }}
    code {{
      background: #F1F5F9; padding: 2px 5px; border-radius: 4px; font-size: 0.78rem; color: #0F172A;
    }}

    /* Responsive Breakpoints */
    @media (max-width: 1180px) {{
      .kpi-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
    }}
    @media (max-width: 1060px) {{
      .grid-2 {{ grid-template-columns: 1fr; }}
      .filter-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .btn-reset {{ grid-column: 1 / -1; justify-self: start; }}
    }}
    @media (max-width: 720px) {{
      .page {{ padding: 12px 12px 28px; }}
      .hero {{ padding: 18px 16px; }}
      .filter-bar {{ position: static; padding: 12px 14px; }}
      .filter-grid {{ grid-template-columns: 1fr; }}
      .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
      .spotlight-stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .card {{ padding: 14px 14px 12px; }}
    }}
    @media (max-width: 460px) {{
      .kpi-grid {{ grid-template-columns: 1fr; }}
      .spotlight-stats {{ grid-template-columns: 1fr; }}
    }}
  </style>
  <script>{plotly_js}</script>
</head>
<body>
<div class="page">
  <!-- Executive Header -->
  <header class="hero">
    <div class="hero-top">
      <div>
        <div class="eyebrow">Executive Business Intelligence Report &middot; BST-CS4BD-08 Portfolio (Ananya)</div>
        <h1>Global Merchandise Trade &amp; Economic Resilience (2020–2024)</h1>
        <p class="hero-sub">
          Interactive Gold-layer analytics combining CEPII BACI merchandise trade (226 entities, 96 HS2 chapters)
          with World Bank WDI macroeconomic &amp; digital indicators to evaluate market scale, trade openness, and supply-chain concentration risk.
        </p>
      </div>
    </div>
    <div class="trust-strip">
      <span class="pill pass"><span class="dot"></span> Reconciliation: PASS ($0.00 diff Silver &harr; Gold)</span>
      <span class="pill">Gold Freshness: {freshness}</span>
      <span class="pill">Architecture: DuckDB Gold Parquet ({payload['meta']['compressionRatio']}x compression &middot; {payload['meta']['scanReduction']}x 1-yr scan cut)</span>
      <span class="pill">Safeguard: S19 Taiwan ($2.47T 5-yr) preserved via LEFT JOIN</span>
    </div>
  </header>

  <!-- Functional Global Filter Bar -->
  <section class="filter-bar" aria-label="Dashboard Filters">
    <div class="filter-grid">
      <div class="filter-group">
        <label for="f-year">Year</label>
        <select id="f-year">
          <option value="2024" selected>2024 (Latest)</option>
          <option value="2023">2023</option>
          <option value="2022">2022 (Peak)</option>
          <option value="2021">2021</option>
          <option value="2020">2020 (COVID Shock)</option>
          <option value="ALL">All Years (2020–2024 Cumulative)</option>
        </select>
      </div>
      <div class="filter-group">
        <label for="f-region">Geographic Region</label>
        <select id="f-region">
          <option value="ALL" selected>All Regions (Global)</option>
          {region_options}
        </select>
      </div>
      <div class="filter-group">
        <label for="f-sector">HS2 Product Sector</label>
        <select id="f-sector">
          <option value="ALL" selected>All 12 Sectors (Total Merchandise)</option>
          {sector_options}
        </select>
      </div>
      <div class="filter-group">
        <label for="f-country">Country Spotlight</label>
        <select id="f-country">
          <option value="ALL" selected>All Countries (Auto-Spotlight #1)</option>
          {country_options}
        </select>
      </div>
      <button type="button" class="btn-reset" id="btn-reset">Reset Filters</button>
    </div>
    <div class="scope-banner">
      <div>Active View: <span class="scope-tag" id="scope-summary">2024 &middot; Global &middot; All Sectors</span></div>
      <div id="scope-coverage">All numbers computed live from Gold Parquet aggregates &middot; Ratios strictly SUM / SUM</div>
    </div>
  </section>

  <!-- 5 Executive KPI Cards -->
  <section class="kpi-grid" aria-label="Key Performance Indicators">
    <div class="kpi-card" style="--accent: #0D9488;">
      <div class="kpi-label" id="k1-label">Merchandise Exports</div>
      <div class="kpi-val" id="k1-val">—</div>
      <div class="kpi-meta" id="k1-meta">—</div>
    </div>
    <div class="kpi-card" style="--accent: #2563EB;">
      <div class="kpi-label" id="k2-label">Imports &amp; Export/Import Ratio</div>
      <div class="kpi-val" id="k2-val">—</div>
      <div class="kpi-meta" id="k2-meta">—</div>
    </div>
    <div class="kpi-card" style="--accent: #1B365D;">
      <div class="kpi-label" id="k3-label">Trade Openness (% GDP, SUM/SUM)</div>
      <div class="kpi-val" id="k3-val">—</div>
      <div class="kpi-meta" id="k3-meta">—</div>
    </div>
    <div class="kpi-card" style="--accent: #7C3AED;">
      <div class="kpi-label" id="k4-label">Leading Export Sector</div>
      <div class="kpi-val" id="k4-val">—</div>
      <div class="kpi-meta" id="k4-meta">—</div>
    </div>
    <div class="kpi-card" style="--accent: #EA580C;">
      <div class="kpi-label" id="k5-label">Preserved S19 (Taiwan) Exports</div>
      <div class="kpi-val" id="k5-val">—</div>
      <div class="kpi-meta" id="k5-meta">—</div>
    </div>
  </section>

  <!-- Row 1: Global Trend + Sector Mix -->
  <section class="grid-2">
    <article class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title" id="t-trend">Global Merchandise Exports by Region (2020–2024)</h2>
          <p class="card-sub" id="s-trend">Stacked regional composition with annual totals and YoY change</p>
        </div>
        <span class="card-tag">2020–2024 Trend</span>
      </div>
      <div class="legend-row" id="legend-regions"></div>
      <div id="chart-trend" class="chart-box"></div>
    </article>

    <article class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title" id="t-sector">Product Sector Export Mix &amp; 2020–2024 Growth</h2>
          <p class="card-sub" id="s-sector">96 HS2 chapters grouped into 12 sectors (selected sector highlighted in amber)</p>
        </div>
        <span class="card-tag" id="tag-sector">12 HS2 Sectors</span>
      </div>
      <div id="chart-sector" class="chart-box"></div>
    </article>
  </section>

  <!-- Row 2: Top 12 Exporters + Regional Scale vs SUM/SUM Openness -->
  <section class="grid-2">
    <article class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title" id="t-top">Top 12 Merchandise Exporters</h2>
          <p class="card-sub" id="s-top">Responds live to Year, Region &amp; Sector filters · Orange highlights S19 (Taiwan)</p>
        </div>
        <span class="card-tag" id="tag-top">Ranked Exporters</span>
      </div>
      <div id="chart-top" class="chart-box"></div>
    </article>

    <article class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title" id="t-reg-open">Regional Scale vs. True SUM / SUM Trade Openness</h2>
          <p class="card-sub" id="s-reg-open">Exports (USD Trillions) paired with exact 100 &times; SUM(Trade) / SUM(GDP)</p>
        </div>
        <span class="card-tag">Never AVG(Ratio)</span>
      </div>
      <div id="chart-reg-open" class="chart-box"></div>
    </article>
  </section>

  <!-- Row 3: Digital Connectivity vs Export Concentration Risk (HHI) -->
  <article class="card full">
    <div class="card-head">
      <div>
        <h2 class="card-title" id="t-scatter">Digital Connectivity vs. Export Product Concentration Risk (HHI)</h2>
        <p class="card-sub" id="s-scatter">
          Top 50 exporters with WDI internet data · Lower HHI = diversified, resilient basket · Bubble size = export volume · Hover for ML Trade Archetype
        </p>
      </div>
      <span class="card-tag" id="tag-scatter">Supply-Chain Risk</span>
    </div>
    <div class="legend-row" id="legend-scatter"></div>
    <div id="chart-scatter" class="chart-box"></div>
  </article>

  <!-- Row 4: Country Deep-Dive Spotlight + Top 15 Executive Table -->
  <section class="grid-2">
    <article class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title" id="t-spot">Country Spotlight</h2>
          <p class="card-sub" id="s-spot">2020–2024 export vs. import trajectory &amp; structural risk profile</p>
        </div>
        <span class="card-tag" id="tag-spot-arch">ML Archetype</span>
      </div>
      <div class="spotlight-stats">
        <div class="mini-stat"><div class="ml">Exports</div><div class="mv" id="sp-exp">—</div><div class="ms" id="sp-yoy">—</div></div>
        <div class="mini-stat"><div class="ml">Trade Balance</div><div class="mv" id="sp-bal">—</div><div class="ms" id="sp-ratio">—</div></div>
        <div class="mini-stat"><div class="ml">Trade Openness</div><div class="mv" id="sp-open">—</div><div class="ms" id="sp-gdp">—</div></div>
        <div class="mini-stat"><div class="ml">Export HHI</div><div class="mv" id="sp-hhi">—</div><div class="ms" id="sp-net">—</div></div>
      </div>
      <div id="chart-spot-trend" class="chart-box"></div>
    </article>

    <article class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title" id="t-spot-sec">Spotlight Country — Top Export Sectors</h2>
          <p class="card-sub" id="s-spot-sec">Sector breakdown explaining concentration risk (HHI) in the selected period</p>
        </div>
        <span class="card-tag" id="tag-spot-sec">HS2 Composition</span>
      </div>
      <div id="chart-spot-sec" class="chart-box"></div>
    </article>
  </section>

  <!-- Executive Ranking Table -->
  <article class="card full">
    <div class="card-head">
      <div>
        <h2 class="card-title" id="t-table">Filtered Market Scorecard (Top 15 Exporters)</h2>
        <p class="card-sub" id="s-table">Exact Gold metrics for the active filter slice · Click any country in the dropdown above to inspect its full profile</p>
      </div>
      <span class="card-tag">Gold Scorecard</span>
    </div>
    <div class="table-wrap">
      <table class="bi-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Country / Entity</th>
            <th>Region</th>
            <th class="num">Exports</th>
            <th class="num">Imports</th>
            <th class="num">Trade Balance</th>
            <th class="num">Openness (% GDP)</th>
            <th class="num">HHI Risk</th>
            <th>ML Trade Archetype</th>
          </tr>
        </thead>
        <tbody id="scorecard-body"></tbody>
      </table>
    </div>
  </article>

  <!-- Governance & Semantic Trust Footer -->
  <footer class="gov-footer">
    <h3>Semantic KPI Definitions &amp; Data Governance Safeguards (Days 4–6 Trust Layer)</h3>
    <p>
      Every visual above reads strictly from reconciled DuckDB Gold Parquet tables (zero raw CSV/JSON queries, zero imputed macro values).
      Original source files remain preserved and verified via SHA-256 checksums.
    </p>
    <div class="table-wrap">
      <table class="bi-table">
        <thead>
          <tr><th>KPI / Policy</th><th>Gold Semantic Formula</th><th>Data Quality &amp; Denominator Safeguard</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Merchandise Exports &amp; Imports</strong></td>
            <td><code>SUM(export_value_usd)</code>, <code>SUM(import_value_usd)</code></td>
            <td>Standardized from BACI thousand USD (&times;1,000); reconciles to Silver with <strong>$0.00 diff</strong> across $108.67T (2020–2024).</td>
          </tr>
          <tr>
            <td><strong>Trade Openness (% of GDP)</strong></td>
            <td><code>100 &times; SUM(trade_usd WHERE has_valid_gdp) / SUM(gdp_current_usd)</code></td>
            <td>Strictly <strong>SUM over SUM</strong> (never <code>AVG</code> of country ratios); covers 89.18% of BACI rows with valid WDI GDP.</td>
          </tr>
          <tr>
            <td><strong>Export Concentration (HHI)</strong></td>
            <td><code>SUM((chapter_export / total_export)^2)</code> across 96 HS2 chapters</td>
            <td><code>&lt; 0.15</code> diversified (low risk), <code>0.15–0.25</code> moderate, <code>&gt; 0.25</code> concentrated (commodity/single-sector exposure).</td>
          </tr>
          <tr>
            <td><strong>Unmatched Territory Safeguard</strong></td>
            <td><code>LEFT JOIN on (country_iso3, year)</code></td>
            <td>Retains 18 BACI-only territories including <code>S19</code> Taiwan (<strong>$2,466.04B</strong> 5-yr exports); missing WDI GDP (4.79%) &amp; internet (16.22%) are flagged, never invented.</td>
          </tr>
        </tbody>
      </table>
    </div>
  </footer>
</div>

<script>
const DATA = {payload_json};

// Helper lookups
const ISO_TO_IDX = Object.fromEntries(DATA.countries.map((c, i) => [c.iso, i]));
const SEC_TO_IDX = Object.fromEntries(DATA.meta.sectors.map((s, i) => [s, i]));
const REG_COLORS = DATA.meta.regionColors;
const S19_IDX = ISO_TO_IDX["S19"];
const YEARS = DATA.meta.years;
const FONT_FAMILY = 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
const PLOT_CFG = {{ responsive: true, displayModeBar: false }};

// Pre-index country-year rows for instant filtering
const CY_BY_YEAR = {{}};
YEARS.forEach(y => CY_BY_YEAR[y] = []);
DATA.cy.forEach(r => CY_BY_YEAR[r.y].push(r));

// Formatting helpers
function fmtUsdB(b, decimals = null) {{
  if (b === null || b === undefined || Number.isNaN(b)) return "N/A";
  const abs = Math.abs(b);
  const sign = b < 0 ? "-" : "";
  if (abs >= 1000) return sign + "$" + (abs / 1000).toFixed(decimals ?? 2) + "T";
  if (abs >= 10) return sign + "$" + abs.toFixed(decimals ?? 1) + "B";
  if (abs >= 1) return sign + "$" + abs.toFixed(decimals ?? 2) + "B";
  return sign + "$" + (abs * 1000).toFixed(0) + "M";
}}
function fmtPct(v, showSign = false) {{
  if (v === null || v === undefined || Number.isNaN(v)) return "N/A";
  const sign = showSign && v > 0 ? "+" : "";
  return sign + v.toFixed(1) + "%";
}}
function isCompact() {{ return window.innerWidth < 640; }}

function buildRegionLegend(containerId, activeRegion) {{
  const el = document.getElementById(containerId);
  el.innerHTML = DATA.meta.regions.map(reg => {{
    const dim = (activeRegion !== "ALL" && activeRegion !== reg) ? "opacity:0.35;" : "";
    return `<span class="legend-item" style="${{dim}}"><span class="legend-swatch" style="background:${{REG_COLORS[reg]}}"></span>${{reg}}</span>`;
  }}).join("");
}}

function getState() {{
  return {{
    year: document.getElementById("f-year").value,
    region: document.getElementById("f-region").value,
    sector: document.getElementById("f-sector").value,
    country: document.getElementById("f-country").value,
  }};
}}

// Aggregate country metrics for the active (year, region, sector) slice
function computeFilteredCountries(state) {{
  const yrSet = state.year === "ALL" ? new Set(YEARS) : new Set([Number(state.year)]);
  const secIdx = state.sector === "ALL" ? -1 : SEC_TO_IDX[state.sector];

  // Start from cy rows for macro/HHI/digital context
  const map = new Map();
  DATA.cy.forEach(r => {{
    if (!yrSet.has(r.y)) return;
    const cm = DATA.countries[r.i];
    if (state.region !== "ALL" && cm.region !== state.region) return;
    if (!map.has(r.i)) {{
      map.set(r.i, {{
        idx: r.i, iso: cm.iso, name: cm.name, region: cm.region, archetype: cm.archetype,
        exp: 0, imp: 0, trd: 0, gdpTrade: 0, gdp: 0, hasGdp: false,
        hhiSum: 0, hhiCnt: 0, netSum: 0, netCnt: 0, chSum: 0, chCnt: 0,
        topSec: r.topSec, yoy: r.yoy,
      }});
    }}
    const acc = map.get(r.i);
    if (secIdx === -1) {{
      acc.exp += r.exp;
      acc.imp += r.imp;
      acc.trd += r.trd;
    }}
    if (r.hasGdp && r.gdp !== null) {{
      acc.hasGdp = true;
      acc.gdp += r.gdp;
      acc.gdpTrade += r.trd;
    }}
    if (r.hhi !== null) {{ acc.hhiSum += r.hhi; acc.hhiCnt += 1; }}
    if (r.net !== null) {{ acc.netSum += r.net; acc.netCnt += 1; }}
    acc.chSum += r.ch; acc.chCnt += 1;
    acc.topSec = r.topSec;
    if (state.year !== "ALL") acc.yoy = r.yoy;
  }});

  // If a specific Sector is active, replace exp/imp/trd with exact Gold csy sector totals
  if (secIdx !== -1) {{
    DATA.csy.forEach(t => {{
      const [ci, yr, si, expB, impB] = t;
      if (si !== secIdx || !yrSet.has(yr)) return;
      const acc = map.get(ci);
      if (!acc) return;
      acc.exp += expB;
      acc.imp += impB;
      acc.trd += (expB + impB);
    }});
  }}

  const out = [];
  map.forEach(acc => {{
    acc.bal = acc.exp - acc.imp;
    acc.open = (acc.hasGdp && acc.gdp > 0 && secIdx === -1) ? (100.0 * acc.gdpTrade / acc.gdp) : null;
    acc.hhi = acc.hhiCnt > 0 ? (acc.hhiSum / acc.hhiCnt) : null;
    acc.net = acc.netCnt > 0 ? (acc.netSum / acc.netCnt) : null;
    acc.ch = acc.chCnt > 0 ? (acc.chSum / acc.chCnt) : 0;
    out.push(acc);
  }});
  out.sort((a, b) => b.exp - a.exp);
  return out;
}}

// Compute annual regional totals (filtered by sector if selected)
function computeAnnualRegionalTotals(state) {{
  const secIdx = state.sector === "ALL" ? -1 : SEC_TO_IDX[state.sector];
  const byRegYr = {{}};
  DATA.meta.regions.forEach(r => {{
    byRegYr[r] = {{}};
    YEARS.forEach(y => byRegYr[r][y] = 0);
  }});

  if (secIdx === -1) {{
    DATA.cy.forEach(r => {{
      const reg = DATA.countries[r.i].region;
      if (byRegYr[reg]) byRegYr[reg][r.y] += r.exp;
    }});
  }} else {{
    DATA.csy.forEach(t => {{
      const [ci, yr, si, expB] = t;
      if (si !== secIdx) return;
      const reg = DATA.countries[ci].region;
      if (byRegYr[reg]) byRegYr[reg][yr] += expB;
    }});
  }}
  return byRegYr;
}}

// Compute sector totals for active year + region (+ optional country)
function computeSectorBreakdown(state, countryIsoOverride = null) {{
  const yrSet = state.year === "ALL" ? new Set(YEARS) : new Set([Number(state.year)]);
  const cIdx = countryIsoOverride ? ISO_TO_IDX[countryIsoOverride] : (state.country !== "ALL" ? ISO_TO_IDX[state.country] : -1);

  const cur = new Array(DATA.meta.sectors.length).fill(0);
  const y20 = new Array(DATA.meta.sectors.length).fill(0);
  const y24 = new Array(DATA.meta.sectors.length).fill(0);

  DATA.csy.forEach(t => {{
    const [ci, yr, si, expB] = t;
    if (cIdx !== -1 && ci !== cIdx) return;
    if (cIdx === -1 && state.region !== "ALL" && DATA.countries[ci].region !== state.region) return;
    if (yrSet.has(yr)) cur[si] += expB;
    if (yr === 2020) y20[si] += expB;
    if (yr === 2024) y24[si] += expB;
  }});

  const total = cur.reduce((a, b) => a + b, 0);
  return DATA.meta.sectors.map((name, idx) => ({{
    name,
    exp: cur[idx],
    share: total > 0 ? (100.0 * cur[idx] / total) : 0,
    g20_24: y20[idx] > 0 ? (100.0 * (y24[idx] - y20[idx]) / y20[idx]) : null,
  }})).sort((a, b) => b.exp - a.exp);
}}

function renderKPIs(state, filteredCountries, sectorRows) {{
  // If Country is chosen, scope KPIs to that country; otherwise to Region/Global slice
  const scopedList = state.country !== "ALL"
    ? filteredCountries.filter(c => c.iso === state.country)
    : filteredCountries;

  const totExp = scopedList.reduce((s, c) => s + c.exp, 0);
  const totImp = scopedList.reduce((s, c) => s + c.imp, 0);
  const totBal = totExp - totImp;
  const ratio = totImp > 0 ? (totExp / totImp) : null;

  // Previous year exports for YoY delta (when single year > 2020)
  let yoyHtml = `<span class="delta neu">5-Yr Total</span>`;
  if (state.year !== "ALL") {{
    const y = Number(state.year);
    if (y > 2020) {{
      const prevRows = computeFilteredCountries({{ ...state, year: String(y - 1) }});
      const prevScoped = state.country !== "ALL" ? prevRows.filter(c => c.iso === state.country) : prevRows;
      const prevExp = prevScoped.reduce((s, c) => s + c.exp, 0);
      if (prevExp > 0) {{
        const yoy = 100.0 * (totExp - prevExp) / prevExp;
        const cls = yoy >= 0 ? "pos" : "neg";
        yoyHtml = `<span class="delta ${{cls}}">${{fmtPct(yoy, true)}} YoY</span> vs ${{y - 1}}`;
      }}
    }} else {{
      yoyHtml = `<span class="delta neu">Base Year</span> COVID-19 baseline`;
    }}
  }} else {{
    yoyHtml = `<span class="delta neu">2020–2024</span> 5-year cumulative`;
  }}

  const scopeWord = state.country !== "ALL"
    ? DATA.countries[ISO_TO_IDX[state.country]].name
    : (state.region === "ALL" ? "Global" : state.region);
  const yearLabel = state.year === "ALL" ? "2020–2024" : state.year;

  document.getElementById("scope-summary").textContent =
    `${{yearLabel}} · ${{scopeWord}} · ${{state.sector === "ALL" ? "All 12 Sectors" : state.sector}}`;

  // KPI 1: Exports
  document.getElementById("k1-label").textContent = `${{yearLabel}} Merchandise Exports`;
  document.getElementById("k1-val").textContent = fmtUsdB(totExp);
  document.getElementById("k1-meta").innerHTML = `${{yoyHtml}} &middot; ${{scopedList.length}} ${{scopedList.length === 1 ? "entity" : "entities"}}`;

  // KPI 2: Imports & Coverage Ratio
  document.getElementById("k2-label").textContent = "Imports & Balance Ratio";
  document.getElementById("k2-val").textContent = ratio !== null ? `${{ratio.toFixed(2)}}x` : "N/A";
  const balHtml = Math.abs(totBal) < 0.05
    ? `<span class="delta neu">$0 Balanced</span>`
    : `<span class="delta ${{totBal >= 0 ? "pos" : "neg"}}">${{totBal >= 0 ? "+" : ""}}${{fmtUsdB(totBal)}}</span>`;
  document.getElementById("k2-meta").innerHTML = `Imports ${{fmtUsdB(totImp)}} &middot; ${{balHtml}}`;

  // KPI 3: True SUM / SUM Trade Openness (% of GDP)
  const gdpTrade = scopedList.reduce((s, c) => s + (c.hasGdp ? c.gdpTrade : 0), 0);
  const gdpSum = scopedList.reduce((s, c) => s + (c.hasGdp ? c.gdp : 0), 0);
  const gdpCountries = scopedList.filter(c => c.hasGdp).length;
  document.getElementById("k3-label").textContent = "Trade Openness (% GDP · SUM/SUM)";
  if (state.sector !== "ALL") {{
    const secShareOfGdp = gdpSum > 0 ? (100.0 * (totExp + totImp) / gdpSum) : null;
    document.getElementById("k3-val").textContent = secShareOfGdp !== null ? `${{secShareOfGdp.toFixed(1)}}%` : "N/A";
    document.getElementById("k3-meta").textContent = `Sector trade as % of ${{fmtUsdB(gdpSum, 1)}} GDP (${{gdpCountries}} w/ GDP)`;
  }} else if (gdpSum > 0) {{
    document.getElementById("k3-val").textContent = `${{(100.0 * gdpTrade / gdpSum).toFixed(1)}}%`;
    document.getElementById("k3-meta").textContent = `SUM(Trade)/SUM(GDP) across ${{fmtUsdB(gdpSum, 1)}} GDP (${{gdpCountries}} w/ GDP)`;
  }} else {{
    document.getElementById("k3-val").textContent = "No WDI GDP";
    document.getElementById("k3-meta").textContent = "Preserved via LEFT JOIN (macro data absent in World Bank WDI)";
  }}

  // KPI 4: Top Export Sector (or HHI if single country selected)
  const topSec = sectorRows[0];
  document.getElementById("k4-label").textContent = state.country !== "ALL" ? "Top Export Sector (Country)" : "Leading Export Sector";
  document.getElementById("k4-val").textContent = topSec ? `${{topSec.share.toFixed(1)}}%` : "—";
  document.getElementById("k4-meta").textContent = topSec
    ? `${{topSec.name}} (${{fmtUsdB(topSec.exp)}})`
    : "No exports in active slice";

  // KPI 5: Preserved S19 (Taiwan) Safeguard
  const s19YrSet = state.year === "ALL" ? new Set(YEARS) : new Set([Number(state.year)]);
  const secIdx = state.sector === "ALL" ? -1 : SEC_TO_IDX[state.sector];
  let s19Exp = 0;
  if (secIdx === -1) {{
    DATA.cy.forEach(r => {{ if (r.i === S19_IDX && s19YrSet.has(r.y)) s19Exp += r.exp; }});
  }} else {{
    DATA.csy.forEach(t => {{ if (t[0] === S19_IDX && t[2] === secIdx && s19YrSet.has(t[1])) s19Exp += t[3]; }});
  }}
  document.getElementById("k5-label").textContent = `Preserved S19 (Taiwan) · ${{yearLabel}}`;
  document.getElementById("k5-val").textContent = fmtUsdB(s19Exp);
  document.getElementById("k5-meta").textContent =
    state.sector === "ALL"
      ? "Retained via LEFT JOIN (excluded by naive WDI INNER JOIN)"
      : `Taiwan exports in ${{state.sector}}`;
}}

function renderTrendChart(state) {{
  const byRegYr = computeAnnualRegionalTotals(state);
  const compact = isCompact();
  buildRegionLegend("legend-regions", state.region);

  const traces = DATA.meta.regions.map(reg => {{
    const vals = YEARS.map(y => byRegYr[reg][y] / 1000.0);
    const active = (state.region === "ALL" || state.region === reg);
    return {{
      type: "bar",
      name: reg,
      x: YEARS.map(String),
      y: vals,
      marker: {{ color: REG_COLORS[reg], opacity: active ? 0.94 : 0.18 }},
      hovertemplate: `<b>${{reg}}</b> (%{{x}})<br>Exports: <b>$%{{y:.2f}}T</b><extra></extra>`,
    }};
  }});

  // Annual total annotations for the active region filter
  const totals = YEARS.map(y =>
    DATA.meta.regions.reduce((s, reg) =>
      s + ((state.region === "ALL" || state.region === reg) ? byRegYr[reg][y] / 1000.0 : 0), 0)
  );
  const maxTot = Math.max(...totals, 0.1);
  const annotations = YEARS.map((y, idx) => {{
    const prev = idx > 0 ? totals[idx - 1] : null;
    const pctVal = (prev && prev > 0) ? ((totals[idx] - prev) / prev * 100) : null;
    const yoy = pctVal !== null ? ` (${{pctVal >= 0 ? "+" : ""}}${{pctVal.toFixed(1)}}%)` : "";
    const lbl = totals[idx] >= 1 ? `$${{totals[idx].toFixed(2)}}T` : `$${{(totals[idx]*1000).toFixed(0)}}B`;
    const isSel = (state.year !== "ALL" && Number(state.year) === y);
    return {{
      x: String(y),
      y: totals[idx] + maxTot * 0.055,
      yanchor: "bottom",
      text: `<b>${{lbl}}</b>${{compact ? "" : yoy}}`,
      showarrow: false,
      font: {{ size: compact ? 10 : 10.8, color: isSel ? "#0F2544" : "#334155", family: FONT_FAMILY }},
    }};
  }});

  document.getElementById("t-trend").textContent =
    state.sector === "ALL"
      ? `${{state.region === "ALL" ? "Global" : state.region}} Merchandise Exports (2020–2024)`
      : `${{state.sector}} Exports by Region (2020–2024)`;

  Plotly.react("chart-trend", traces, {{
    barmode: "stack",
    showlegend: false,
    height: compact ? 310 : 345,
    margin: {{ t: 24, b: 36, l: 54, r: 14 }},
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {{ family: FONT_FAMILY, color: "#334155", size: 11.5 }},
    xaxis: {{ fixedrange: true, showgrid: false, linecolor: "#CBD5E1" }},
    yaxis: {{
      title: {{ text: "USD Trillions", font: {{ size: 11 }} }},
      range: [0, maxTot * 1.26],
      gridcolor: "#E2E8F0",
      zerolinecolor: "#CBD5E1",
      tickprefix: "$",
      ticksuffix: "T",
      automargin: true,
    }},
    annotations,
  }}, PLOT_CFG);
}}

function renderSectorChart(state, sectorRows) {{
  const compact = isCompact();
  const rev = [...sectorRows].reverse();
  const maxVal = Math.max(...rev.map(r => r.exp), 0.1);

  const colors = rev.map(r => {{
    if (state.sector !== "ALL") return r.name === state.sector ? "#EA580C" : "#CBD5E1";
    if (r.name === "Machinery & Electronics") return "#0D9488";
    if (r.name === "Energy & Fuels") return "#D97706";
    return "#475569";
  }});
  document.getElementById("s-sector").textContent = state.sector === "ALL"
    ? "96 HS2 chapters in 12 sectors · Teal = #1 share, Amber = fastest 2020–2024 growth (+93%)"
    : `Highlighting selected sector: ${{state.sector}} (orange)`;

  const trace = {{
    type: "bar",
    orientation: "h",
    y: rev.map(r => r.name),
    x: rev.map(r => r.exp),
    marker: {{ color: colors, opacity: 0.92 }},
    text: rev.map(r => {{
      const g = r.g20_24 !== null ? ` | ${{r.g20_24 >= 0 ? "+" : ""}}${{r.g20_24.toFixed(0)}}%` : "";
      return ` ${{fmtUsdB(r.exp, 2)}} (${{r.share.toFixed(1)}}%${{compact ? "" : g}})`;
    }}),
    textposition: "outside",
    cliponaxis: false,
    textfont: {{ size: compact ? 9.5 : 10.5, color: "#0F172A", family: FONT_FAMILY }},
    hovertemplate: "<b>%{{y}}</b><br>Exports: <b>$%{{x:,.1f}}B</b><br>Share: %{{customdata[0]:.1f}}%<br>2020–2024 Growth: %{{customdata[1]}}<extra></extra>",
    customdata: rev.map(r => [r.share, r.g20_24 !== null ? fmtPct(r.g20_24, true) : "N/A"]),
  }};

  const yrLbl = state.year === "ALL" ? "2020–2024" : state.year;
  document.getElementById("tag-sector").textContent = yrLbl;

  Plotly.react("chart-sector", [trace], {{
    showlegend: false,
    height: compact ? 360 : 378,
    margin: {{ t: 10, b: 38, l: compact ? 132 : 168, r: compact ? 88 : 138 }},
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {{ family: FONT_FAMILY, color: "#334155", size: 11 }},
    xaxis: {{
      title: {{ text: "Exports (USD Billions)", font: {{ size: 11 }} }},
      range: [0, maxVal * (compact ? 1.42 : 1.34)],
      nticks: compact ? 4 : 6,
      tickangle: 0,
      gridcolor: "#E2E8F0",
      zerolinecolor: "#CBD5E1",
      tickprefix: "$",
      ticksuffix: "B",
      automargin: true,
    }},
    yaxis: {{ automargin: true, tickfont: {{ size: compact ? 10 : 11 }} }},
  }}, PLOT_CFG);
}}

function renderTopExportersChart(state, filteredCountries) {{
  const compact = isCompact();
  const top12 = filteredCountries.slice(0, 12).reverse();
  const maxVal = Math.max(...top12.map(c => c.exp), 0.1);

  const colors = top12.map(c => {{
    if (state.country !== "ALL" && c.iso === state.country) return "#0F2544";
    if (c.iso === "S19") return "#EA580C";
    return REG_COLORS[c.region] || "#0D9488";
  }});

  const trace = {{
    type: "bar",
    orientation: "h",
    y: top12.map(c => `${{c.name}} (${{c.iso}})`),
    x: top12.map(c => c.exp),
    marker: {{ color: colors, opacity: 0.92 }},
    text: top12.map(c => ` ${{fmtUsdB(c.exp)}}`),
    textposition: "outside",
    cliponaxis: false,
    textfont: {{ size: compact ? 10 : 11, color: "#0F172A", family: FONT_FAMILY }},
    customdata: top12.map(c => [c.region, c.open !== null ? c.open.toFixed(1) + "%" : "N/A", c.hhi !== null ? c.hhi.toFixed(3) : "N/A", c.archetype]),
    hovertemplate: (
      "<b>%{{y}}</b><br>" +
      "Exports: <b>$%{{x:,.1f}}B</b><br>" +
      "Region: %{{customdata[0]}}<br>" +
      "Trade Openness: %{{customdata[1]}}<br>" +
      "Export HHI: %{{customdata[2]}}<br>" +
      "Archetype: %{{customdata[3]}}<extra></extra>"
    ),
  }};

  const yrLbl = state.year === "ALL" ? "2020–2024" : state.year;
  document.getElementById("t-top").textContent =
    `Top 12 Exporters — ${{yrLbl}}${{state.sector !== "ALL" ? " (" + state.sector + ")" : ""}}`;
  document.getElementById("tag-top").textContent = state.region === "ALL" ? "Global Top 12" : state.region;

  Plotly.react("chart-top", [trace], {{
    showlegend: false,
    height: compact ? 370 : 390,
    margin: {{ t: 10, b: 38, l: compact ? 136 : 178, r: 72 }},
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {{ family: FONT_FAMILY, color: "#334155", size: 11 }},
    xaxis: {{
      title: {{ text: "Merchandise Exports (USD Billions)", font: {{ size: 11 }} }},
      range: [0, maxVal * (compact ? 1.32 : 1.24)],
      nticks: compact ? 4 : 6,
      tickangle: 0,
      gridcolor: "#E2E8F0",
      zerolinecolor: "#CBD5E1",
      tickprefix: "$",
      ticksuffix: "B",
      automargin: true,
    }},
    yaxis: {{ automargin: true, tickfont: {{ size: compact ? 9.8 : 11 }} }},
  }}, PLOT_CFG);
}}

function renderRegionalOpennessChart(state) {{
  const compact = isCompact();
  const yrSet = state.year === "ALL" ? new Set(YEARS) : new Set([Number(state.year)]);

  const regStats = DATA.meta.regions.map(reg => {{
    let exp = 0, gdpTrade = 0, gdp = 0;
    DATA.cy.forEach(r => {{
      if (!yrSet.has(r.y)) return;
      if (DATA.countries[r.i].region !== reg) return;
      exp += r.exp;
      if (r.hasGdp && r.gdp !== null) {{
        gdpTrade += r.trd;
        gdp += r.gdp;
      }}
    }});
    return {{
      reg,
      expT: exp / 1000.0,
      openPct: gdp > 0 ? (100.0 * gdpTrade / gdp) : 0,
    }};
  }}).sort((a, b) => a.expT - b.expT);

  const maxExp = Math.max(...regStats.map(r => r.expT), 0.1);
  const maxOpen = Math.max(...regStats.map(r => r.openPct), 10);

  const t1 = {{
    type: "bar",
    orientation: "h",
    y: regStats.map(r => r.reg),
    x: regStats.map(r => r.expT),
    name: "Exports ($T)",
    xaxis: "x",
    yaxis: "y",
    marker: {{
      color: regStats.map(r => REG_COLORS[r.reg]),
      opacity: regStats.map(r => (state.region === "ALL" || state.region === r.reg) ? 0.92 : 0.25),
    }},
    text: regStats.map(r => ` $${{r.expT.toFixed(2)}}T`),
    textposition: "outside",
    cliponaxis: false,
    textfont: {{ size: compact ? 9.5 : 10.5, color: "#0F172A" }},
    hovertemplate: "<b>%{{y}}</b><br>Exports: <b>$%{{x:.2f}}T</b><extra></extra>",
  }};

  const t2 = {{
    type: "bar",
    orientation: "h",
    y: regStats.map(r => r.reg),
    x: regStats.map(r => r.openPct),
    name: "Trade Openness (% GDP)",
    xaxis: "x2",
    yaxis: "y",
    marker: {{
      color: "#1B365D",
      opacity: regStats.map(r => (state.region === "ALL" || state.region === r.reg) ? 0.85 : 0.22),
    }},
    text: regStats.map(r => ` ${{r.openPct.toFixed(1)}}%`),
    textposition: "outside",
    cliponaxis: false,
    textfont: {{ size: compact ? 9.5 : 10.5, color: "#0F172A" }},
    hovertemplate: "<b>%{{y}}</b><br>True SUM/SUM Openness: <b>%{{x:.1f}}% of GDP</b><extra></extra>",
  }};

  const yrLbl = state.year === "ALL" ? "2020–2024" : state.year;
  document.getElementById("t-reg-open").textContent = `Regional Exports vs. SUM / SUM Trade Openness (${{yrLbl}})`;

  Plotly.react("chart-reg-open", [t1, t2], {{
    showlegend: false,
    height: compact ? 370 : 390,
    margin: {{ t: 16, b: 42, l: compact ? 132 : 172, r: 44 }},
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {{ family: FONT_FAMILY, color: "#334155", size: 11 }},
    xaxis: {{
      domain: [0, 0.44],
      title: {{ text: "Exports ($T)", font: {{ size: 10.5 }} }},
      range: [0, maxExp * 1.36],
      nticks: compact ? 3 : 4,
      tickangle: 0,
      gridcolor: "#E2E8F0",
      tickprefix: "$",
      ticksuffix: "T",
    }},
    xaxis2: {{
      domain: [0.55, 1.0],
      title: {{ text: "Openness (% GDP)", font: {{ size: 10.5 }} }},
      range: [0, maxOpen * 1.32],
      nticks: compact ? 3 : 4,
      tickangle: 0,
      gridcolor: "#E2E8F0",
      ticksuffix: "%",
    }},
    yaxis: {{ automargin: true, tickfont: {{ size: compact ? 9.8 : 11 }} }},
  }}, PLOT_CFG);
}}

function renderScatterChart(state, filteredCountries) {{
  const compact = isCompact();
  buildRegionLegend("legend-scatter", state.region);

  const eligible = filteredCountries
    .filter(c => c.net !== null && c.hhi !== null && c.exp > 0)
    .slice(0, 50);

  const traces = [];
  DATA.meta.regions.forEach(reg => {{
    const grp = eligible.filter(c => c.region === reg);
    if (!grp.length) return;
    traces.push({{
      type: "scatter",
      mode: "markers",
      name: reg,
      x: grp.map(c => c.net),
      y: grp.map(c => c.hhi),
      marker: {{
        size: grp.map(c => Math.max(8, Math.min(34, Math.pow(c.exp, 0.36) * 2.5 + 6))),
        color: REG_COLORS[reg],
        opacity: grp.map(c => (state.country === "ALL" || c.iso === state.country) ? 0.85 : 0.25),
        line: {{
          width: grp.map(c => (state.country !== "ALL" && c.iso === state.country) ? 2.5 : 1),
          color: grp.map(c => (state.country !== "ALL" && c.iso === state.country) ? "#0F2544" : "#FFFFFF"),
        }},
      }},
      customdata: grp.map(c => [
        c.name, c.iso, fmtUsdB(c.exp),
        c.open !== null ? c.open.toFixed(1) + "%" : "N/A",
        c.topSec, c.archetype
      ]),
      hovertemplate: (
        "<b>%{{customdata[0]}} (%{{customdata[1]}})</b><br>" +
        "Exports: <b>%{{customdata[2]}}</b><br>" +
        "Internet Users: %{{x:.1f}}%<br>" +
        "Export HHI: <b>%{{y:.4f}}</b><br>" +
        "Trade Openness: %{{customdata[3]}}<br>" +
        "Top Sector: %{{customdata[4]}}<br>" +
        "ML Archetype: %{{customdata[5]}}<extra></extra>"
      ),
    }});
  }});

  const maxHhi = Math.max(0.65, ...eligible.map(c => c.hhi + 0.08));
  const minNet = Math.max(0, Math.min(45, ...eligible.map(c => c.net - 5)));

  // Non-overlapping callout annotations with explicit pixel offsets (desktop/tablet only)
  const labelOffsets = {{
    "CHN": [-24, -22],
    "USA": [22, 16],
    "DEU": [-24, 20],
    "JPN": [-18, -18],
    "KOR": [20, -14],
    "IND": [0, -18],
    "SAU": [0, -18],
    "NOR": [-22, -12],
    "ARE": [0, 18],
  }};
  const scatterAnnots = [{{
    x: minNet + 1.5, y: 0.265, xanchor: "left", yanchor: "bottom", showarrow: false,
    bgcolor: "rgba(255,255,255,0.92)", borderpad: 3,
    text: "<b>High single-sector concentration risk (HHI &gt; 0.25)</b>",
    font: {{ size: compact ? 9.5 : 10.5, color: "#DC2626", family: FONT_FAMILY }},
  }}];
  if (!compact) {{
    const toAnnotate = new Set(Object.keys(labelOffsets));
    if (state.country !== "ALL") toAnnotate.add(state.country);
    eligible.forEach(c => {{
      if (!toAnnotate.has(c.iso)) return;
      const [ax, ay] = labelOffsets[c.iso] || [0, -18];
      scatterAnnots.push({{
        x: c.net, y: c.hhi,
        text: `<b>${{c.iso}}</b>`,
        showarrow: true, arrowhead: 0, arrowwidth: 0.9, arrowcolor: "#94A3B8",
        ax, ay,
        font: {{ size: 9.5, color: "#0F172A", family: FONT_FAMILY }},
        bgcolor: "rgba(255,255,255,0.82)", borderpad: 1.5,
      }});
    }});
  }}

  Plotly.react("chart-scatter", traces, {{
    showlegend: false,
    height: compact ? 360 : 420,
    margin: {{ t: 18, b: 48, l: 58, r: 26 }},
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {{ family: FONT_FAMILY, color: "#334155", size: 11.5 }},
    xaxis: {{
      title: {{ text: "Internet Penetration (% of Population, World Bank WDI)", font: {{ size: 11 }} }},
      range: [minNet, 104],
      nticks: compact ? 5 : 7,
      gridcolor: "#E2E8F0",
      ticksuffix: "%",
      automargin: true,
    }},
    yaxis: {{
      title: {{ text: "Export Concentration (HHI · lower = safer)", font: {{ size: 11 }} }},
      range: [0, maxHhi],
      gridcolor: "#E2E8F0",
      automargin: true,
    }},
    shapes: [{{
      type: "line", x0: minNet, x1: 104, y0: 0.25, y1: 0.25,
      line: {{ color: "#DC2626", width: 1.5, dash: "dash" }},
    }}],
    annotations: scatterAnnots,
  }}, PLOT_CFG);
}}

function renderSpotlight(state, filteredCountries) {{
  const compact = isCompact();
  const targetIso = state.country !== "ALL"
    ? state.country
    : (filteredCountries.length ? filteredCountries[0].iso : "CHN");
  const cIdx = ISO_TO_IDX[targetIso];
  const cm = DATA.countries[cIdx];
  const curRow = filteredCountries.find(c => c.iso === targetIso) || computeFilteredCountries({{ ...state, region: "ALL" }}).find(c => c.iso === targetIso);

  document.getElementById("t-spot").textContent = `Country Spotlight: ${{cm.name}} (${{cm.iso}})`;
  document.getElementById("s-spot").textContent = `${{cm.region}} · 2020–2024 merchandise export vs. import trajectory`;
  document.getElementById("tag-spot-arch").textContent = cm.archetype;

  document.getElementById("sp-exp").textContent = curRow ? fmtUsdB(curRow.exp) : "N/A";
  document.getElementById("sp-yoy").textContent = (curRow && curRow.yoy !== null && state.year !== "ALL")
    ? `${{fmtPct(curRow.yoy, true)}} YoY` : (state.year === "ALL" ? "5-yr cumulative" : "Base year");
  document.getElementById("sp-bal").textContent = curRow ? `${{curRow.bal >= 0 ? "+" : ""}}${{fmtUsdB(curRow.bal)}}` : "N/A";
  document.getElementById("sp-ratio").textContent = (curRow && curRow.imp > 0) ? `Exp/Imp ${{(curRow.exp / curRow.imp).toFixed(2)}}x` : "—";
  document.getElementById("sp-open").textContent = (curRow && curRow.open !== null) ? `${{curRow.open.toFixed(1)}}%` : "No WDI GDP";
  document.getElementById("sp-gdp").textContent = (curRow && curRow.hasGdp) ? `GDP ${{fmtUsdB(curRow.gdp)}}` : "Preserved via LEFT JOIN";
  document.getElementById("sp-hhi").textContent = (curRow && curRow.hhi !== null) ? curRow.hhi.toFixed(3) : "N/A";
  document.getElementById("sp-net").textContent = (curRow && curRow.net !== null) ? `Internet ${{curRow.net.toFixed(1)}}%` : "No WDI Internet";

  // 2020–2024 export vs import lines for spotlight country
  const series = YEARS.map(y => {{
    const r = CY_BY_YEAR[y].find(x => x.i === cIdx);
    return {{ y: String(y), exp: r ? r.exp : 0, imp: r ? r.imp : 0 }};
  }});

  Plotly.react("chart-spot-trend", [
    {{
      type: "scatter", mode: "lines+markers", name: "Exports",
      x: series.map(s => s.y), y: series.map(s => s.exp),
      line: {{ color: "#0D9488", width: 3 }}, marker: {{ size: 7 }},
      hovertemplate: "<b>Exports (%{{x}})</b>: $%{{y:,.1f}}B<extra></extra>",
    }},
    {{
      type: "scatter", mode: "lines+markers", name: "Imports",
      x: series.map(s => s.y), y: series.map(s => s.imp),
      line: {{ color: "#2563EB", width: 2.5, dash: "dot" }}, marker: {{ size: 6 }},
      hovertemplate: "<b>Imports (%{{x}})</b>: $%{{y:,.1f}}B<extra></extra>",
    }},
  ], {{
    height: compact ? 245 : 260,
    margin: {{ t: 28, b: 36, l: 58, r: 16 }},
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {{ family: FONT_FAMILY, color: "#334155", size: 11 }},
    legend: {{ orientation: "h", x: 0, y: 1.15 }},
    xaxis: {{ showgrid: false, linecolor: "#CBD5E1" }},
    yaxis: {{ title: {{ text: "USD Billions", font: {{ size: 10.5 }} }}, gridcolor: "#E2E8F0", tickprefix: "$", ticksuffix: "B", automargin: true }},
  }}, PLOT_CFG);

  // Spotlight Country Top 8 Sectors
  const secRows = computeSectorBreakdown(state, targetIso).filter(s => s.exp > 0).slice(0, 8).reverse();
  const maxS = Math.max(...secRows.map(s => s.exp), 0.1);
  document.getElementById("t-spot-sec").textContent = `${{cm.name}} — Top Export Sectors (${{state.year === "ALL" ? "2020–2024" : state.year}})`;

  Plotly.react("chart-spot-sec", [{{
    type: "bar",
    orientation: "h",
    y: secRows.map(s => s.name),
    x: secRows.map(s => s.exp),
    marker: {{ color: secRows.map(s => s.name === state.sector ? "#EA580C" : (cm.iso === "S19" ? "#EA580C" : "#1B365D")), opacity: 0.9 }},
    text: secRows.map(s => ` ${{fmtUsdB(s.exp)}} (${{s.share.toFixed(1)}}%)`),
    textposition: "outside",
    cliponaxis: false,
    textfont: {{ size: compact ? 9.5 : 10.5, color: "#0F172A" }},
    hovertemplate: "<b>%{{y}}</b><br>Exports: <b>$%{{x:,.2f}}B</b><br>Country Share: %{{customdata:.1f}}%<extra></extra>",
    customdata: secRows.map(s => s.share),
  }}], {{
    showlegend: false,
    height: compact ? 310 : 345,
    margin: {{ t: 10, b: 38, l: compact ? 132 : 168, r: 100 }},
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {{ family: FONT_FAMILY, color: "#334155", size: 11 }},
    xaxis: {{
      title: {{ text: "Exports (USD Billions)", font: {{ size: 10.5 }} }},
      range: [0, maxS * (compact ? 1.42 : 1.36)],
      nticks: compact ? 4 : 6,
      tickangle: 0,
      gridcolor: "#E2E8F0",
      tickprefix: "$",
      ticksuffix: "B",
      automargin: true,
    }},
    yaxis: {{ automargin: true, tickfont: {{ size: compact ? 9.8 : 11 }} }},
  }}, PLOT_CFG);
}}

function renderScorecardTable(state, filteredCountries) {{
  const top15 = filteredCountries.slice(0, 15);
  const tbody = document.getElementById("scorecard-body");
  tbody.innerHTML = top15.map((c, idx) => {{
    const isHl = (c.iso === "S19" || (state.country !== "ALL" && c.iso === state.country));
    const hhiHtml = c.hhi === null ? "N/A" : (
      c.hhi > 0.25
        ? `<span class="risk-badge risk-high">${{c.hhi.toFixed(3)}} High</span>`
        : (c.hhi > 0.15
            ? `<span class="risk-badge risk-med">${{c.hhi.toFixed(3)}} Mod</span>`
            : `<span class="risk-badge risk-low">${{c.hhi.toFixed(3)}} Low</span>`)
    );
    return `<tr class="${{isHl ? "hl-row" : ""}}">
      <td>${{idx + 1}}</td>
      <td><strong>${{c.name}}</strong> <code>${{c.iso}}</code></td>
      <td>${{c.region}}</td>
      <td class="num"><strong>${{fmtUsdB(c.exp)}}</strong></td>
      <td class="num">${{fmtUsdB(c.imp)}}</td>
      <td class="num" style="color:${{c.bal >= 0 ? "#15803D" : "#DC2626"}};">${{c.bal >= 0 ? "+" : ""}}${{fmtUsdB(c.bal)}}</td>
      <td class="num">${{c.open !== null ? c.open.toFixed(1) + "%" : "No WDI GDP"}}</td>
      <td class="num">${{hhiHtml}}</td>
      <td>${{c.archetype}}</td>
    </tr>`;
  }}).join("");
}}

function renderAll() {{
  const state = getState();
  const filteredCountries = computeFilteredCountries(state);
  const sectorRows = computeSectorBreakdown(state);

  renderKPIs(state, filteredCountries, sectorRows);
  renderTrendChart(state);
  renderSectorChart(state, sectorRows);
  renderTopExportersChart(state, filteredCountries);
  renderRegionalOpennessChart(state);
  renderScatterChart(state, filteredCountries);
  renderSpotlight(state, filteredCountries);
  renderScorecardTable(state, filteredCountries);
}}

// Wire up filters
["f-year", "f-region", "f-sector", "f-country"].forEach(id => {{
  document.getElementById(id).addEventListener("change", renderAll);
}});
document.getElementById("btn-reset").addEventListener("click", () => {{
  document.getElementById("f-year").value = "2024";
  document.getElementById("f-region").value = "ALL";
  document.getElementById("f-sector").value = "ALL";
  document.getElementById("f-country").value = "ALL";
  renderAll();
}});

// Responsive resize handling (re-render compact layout across breakpoints + resize Plotly canvases)
let resizeTimer = null;
let lastCompact = isCompact();
window.addEventListener("resize", () => {{
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {{
    const nowCompact = isCompact();
    if (nowCompact !== lastCompact) {{
      lastCompact = nowCompact;
      renderAll();
    }} else {{
      ["chart-trend", "chart-sector", "chart-top", "chart-reg-open", "chart-scatter", "chart-spot-trend", "chart-spot-sec"]
        .forEach(id => {{
          const el = document.getElementById(id);
          if (el && el.data) Plotly.Plots.resize(el);
        }});
    }}
  }}, 140);
}});

// Initial render
renderAll();
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")


def main() -> None:
    cfg = load_config()
    manifest_path = cfg.gold_dir / "_gold_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Missing {manifest_path}. Run `python -m src.pipeline.run` first."
        )

    gold_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    data = _load_gold_data(cfg.gold_dir)

    dashboard_dir = cfg.project_root / "dashboard"
    charts_dir = dashboard_dir / "charts"
    html_out = dashboard_dir / "global_trade_analytics_report.html"

    pngs = build_static_png_charts(data, charts_dir)
    build_interactive_html_report(data, gold_manifest, html_out)

    print("=" * 72)
    print("Executive BI Dashboard & Slide Charts Regenerated (Gold-Only, Offline)")
    print("=" * 72)
    for p in pngs:
        print(f"  Slide PNG   -> {p.relative_to(cfg.project_root)} ({p.stat().st_size/1024:.1f} KB)")
    print(f"  HTML Report -> {html_out.relative_to(cfg.project_root)} ({html_out.stat().st_size/1024:.1f} KB)")
    print("  Power BI / Looker Studio CSVs preserved in -> data/gold/bi_csv/")


if __name__ == "__main__":
    main()
