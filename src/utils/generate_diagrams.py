"""Phase 7: Generate High-Resolution PNG & Vector SVG Diagrams for Miro & Slides.

Creates three clean, non-overlapping executive diagrams inside `miro/`:
  1. `01_end_to_end_architecture.{png,svg}` — All 12 required project elements
  2. `02_gold_star_schema_er.{png,svg}`      — Kimball Star Schema ER diagram
  3. `03_data_lineage_flow.{png,svg}`        — Row-level lineage & reconciliation
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from src.utils.config import load_config


def _box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    body: str,
    fc: str,
    ec: str,
    title_color: str = "#0F172A",
    body_color: str = "#334155",
    title_size: float = 9.0,
    body_size: float = 7.6,
    header_bar: str | None = None,
) -> None:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.015",
        facecolor=fc,
        edgecolor=ec,
        linewidth=1.5,
        zorder=3,
    )
    ax.add_patch(patch)
    if header_bar:
        hdr_h = min(0.045, h * 0.28)
        hdr = FancyBboxPatch(
            (x, y + h - hdr_h),
            w,
            hdr_h,
            boxstyle="round,pad=0.012,rounding_size=0.015",
            facecolor=header_bar,
            edgecolor=ec,
            linewidth=1.0,
            zorder=4,
        )
        ax.add_patch(hdr)
        ax.text(
            x + w / 2,
            y + h - hdr_h / 2,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color="#FFFFFF",
            zorder=5,
        )
        ax.text(
            x + w / 2,
            y + (h - hdr_h) / 2,
            body,
            ha="center",
            va="center",
            fontsize=body_size,
            color=body_color,
            linespacing=1.35,
            zorder=5,
        )
    else:
        ax.text(
            x + w / 2,
            y + h * 0.72,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color=title_color,
            zorder=5,
        )
        ax.text(
            x + w / 2,
            y + h * 0.34,
            body,
            ha="center",
            va="center",
            fontsize=body_size,
            color=body_color,
            linespacing=1.32,
            zorder=5,
        )


def _arrow(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = "#475569",
    style: str = "solid",
) -> None:
    arr = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle="-|>,head_length=6,head_width=3.5",
        linestyle=style,
        linewidth=1.5,
        color=color,
        zorder=6,
    )
    ax.add_patch(arr)


def build_architecture_diagram(out_dir: Path) -> None:
    """Diagram 1: Full 12-Component End-to-End Architecture."""
    fig, ax = plt.subplots(figsize=(15.5, 9.2), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    # Top Title & Business Problem Banner (Element 1)
    _box(
        ax,
        0.02,
        0.88,
        0.96,
        0.095,
        "1. BUSINESS PROBLEM & STAKEHOLDER DECISION  |  Global Merchandise Trade & Economic Resilience (2020–2024)",
        "Stakeholder: International Trade Policy & Supply-Chain Analyst   ·   Decision: Identify resilient export markets & concentration risks\n"
        "KPIs: Merchandise Exports/Imports (USD), YoY Growth %, SUM/SUM Trade Openness (% GDP), HS2 Export Concentration (HHI)   ·   Student: Ananya Edara (BST-CS4BD-08)",
        fc="#0F2544",
        ec="#0F2544",
        title_color="#93C5FD",
        body_color="#F8FAFC",
        title_size=10.0,
        body_size=8.2,
    )

    # Column Headers (4 Main Vertical Stages)
    stages = [
        (0.02, 0.21, "STAGE A: DATA SOURCES", "#475569"),
        (0.255, 0.22, "STAGE B: CLOUD POLYGLOT LAYER", "#1D4ED8"),
        (0.50, 0.23, "STAGE C: MEDALLION LAKEHOUSE", "#0F766E"),
        (0.755, 0.225, "STAGE D: BI, ML & SCALE-OUT", "#7C3AED"),
    ]
    for sx, sw, slabel, scol in stages:
        ax.add_patch(
            FancyBboxPatch(
                (sx, 0.165),
                sw,
                0.685,
                boxstyle="round,pad=0.008,rounding_size=0.015",
                facecolor="#FFFFFF",
                edgecolor="#CBD5E1",
                linewidth=1.2,
                zorder=1,
            )
        )
        ax.text(
            sx + sw / 2,
            0.832,
            slabel,
            ha="center",
            va="center",
            fontsize=8.6,
            fontweight="bold",
            color=scol,
            zorder=2,
        )

    # Stage A boxes (Elements 2 & 3)
    _box(
        ax,
        0.035,
        0.60,
        0.18,
        0.19,
        "2. CEPII BACI Trade CSV",
        "106,400 rows · 5.48 MB\n226 countries × 96 HS2\n2020–2024 · Thousand USD\nSHA-256: fe9c221911e9",
        fc="#F8FAFC",
        ec="#64748B",
        header_bar="#475569",
    )
    _box(
        ax,
        0.035,
        0.38,
        0.18,
        0.19,
        "3. World Bank REST API JSON",
        "World_Bank_WDI_2020_2024\n1,085 records · 217 countries\nGDP, Pop, Internet, Urban %\nSHA-256: 073708a796a8",
        fc="#F8FAFC",
        ec="#64748B",
        header_bar="#475569",
    )
    _box(
        ax,
        0.035,
        0.19,
        0.18,
        0.16,
        "Reference Lookups",
        "country_lookup_iso3 (235)\n40 name conflicts resolved\nS19 Taiwan + 96 HS2 chapters",
        fc="#F8FAFC",
        ec="#64748B",
        header_bar="#64748B",
    )

    # Stage B boxes (Elements 4 & 5)
    _box(
        ax,
        0.27,
        0.54,
        0.19,
        0.25,
        "5. Private Amazon S3 (LIVE)",
        "ananya-global-trade-portfolio-2026\nAWS Stockholm (eu-north-1)\nBlock Public Access ON · AES256\n38 files · 14.75 MB · SHA-256 OK\n• bronze/ (5) · silver/ (3)\n• quarantine/ (2) · gold/ (28)",
        fc="#EFF6FF",
        ec="#2563EB",
        header_bar="#2563EB",
    )
    _box(
        ax,
        0.27,
        0.26,
        0.19,
        0.24,
        "4. MongoDB Atlas (LIVE)",
        "AnanyaCluster · M0 Free ($0)\nAWS Frankfurt (eu-central-1)\n1,085 WDI docs · 217 economies\nUnique Index: (iso3, year)\n0 duplicates on re-run\nTLS verified via certifi",
        fc="#ECFDF5",
        ec="#059669",
        header_bar="#059669",
    )
    _box(
        ax,
        0.27,
        0.18,
        0.19,
        0.06,
        "Local Fallback Default",
        "STORAGE_MODE=local ($0 offline)",
        fc="#FEF3C7",
        ec="#D97706",
        title_size=7.8,
        body_size=7.0,
    )

    # Stage C boxes (Elements 6, 7, 8, 9)
    _box(
        ax,
        0.515,
        0.65,
        0.20,
        0.145,
        "6. Bronze (Immutable Raw)",
        "data/bronze/ · SHA-256 verified\nNever modified or overwritten\n_bronze_manifest.json audit log",
        fc="#FFF7ED",
        ec="#EA580C",
        header_bar="#C2410C",
    )
    _box(
        ax,
        0.515,
        0.43,
        0.20,
        0.195,
        "7. Silver + Quarantine",
        "8. DuckDB + ZSTD Parquet (0.72s)\nUnits ×1,000 → USD · 16 rules\nQuarantine: failed_rules[] (0)\nSoft flags: S19 ($2.47T) kept;\nWDI GDP (52) & Net (176) nulls",
        fc="#F0FDFA",
        ec="#0D9488",
        header_bar="#0D9488",
    )
    _box(
        ax,
        0.515,
        0.19,
        0.20,
        0.215,
        "9. Gold Kimball Star Schema",
        "dim_country (235) · dim_hs2 (96)\ndim_year (5) · fact_trade (106.4k)\nfact_macro (1,085) · 3 KPI Marts\nHive year=YYYY (11.67× less scan)\nReconciliation: USD 0.00 diff (USD 108.67T)",
        fc="#FEFCE8",
        ec="#CA8A04",
        header_bar="#B45309",
    )

    # Stage D boxes (Elements 10 & 11)
    _box(
        ax,
        0.77,
        0.61,
        0.195,
        0.185,
        "10. Power BI Package (3 Pages)",
        "powerbi/ (Gold CSVs + DAX)\nPage 1: Executive Overview\nPage 2: Trade Drivers & HHI\nPage 3: Data Quality & Gov.\nCustom JSON Theme + M Scripts",
        fc="#F5F3FF",
        ec="#7C3AED",
        header_bar="#6D28D9",
    )
    _box(
        ax,
        0.77,
        0.42,
        0.195,
        0.165,
        "Executive HTML Dashboard",
        "Offline Plotly.js (Zero Server)\nLive Year/Region/Sector/Country\nSUM/SUM KPIs · 7 Charts\nQA'd at 1440 / 900 / 414 px",
        fc="#EFF6FF",
        ec="#1D4ED8",
        header_bar="#1B365D",
    )
    _box(
        ax,
        0.77,
        0.20,
        0.195,
        0.195,
        "11. ML & PySpark Extensions",
        "Day 7 K-Means (k=4, 184 countries)\n4 Archetypes · PCA 66.3% var.\nMitchell et al. Model Card\nColab PySpark VERIFIED:\nBroadcastHashJoin · USD 0.00 diff",
        fc="#FDF2F8",
        ec="#BE185D",
        header_bar="#9D174D",
    )

    # Bottom Cross-Cutting Governance & Security Bar (Element 12)
    _box(
        ax,
        0.02,
        0.025,
        0.96,
        0.115,
        "12. DATA GOVERNANCE, SECURITY, TESTING & FINOPS (CROSS-CUTTING CONTROLS)",
        "Security: .env (chmod 600, gitignored) · AWS CLI Browser Profile + Python Bucket/Prefix Guardrails (IAM Policy Template Ready) · MongoDB IP Allow-List · Zero PII\n"
        "Quality & Reproducibility: 23 Automated pytest Checks · Synthetic Quarantine Proof · Anti-GDP-Duplication Test · Gebru Datasheets · ADRs 0001–0004 · $0 Free Tiers",
        fc="#1E293B",
        ec="#0F172A",
        title_color="#FDE68A",
        body_color="#E2E8F0",
        title_size=9.2,
        body_size=8.0,
    )

    # Arrows connecting stages cleanly
    _arrow(ax, 0.215, 0.69, 0.27, 0.69, "#2563EB")
    _arrow(ax, 0.215, 0.47, 0.27, 0.60, "#2563EB")
    _arrow(ax, 0.215, 0.44, 0.27, 0.41, "#059669")
    _arrow(ax, 0.215, 0.27, 0.27, 0.56, "#2563EB", style="dashed")

    _arrow(ax, 0.46, 0.69, 0.515, 0.72, "#0F766E")
    _arrow(ax, 0.46, 0.39, 0.515, 0.69, "#059669")

    _arrow(ax, 0.615, 0.65, 0.615, 0.625, "#0D9488")
    _arrow(ax, 0.615, 0.43, 0.615, 0.405, "#B45309")

    # Gold back to S3 Gold export (dashed feedback arrow)
    _arrow(ax, 0.515, 0.27, 0.46, 0.57, "#2563EB", style="dashed")

    # Gold to Stage D consumers
    _arrow(ax, 0.715, 0.32, 0.77, 0.69, "#6D28D9")
    _arrow(ax, 0.715, 0.30, 0.77, 0.50, "#1B365D")
    _arrow(ax, 0.715, 0.28, 0.77, 0.29, "#9D174D")

    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / "01_end_to_end_architecture.png", bbox_inches="tight", dpi=300)
    fig.savefig(out_dir / "01_end_to_end_architecture.svg", bbox_inches="tight")
    plt.close(fig)


def build_star_schema_diagram(out_dir: Path) -> None:
    """Diagram 2: Gold Kimball Star Schema Entity-Relationship Diagram."""
    fig, ax = plt.subplots(figsize=(14.0, 8.2), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(
        0.5,
        0.955,
        "Gold Layer — Kimball Star Schema & Pre-Aggregated KPI Marts (DuckDB ZSTD Parquet)",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#0F2544",
    )
    ax.text(
        0.5,
        0.92,
        "Zero GDP Fan-Out Design: Trade Fact (106,400 rows) & Macro Fact (1,085 rows) share Conformed Dimensions via Surrogate Keys",
        ha="center",
        va="center",
        fontsize=9.0,
        color="#475569",
    )

    # Dimensions (Top & Left/Right)
    _box(
        ax,
        0.04,
        0.56,
        0.25,
        0.29,
        "dim_country (235 rows)",
        "PK  country_sk (INT)\nNK  country_iso3 (VARCHAR)\n     standard_country_name (SCD1)\n     geographic_region\n     in_baci / in_wdi (BOOL)\n     has_name_conflict (40 fixed)\n     latest_income_tier / digital_tier\n     notes (S19 = Taiwan preserved)",
        fc="#EFF6FF",
        ec="#2563EB",
        header_bar="#2563EB",
        body_size=7.6,
    )
    _box(
        ax,
        0.375,
        0.68,
        0.25,
        0.18,
        "dim_year (5 rows)",
        "PK  year_sk (2020..2024)\n     year (INT)\n     macro_period\n     (COVID Shock / Rebound / Stab.)",
        fc="#EFF6FF",
        ec="#2563EB",
        header_bar="#1D4ED8",
        body_size=7.6,
    )
    _box(
        ax,
        0.71,
        0.62,
        0.25,
        0.23,
        "dim_product_hs2 (96 rows)",
        "PK  product_sk (INT)\nNK  hs2_product_chapter ('01'..'97')\n     hs2_description (WCO official)\n     sector_group (12 sectors)\n     (excl. reserved HS2 chapter 77)",
        fc="#EFF6FF",
        ec="#2563EB",
        header_bar="#2563EB",
        body_size=7.6,
    )

    # Fact Tables (Center)
    _box(
        ax,
        0.36,
        0.32,
        0.28,
        0.30,
        "fact_trade_country_hs2_year (106,400)",
        "Grain: 1 row / (country_sk, year_sk, product_sk)\nFK  country_sk · year_sk · product_sk\n+   export_value_usd (Additive)\n+   import_value_usd (Additive)\n+   total_trade_usd / trade_balance_usd\n+   export_flow_count / import_flow_count\n⚑   has_wdi_record · has_valid_gdp\nHive-partitioned by year (11.67× scan cut)",
        fc="#FEFCE8",
        ec="#CA8A04",
        header_bar="#B45309",
        body_size=7.5,
    )
    _box(
        ax,
        0.04,
        0.22,
        0.25,
        0.27,
        "fact_country_macro_year (1,085)",
        "Grain: 1 row / (country_sk, year_sk)\nFK  country_sk · year_sk\n~   gdp_current_usd (Semi-additive)\n~   population (Semi-additive)\n÷   gdp_per_capita_usd (Non-additive)\n÷   internet_users_pct / urban_pct\n⚑   is_gdp_missing (52) · is_net_missing (176)\n     income_tier / digital_tier (Annual)",
        fc="#F0FDFA",
        ec="#0D9488",
        header_bar="#0D9488",
        body_size=7.4,
    )

    # Pre-Aggregated Gold KPI Marts & ML Table (Right/Bottom)
    _box(
        ax,
        0.71,
        0.25,
        0.25,
        0.30,
        "Gold KPI Marts (SUM / SUM)",
        "• mart_country_year_kpis (1,130)\n   Exports, Openness %, HHI, LAG YoY %\n• mart_region_year_kpis (40)\n   True SUM(Trade)/SUM(GDP) Openness\n• mart_sector_year_kpis (60)\n   12 Sectors × 5 yrs Share & Growth\n• gold_ml_country_clusters (184)\n   4 K-Means Archetypes + 2D PCA",
        fc="#F5F3FF",
        ec="#7C3AED",
        header_bar="#6D28D9",
        body_size=7.5,
    )

    # Bottom Reconciliation Strip
    _box(
        ax,
        0.04,
        0.05,
        0.92,
        0.10,
        "Reconciliation & Additivity Rules Verified by Automated pytest (23 / 23 Checks Passing)",
        "Additive (+) sums freely  ·  Semi-Additive (~) sums across countries within 1 year only  ·  Non-Additive (÷) computed strictly as SUM / SUM\n"
        "Silver ↔ Gold Reconciliation: USD 0.0000 difference across USD 108.6734 Trillion exports  ·  Zero GDP fan-out across HS2 chapters verified.",
        fc="#1E293B",
        ec="#0F172A",
        title_color="#86EFAC",
        body_color="#E2E8F0",
        title_size=8.8,
        body_size=7.9,
    )

    # ER Relationship Arrows (1 -> N)
    _arrow(ax, 0.29, 0.64, 0.36, 0.54, "#2563EB")
    ax.text(0.325, 0.61, "1 : N", fontsize=8, fontweight="bold", color="#1D4ED8")

    _arrow(ax, 0.165, 0.56, 0.165, 0.49, "#0D9488")
    ax.text(0.18, 0.52, "1 : N", fontsize=8, fontweight="bold", color="#0F766E")

    _arrow(ax, 0.50, 0.69, 0.50, 0.62, "#1D4ED8")
    ax.text(0.515, 0.65, "1 : N", fontsize=8, fontweight="bold", color="#1D4ED8")

    _arrow(ax, 0.41, 0.69, 0.26, 0.49, "#0D9488")
    ax.text(0.305, 0.555, "1 : N", fontsize=8, fontweight="bold", color="#0F766E")

    _arrow(ax, 0.71, 0.70, 0.64, 0.55, "#2563EB")
    ax.text(0.682, 0.645, "1 : N", fontsize=8, fontweight="bold", color="#1D4ED8")

    # Facts -> Marts
    _arrow(ax, 0.64, 0.45, 0.71, 0.45, "#6D28D9", style="dashed")
    _arrow(ax, 0.29, 0.27, 0.71, 0.29, "#6D28D9", style="dashed")

    fig.savefig(out_dir / "02_gold_star_schema_er.png", bbox_inches="tight", dpi=300)
    fig.savefig(out_dir / "02_gold_star_schema_er.svg", bbox_inches="tight")
    plt.close(fig)


def build_lineage_diagram(out_dir: Path) -> None:
    """Diagram 3: End-to-End Data Lineage, Quality Gates & Row Accounting."""
    fig, ax = plt.subplots(figsize=(15.0, 6.8), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(
        0.5,
        0.945,
        "End-to-End Data Lineage, Quality Gates & Mathematical Reconciliation",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#0F2544",
    )

    cols = [
        (0.02, "1. RAW SOURCES\n(Read-Only)"),
        (0.215, "2. BRONZE\n(SHA-256 Verified)"),
        (0.41, "3. SILVER + QUARANTINE\n(16 Rules + Soft Flags)"),
        (0.625, "4. GOLD LAKEHOUSE\n(Star Schema + Marts)"),
        (0.825, "5. CONSUMERS\n(Gold-Only)"),
    ]
    for cx, title in cols:
        ax.text(cx + 0.08, 0.86, title, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1B365D")

    # Track 1: BACI Trade
    _box(ax, 0.02, 0.56, 0.16, 0.22, "CEPII BACI CSV", "106,400 rows\n5.485 MB · 9 cols\nThousand USD\n226 countries", "#FFFFFF", "#64748B", header_bar="#475569")
    _box(ax, 0.215, 0.56, 0.16, 0.22, "Bronze BACI", "baci_trade_raw.csv\n106,400 rows\nExact SHA-256 match\nS3 bronze/ archive", "#FFF7ED", "#EA580C", header_bar="#C2410C")
    _box(ax, 0.41, 0.56, 0.175, 0.22, "Silver BACI Parquet", "106,400 rows · 2.32 MB\n×1,000 → exact USD\n8 hard rules: 0 failed\nLEFT JOIN keeps S19 ($2.47T)", "#F0FDFA", "#0D9488", header_bar="#0D9488")

    # Track 2: WDI Macro
    _box(ax, 0.02, 0.27, 0.16, 0.22, "World Bank JSON", "1,085 records\n0.303 MB · 8 fields\n217 economies\nMongoDB Atlas LIVE", "#ECFDF5", "#059669", header_bar="#059669")
    _box(ax, 0.215, 0.27, 0.16, 0.22, "Bronze WDI", "world_bank_wdi_raw\n1,085 records\nUnique (iso3, year)\n0 duplicates on re-run", "#FFF7ED", "#EA580C", header_bar="#C2410C")
    _box(ax, 0.41, 0.27, 0.175, 0.22, "Silver WDI Parquet", "1,085 rows · 0 dups\n8 hard rules: 0 failed\nSoft flags: 52 GDP nulls,\n176 internet nulls kept", "#F0FDFA", "#0D9488", header_bar="#0D9488")

    # Quarantine Box (Bottom Center)
    _box(ax, 0.41, 0.025, 0.175, 0.19, "Quarantine Parquet", "0 prod failures\nfailed_rules[] schema\nSynthetic bad rows\nproven caught in pytest", "#FEF2F2", "#DC2626", header_bar="#DC2626", body_size=7.3)

    # Gold Layer
    _box(ax, 0.625, 0.52, 0.165, 0.26, "Gold Star Schema", "3 Conformed Dims\nfact_trade (106,400)\nfact_macro (1,085)\nHive year=2020..2024\n11.67× scan reduction", "#FEFCE8", "#CA8A04", header_bar="#B45309")
    _box(ax, 0.625, 0.22, 0.165, 0.25, "Gold KPI Marts", "mart_country_year (1,130)\nmart_region_year (40)\nmart_sector_year (60)\nReconciles $0.00 diff\nExported to S3 gold/", "#FEFCE8", "#CA8A04", header_bar="#B45309")

    # Consumers
    _box(ax, 0.825, 0.60, 0.155, 0.18, "Power BI (3 Pages)", "bi_csv/ + DAX SUM/SUM\nExecutive · Drivers · DQ", "#F5F3FF", "#7C3AED", header_bar="#6D28D9")
    _box(ax, 0.825, 0.38, 0.155, 0.18, "Executive HTML", "Offline Plotly.js\nLive Filters · 7 Charts", "#EFF6FF", "#2563EB", header_bar="#1B365D")
    _box(ax, 0.825, 0.16, 0.155, 0.18, "Day 7 ML & Docs", "K-Means (184 countries)\nModel Card · Quality Rpt", "#FDF2F8", "#BE185D", header_bar="#9D174D")

    # Lineage arrows
    _arrow(ax, 0.18, 0.67, 0.215, 0.67, "#475569")
    _arrow(ax, 0.375, 0.67, 0.41, 0.67, "#0D9488")
    _arrow(ax, 0.18, 0.38, 0.215, 0.38, "#059669")
    _arrow(ax, 0.375, 0.38, 0.41, 0.38, "#0D9488")
    _arrow(ax, 0.495, 0.27, 0.495, 0.21, "#DC2626", style="dashed")
    _arrow(ax, 0.585, 0.67, 0.625, 0.65, "#B45309")
    _arrow(ax, 0.585, 0.38, 0.625, 0.57, "#B45309")
    _arrow(ax, 0.707, 0.52, 0.707, 0.47, "#B45309")
    _arrow(ax, 0.79, 0.65, 0.825, 0.69, "#6D28D9")
    _arrow(ax, 0.79, 0.36, 0.825, 0.47, "#1B365D")
    _arrow(ax, 0.79, 0.30, 0.825, 0.25, "#9D174D")

    fig.savefig(out_dir / "03_data_lineage_flow.png", bbox_inches="tight", dpi=300)
    fig.savefig(out_dir / "03_data_lineage_flow.svg", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    cfg = load_config()
    miro_dir = cfg.project_root / "miro"
    build_architecture_diagram(miro_dir)
    build_star_schema_diagram(miro_dir)
    build_lineage_diagram(miro_dir)
    print(f"Generated 3 Miro PNG + SVG diagram pairs inside {miro_dir}")


if __name__ == "__main__":
    main()
