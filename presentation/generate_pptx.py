"""Phase 10: Build Editable 10-Slide Executive PowerPoint Deck (.pptx) with Speaker Notes.

Creates `presentation/Ananya_Edara_Global_Trade_Presentation.pptx` (16:9 widescreen)
embedding verified PNG charts, Miro architecture/ER/lineage diagrams, dashboard
screenshots, real reconciled numbers, and 10–15 minute speaker notes.
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from src.utils.config import load_config

NAVY = RGBColor(0x0F, 0x25, 0x44)
NAVY_MID = RGBColor(0x1B, 0x36, 0x5D)
TEAL = RGBColor(0x0D, 0x94, 0x88)
BLUE = RGBColor(0x25, 0x63, 0xEB)
AMBER = RGBColor(0xD9, 0x77, 0x06)
INK = RGBColor(0x0F, 0x17, 0x2A)
MUTED = RGBColor(0x47, 0x55, 0x69)
LIGHT_BG = RGBColor(0xF4, 0xF6, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)


def _set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, title: str, subtitle: str, slide_num: int) -> None:
    _set_bg(slide, LIGHT_BG)
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.24), Inches(11.6), Inches(0.52))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Calibri"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = NAVY

    sb = slide.shapes.add_textbox(Inches(0.55), Inches(0.72), Inches(12.2), Inches(0.35))
    stf = sb.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sp.text = subtitle
    sp.font.name = "Calibri"
    sp.font.size = Pt(12.5)
    sp.font.color.rgb = MUTED

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.5), Inches(0.28))
    fp = ft.text_frame.paragraphs[0]
    fp.text = "Ananya Edara  ·  BST-CS4BD-08 Big Data & Business Intelligence  ·  SRH University"
    fp.font.name = "Calibri"
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = MUTED

    num_box = slide.shapes.add_textbox(Inches(12.0), Inches(7.12), Inches(0.8), Inches(0.28))
    np_ = num_box.text_frame.paragraphs[0]
    np_.text = f"{slide_num} / 10"
    np_.alignment = PP_ALIGN.RIGHT
    np_.font.name = "Calibri"
    np_.font.size = Pt(9.5)
    np_.font.bold = True
    np_.font.color.rgb = NAVY_MID


def _add_card(slide, x: float, y: float, w: float, h: float, title: str, bullets: list[str], accent: RGBColor = TEAL) -> None:
    rect = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    rect.fill.solid()
    rect.fill.fore_color.rgb = WHITE
    rect.line.color.rgb = BORDER
    rect.line.width = Pt(1)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.06))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.16), Inches(y + 0.14), Inches(w - 0.32), Inches(h - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = "Calibri"
    p0.font.size = Pt(14)
    p0.font.bold = True
    p0.font.color.rgb = NAVY
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"•  {b}"
        p.font.name = "Calibri"
        p.font.size = Pt(11.5)
        p.font.color.rgb = INK
        p.space_after = Pt(4)


def _add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text.strip()


def _fit_picture(slide, img_path: Path, x: float, y: float, max_w: float, max_h: float) -> None:
    """Insert PNG scaled cleanly within (max_w, max_h) preserving exact aspect ratio."""
    from PIL import Image

    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    left = x + (max_w - w) / 2
    top = y + (max_h - h) / 2
    slide.shapes.add_picture(str(img_path), Inches(left), Inches(top), width=Inches(w), height=Inches(h))


def main() -> Path:
    cfg = load_config()
    root = cfg.project_root
    charts = root / "dashboard" / "charts"
    miro = root / "miro"
    shots = root / "docs" / "screenshots"

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # SLIDE 1 — Title & Student Details
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, NAVY)

    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.45), Inches(1.2), Inches(0.08))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.75), Inches(11.6), Inches(2.4))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Global Merchandise Trade &\nEconomic Resilience (2020–2024)"
    p.font.name = "Calibri"
    p.font.size = Pt(42)
    p.font.bold = True
    p.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.text = "End-to-End Cloud, Medallion Lakehouse, Executive BI & ML Portfolio Project"
    p2.font.name = "Calibri"
    p2.font.size = Pt(18)
    p2.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)
    p2.space_before = Pt(14)

    meta = s1.shapes.add_textbox(Inches(0.8), Inches(4.85), Inches(11.5), Inches(1.6))
    mtf = meta.text_frame
    mtf.word_wrap = True
    for line, bold in [
        ("Student: Ananya Edara (Individual Portfolio Submission)", True),
        ("Module: BST-CS4BD-08 — Big Data & Business Intelligence  ·  SRH University", False),
        ("Professor: Bharadwaj Pulipati   ·   Stack: MongoDB Atlas · Amazon S3 (eu-north-1) · DuckDB · Parquet · Power BI · Plotly · PySpark", False),
    ]:
        mp = mtf.add_paragraph()
        mp.text = line
        mp.font.name = "Calibri"
        mp.font.size = Pt(14 if bold else 12.5)
        mp.font.bold = bold
        mp.font.color.rgb = WHITE if bold else RGBColor(0xCB, 0xD5, 0xE1)
        mp.space_after = Pt(6)

    _add_notes(
        s1,
        """SLIDE 1 SPEAKER NOTES (~45 seconds)
Good morning/afternoon everyone. I am Ananya Edara, presenting my individual portfolio project for BST-CS4BD-08: Global Merchandise Trade and Economic Resilience from 2020 to 2024.
Today I will walk you through the stakeholder decision, the real data-integration traps we uncovered, our cloud-ready MongoDB Atlas and Amazon S3 plus DuckDB Medallion architecture, our exact quality reconciliation, key executive insights from our interactive dashboard, our Day 7 machine learning archetypes, and governance lessons learned.""",
    )

    # ------------------------------------------------------------------
    # SLIDE 2 — Business Problem & Stakeholder Decision
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    _add_header(
        s2,
        "Business Problem & Stakeholder Decision",
        "Turning raw customs and macroeconomic feeds into trustworthy supply-chain resilience metrics",
        2,
    )
    _add_card(
        s2,
        0.55,
        1.25,
        12.23,
        1.45,
        "Core Business Question (Day 4 Template)",
        [
            "\"To help an international trade policy and supply-chain analyst identify resilient export markets and single-sector concentration risks, we measure merchandise exports & imports (USD), YoY growth (%), true SUM/SUM trade openness (% of GDP), and HS2 Export HHI by country, region, digital tier, and product sector across 2020–2024, using CEPII BACI and World Bank WDI.\""
        ],
        accent=NAVY,
    )
    _add_card(
        s2,
        0.55,
        2.95,
        5.95,
        3.9,
        "Why Ad-Hoc Spreadsheets Fail Stakeholders",
        [
            "40 country-name conflicts between UN/CEPII and World Bank break Excel VLOOKUPs.",
            "Unit mismatch (BACI thousand USD vs. WDI current USD) creates 1,000× ratio errors if missed.",
            "Naive INNER JOIN silently drops Taiwan (S19) — erasing $2.47 Trillion of exports!",
            "Averaging country Trade Openness percentages (AVG) gives micro-states the same weight as China or Germany.",
            "Joining GDP onto 96 product chapters duplicates national GDP up to 96× (fan-out trap).",
        ],
        accent=AMBER,
    )
    _add_card(
        s2,
        6.83,
        2.95,
        5.95,
        3.9,
        "Three Macroeconomic Regimes (2020–2024)",
        [
            "2020 — COVID-19 Trade Shock: Global merchandise exports fell to $17.16T baseline.",
            "2021–2022 — Rebound & Energy Surge: Exports jumped +41% to a $24.18T peak as Energy & Fuels spiked.",
            "2023–2024 — Post-Peak Stabilization: World trade stabilized at $22.86T (-0.3% YoY in 2024).",
            "Decision Value: Distinguish diversified digital industrial hubs (HHI < 0.15) from commodity-concentrated markets (HHI > 0.25).",
        ],
        accent=TEAL,
    )
    _add_notes(
        s2,
        """SLIDE 2 SPEAKER NOTES (~1 minute 15 seconds)
Our stakeholder is an international trade policy and supply-chain analyst who needs to spot resilient, diversified export markets and avoid single-sector concentration risk.
Why can't they just download two CSVs into Excel? Our Phase 1 profiling exposed five classic real-world failure modes: 40 country-name conflicts, a 1,000x unit mismatch, a $2.47 trillion silent drop of Taiwan (code S19) under an INNER JOIN, biased averages of percentages, and GDP duplication across 96 product chapters.
Our data spans three distinct global regimes: the 2020 COVID shock at $17.16T, the 2022 peak at $24.18T, and 2024 stabilization at $22.86T.""",
    )

    # ------------------------------------------------------------------
    # SLIDE 3 — Data Sources & Integration Challenges
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    _add_header(
        s3,
        "Data Sources, Profiling & Real Integration Traps Caught",
        "Two heterogeneous open datasets profiled read-only before committing (Day 4 C6.1 & C6.3)",
        3,
    )
    _add_card(
        s3,
        0.55,
        1.25,
        5.95,
        2.65,
        "Source A: CEPII BACI Trade CSV (S3 Bronze)",
        [
            "106,400 rows · 5.485 MB · 9 columns · 2020–2024.",
            "Grain: 1 row per (country_iso3, year, hs2_product_chapter).",
            "226 reporting entities × 96 WCO HS2 chapters (excl. reserved 77).",
            "0 nulls, 0 duplicates, 0 negatives; reported in thousand USD.",
            "Real bug caught: DuckDB auto-sniffer broke on line 41,425 (\"China, Hong Kong SAR\") → fixed via explicit quote='\"' & VARCHAR HS2.",
        ],
        accent=BLUE,
    )
    _add_card(
        s3,
        6.83,
        1.25,
        5.95,
        2.65,
        "Source B: World Bank WDI JSON (MongoDB Atlas LIVE)",
        [
            "1,085 JSON records · 0.303 MB · 8 fields · CC-BY-4.0.",
            "Grain: 1 record per (country_iso3, year) across 217 economies.",
            "Indicators: GDP, GDP/capita, population, internet %, urban %.",
            "Real missingness: 52 GDP nulls (4.79%) & 176 internet nulls (16.22%) — preserved as soft flags, never silently imputed.",
        ],
        accent=TEAL,
    )
    _add_card(
        s3,
        0.55,
        4.15,
        12.23,
        2.7,
        "Key-Coverage Findings & Engineering Solutions (ADRs 0002 & 0003)",
        [
            "Country key coverage: 208 / 226 BACI entities match WDI (92.04% keys · 93.01% rows · 89.18% rows with non-null GDP).",
            "Critical Catch — S19 Taiwan: Absent from World Bank WDI, yet represents $2,466.04B ($2.47T) in 5-year exports! Preserved via LEFT JOIN.",
            "40 Name Conflicts: Resolved by generating a conformed 235-row country_lookup_iso3.csv + 96-row hs2_product_lookup.csv.",
            "Why Aggregated HS2 BACI? Retains 100% of national totals & sector HHI accuracy at 5.5 MB instead of 100M+ raw bilateral HS6 rows.",
        ],
        accent=AMBER,
    )
    _add_notes(
        s3,
        """SLIDE 3 SPEAKER NOTES (~1 minute 30 seconds)
We integrated two heterogeneous public datasets: CEPII BACI merchandise trade in CSV (106,400 rows) and World Bank WDI macroeconomic indicators from the World Bank REST API in JSON (1,085 records).
Profiling early saved the project: first, we caught a real CSV schema-inference crash on line 41,425 where \"China, Hong Kong SAR\" had an embedded comma past DuckDB's 20,480-row sniff window. Second, we measured join coverage at 92.04% and discovered that code S19 — Taiwan — accounts for $2.47 trillion in 5-year exports and is absent from World Bank WDI. That proved we must use a LEFT JOIN and preserve S19 transparently.""",
    )

    # ------------------------------------------------------------------
    # SLIDE 4 — Cloud & Medallion Architecture
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    _add_header(
        s4,
        "Cloud Polyglot & Medallion Lakehouse Architecture",
        "Mandatory MongoDB Atlas (LIVE) + Private Amazon S3 (LIVE eu-north-1) + DuckDB + Verified Colab PySpark",
        4,
    )
    _fit_picture(s4, miro / "01_end_to_end_architecture.png", 0.45, 1.12, 12.43, 5.88)
    _add_notes(
        s4,
        """SLIDE 4 SPEAKER NOTES (~1 minute 30 seconds)
Our architecture directly matches page 9 of the project guide: MongoDB Atlas plus an AWS S3 bucket feeding a Medallion lakehouse, published as three architecture diagrams on our Miro board.
World Bank JSON lives in our live MongoDB Atlas M0 Free cluster in AWS Frankfurt (eu-central-1) — 1,085 documents verified read-only with a unique compound index on (country_iso3, year) and zero duplicates on re-run.
Private Amazon S3 in AWS Stockholm (eu-north-1, bucket ananya-global-trade-portfolio-2026, Block Public Access ON, AES-256 encryption) stores 38 verified project objects (14.75 MB) across bronze/, silver/, quarantine/, and gold/ with 8/8 round-trip SHA-256 checks passed. Note on IAM honesty: the live sync used temporary browser-based login (AccountFullAccessRole) with Python bucket and prefix guardrails, while our target S3-only IAM policy is prepared in docs/iam_least_privilege_policy.json.
For compute, we follow Day 4 section 6.4 — choose tools by data size, not by fashion: DuckDB processes our 5.8 MB dataset end-to-end in under 1 second locally at $0, and we also verified our Google Colab PySpark mirror end-to-end (106,400 BACI rows, 1,085 WDI rows, BroadcastHashJoin confirmed, $0.00 Silver-Gold difference).""",
    )

    # ------------------------------------------------------------------
    # SLIDE 5 — Data Engineering, Quality Validation & Lineage
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    _add_header(
        s5,
        "Data Engineering, Quality Gates & Mathematical Reconciliation",
        "16 explicit validation rules, Quarantine isolation, soft null flags, and $0.00 Silver ↔ Gold diff",
        5,
    )
    _fit_picture(s5, miro / "03_data_lineage_flow.png", 0.45, 1.15, 12.43, 4.35)
    _add_card(
        s5,
        0.55,
        5.62,
        12.23,
        1.38,
        "Automated Verification Proof (23 / 23 pytest Checks Passing)",
        [
            "Live Amazon S3 (eu-north-1): 38 files (14.75 MB) verified AES256 + 8/8 round-trip SHA-256 checks  ·  Synthetic Quarantine catches invalid rows.",
            "Live MongoDB Atlas (eu-central-1): 1,085 docs, 217 economies, 100% null parity, unique index active  ·  Anti-GDP-duplication test locks 2024 GDP at $110.5T.",
        ],
        accent=TEAL,
    )
    _add_notes(
        s5,
        """SLIDE 5 SPEAKER NOTES (~1 minute 15 seconds)
Here is our end-to-end data lineage. Original files stay untouched and byte-verified by SHA-256 into Bronze.
In Silver, 16 hard validity and referential rules check every row; failing rows route to Quarantine with an array of failed rule names. Because our real datasets had 0 hard failures, we wrote a negative-path pytest test injecting fake bad rows to prove Quarantine catches them reliably.
Soft completeness gaps — 52 WDI GDP nulls, 176 internet nulls, and S19 Taiwan — are flagged rather than dropped. Every Gold fact table and mart reconciles mathematically to Silver with $0.00 difference across $108.67 trillion in 5-year exports.""",
    )

    # ------------------------------------------------------------------
    # SLIDE 6 — Gold Star Schema & KPI Definitions
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    _add_header(
        s6,
        "Gold Kimball Star Schema & Semantic KPI Layer",
        "Conformed dimensions, separate fact grains preventing GDP fan-out, and strict SUM / SUM ratios",
        6,
    )
    _fit_picture(s6, miro / "02_gold_star_schema_er.png", 0.45, 1.12, 12.43, 5.88)
    _add_notes(
        s6,
        """SLIDE 6 SPEAKER NOTES (~1 minute 15 seconds)
Our Gold layer follows Kimball's four-step dimensional design. Crucially, we separate the trade fact table (grain: country x year x HS2 chapter, 106,400 rows) from the macro fact table (grain: country x year, 1,085 rows) sharing conformed dimensions dim_country, dim_year, and dim_product_hs2. This prevents GDP from fanning out 96 times across product chapters.
All non-additive KPIs — especially Trade Openness (% of GDP) — are computed strictly as SUM(trade for GDP-eligible countries) divided by SUM(GDP), never AVG of ratios.
Finally, storing Gold as ZSTD Parquet cut size 2.37x vs. CSV, and Hive-partitioning by year cut single-year query scans by 11.67x.""",
    )

    # ------------------------------------------------------------------
    # SLIDE 7 — Executive Dashboard & Global Trade Findings
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    _add_header(
        s7,
        "Executive BI Dashboard & Global Merchandise Trade Trajectory",
        "Gold-only offline interactive HTML dashboard + 3-page Power BI Desktop implementation package",
        7,
    )
    _fit_picture(s7, charts / "01_global_trade_trend_2020_2024.png", 0.45, 1.2, 6.25, 4.15)
    _fit_picture(s7, shots / "dashboard_desktop_overview.png", 6.85, 1.2, 6.0, 4.15)
    _add_card(
        s7,
        0.55,
        5.52,
        12.23,
        1.48,
        "Executive Highlights (Verified from Gold Marts)",
        [
            "Global exports surged +41% from $17.16T (2020) to $24.18T (2022) before stabilizing at $22.86T (-0.3% YoY in 2024); 5-year cumulative exports = $108.67T.",
            "2024 Global SUM/SUM Trade Openness = 40.5% across $110.5T GDP (195 economies with valid GDP); S19 Taiwan contributed $531.3B in 2024 exports.",
            "Live BI & Alternative Enterprise Layer: GitHub Pages Interactive Dashboard verified (1440px/414px) + 3 live Tableau Cloud dashboards verified ($108.67T, $0.00 diff); 3-page Power BI package ready in powerbi/.",
        ],
        accent=NAVY,
    )
    _add_notes(
        s7,
        """SLIDE 7 SPEAKER NOTES (~1 minute 15 seconds)
On the left is the 5-year global merchandise export trajectory from Gold: surging 41% from the 2020 COVID trough to a $24.18 trillion peak in 2022, then stabilizing at $22.86 trillion in 2024.
On the right is a screenshot of our upgraded offline interactive executive HTML dashboard — visually verified across desktop, tablet, and mobile viewports with live Year, Region, Sector, and Country filters and a visible trust bar showing our $0.00 reconciliation badge.
Because I am on macOS where Power BI Desktop does not run natively — and our university blocks Microsoft Fabric self-service registration — final .pbix assembly remains pending Windows access. I prepared the complete 3-page Power BI implementation package (Gold CSVs, custom JSON theme, DAX measures, and Power Query M scripts) ready to assemble on Windows.""",
    )

    # ------------------------------------------------------------------
    # SLIDE 8 — Country, Regional & Sector Analysis
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    _add_header(
        s8,
        "Regional Openness, Sector Drivers & Product Concentration Risk",
        "Europe leads openness (57.8%), Machinery & Electronics leads share (27.0%), Energy surged +93%",
        8,
    )
    _fit_picture(s8, charts / "02_regional_trade_openness_2024.png", 0.45, 1.15, 6.2, 2.85)
    _fit_picture(s8, charts / "03_sector_mix_and_growth.png", 6.75, 1.15, 6.15, 2.85)
    _fit_picture(s8, charts / "04_export_diversification_vs_digital.png", 2.0, 4.10, 9.3, 2.95)
    _add_notes(
        s8,
        """SLIDE 8 SPEAKER NOTES (~1 minute 30 seconds)
Digging into the drivers: first, Europe and Central Asia leads both 2024 export volume ($8.32T) and SUM/SUM trade openness (57.8% of GDP), closely matched in volume by East Asia and Pacific ($8.20T, 44.6%), while North America is far more domestically oriented (19.3% openness).
Second, Machinery and Electronics dominates world trade at 27.0% share ($6.17T), while Energy and Fuels posted the fastest 2020-to-2024 surge at +93% ($3.02T).
Third, our HHI versus Internet Penetration scatter plot reveals a clear structural divide: high-volume digital hubs like China (0.129), Germany (0.085), USA (0.082), Japan (0.127), and South Korea (0.150) keep concentration risk well below 0.15, whereas hydrocarbon exporters like Saudi Arabia, Norway, and the UAE cluster above 0.35.""",
    )

    # ------------------------------------------------------------------
    # SLIDE 9 — Machine Learning, Governance & Limitations
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    _add_header(
        s9,
        "Day 7 ML Trade Archetypes, Governance & Honest Limitations",
        "K-Means clustering (k=4, 184 economies) on Gold features + Mitchell Model Card + DPIA-lite",
        9,
    )
    _fit_picture(s9, charts / "05_ml_country_trade_clusters.png", 0.45, 1.15, 12.43, 3.85)
    _add_card(
        s9,
        0.55,
        5.12,
        5.95,
        1.88,
        "4 Discovered Trade Archetypes (PCA = 66.3% var.)",
        [
            "Diversified Digital & Industrial Hubs (57): $182.4B med. exports, HHI 0.11, 92% net.",
            "Connected Mid-Size Economies (59): $10.7B med., HHI 0.12, 75% net (India, Brazil).",
            "Emerging & Developing (41) & Commodity/Niche (27): Elevated HHI 0.31–0.37.",
        ],
        accent=BLUE,
    )
    _add_card(
        s9,
        6.83,
        5.12,
        5.95,
        1.88,
        "Governance, Ethics & Scope Caveats",
        [
            "Zero GDPR PII (national aggregates only); DPIA-lite addresses omission & lag bias.",
            "42 territories missing WDI GDP/internet excluded transparently from ML (never imputed).",
            "Merchandise goods only (excludes services trade); Colab PySpark parity verified ($0.00 diff, BroadcastHashJoin).",
        ],
        accent=AMBER,
    )
    _add_notes(
        s9,
        """SLIDE 9 SPEAKER NOTES (~1 minute 15 seconds)
For our Day 7 ML extension, we engineered 6 standardized features directly in Gold SQL and trained K-Means (k=4) on a single machine across 184 economies with complete macro data. While k=3 maximized raw Silhouette at 0.327, k=4 gave much stronger stakeholder interpretability by separating 27 small commodity/niche exporters (median HHI 0.37) from 41 lower-digital developing markets (median internet 30%).
From a governance perspective, there is zero personal data under GDPR, yet our DPIA-lite and Model Card honestly disclose two key caveats: 42 territories (including S19 Taiwan) are excluded from ML rather than imputed, and CEPII BACI covers physical goods only, excluding trade in services. On the scale-out side, we successfully executed our Google Colab PySpark mirror notebook and confirmed BroadcastHashJoin plus exact parity with DuckDB: 106,400 BACI rows, 1,085 WDI rows, 0 quarantined records, $108.6734T five-year exports, $0.00 Silver-to-Gold diff, and $2,466.04B Taiwan exports preserved.""",
    )

    # ------------------------------------------------------------------
    # SLIDE 10 — Recommendations & Conclusion
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    _add_header(
        s10,
        "Strategic Recommendations & Key Takeaways",
        "Actionable guidance for supply-chain analysts + summary of verified engineering excellence",
        10,
    )
    _add_card(
        s10,
        0.55,
        1.30,
        5.95,
        4.15,
        "Recommendations for Trade & Supply-Chain Analysts",
        [
            "1. Anchor Multi-Sector Sourcing in Diversified Digital Hubs: Prioritize Cluster 1 & 2 economies (HHI < 0.15, Internet > 75%) like Germany, China, USA, Japan, South Korea, India, and Vietnam for shock resilience.",
            "2. Hedge Commodity-Concentrated Exposure: Monitor suppliers with HHI > 0.25 and Energy & Fuels volatility (+93% since 2020) with dual-sourcing contingencies.",
            "3. Track Taiwan (S19) Explicitly in Electronics: Never rely solely on World Bank WDI joins for semiconductor supply chains — preserve S19 ($531B in 2024) via conformed ISO-3 lookups.",
            "4. Enforce SUM/SUM Ratios in Executive Reporting: Prevent regional distortion by aggregating numerators and denominators independently.",
        ],
        accent=TEAL,
    )
    _add_card(
        s10,
        6.83,
        1.30,
        5.95,
        4.15,
        "Engineering Takeaways & Verified Outcomes",
        [
            "Right-Sized Architecture: DuckDB + ZSTD Parquet (<1s, $0) + Live MongoDB Atlas (1,085 docs) + Live Private S3 eu-north-1 (38 files, 14.75 MB, AES256).",
            "Dual-Engine Parity & Tests: Exact $0.00 Silver ↔ Gold reconciliation ($108.6734T) verified in BOTH DuckDB & Google Colab PySpark (BroadcastHashJoin); 23/23 pytest pass.",
            "Portfolio Deliverables: Live GitHub Pages Dashboard, 3 Verified Tableau Cloud Dashboards, Miro Board (Guest View Verified), 3-Page Power BI Package, Model Card & Governance Pack.",
            "Transparent Pending Items: Power BI .pbix assembly (requires Windows; Fabric self-service blocked) & 1-click Chrome save of Tableau .twbx before trial expires.",
        ],
        accent=NAVY,
    )
    banner = s10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(5.72), Inches(12.23), Inches(1.12))
    banner.fill.solid()
    banner.fill.fore_color.rgb = NAVY
    banner.line.fill.background()
    btf = banner.text_frame
    btf.word_wrap = True
    bp = btf.paragraphs[0]
    bp.text = "Thank You!  —  Questions & Live Demo (Interactive HTML Dashboard · MongoDB Atlas Data Explorer · pytest Suite)"
    bp.alignment = PP_ALIGN.CENTER
    bp.font.name = "Calibri"
    bp.font.size = Pt(16)
    bp.font.bold = True
    bp.font.color.rgb = WHITE

    _add_notes(
        s10,
        """SLIDE 10 SPEAKER NOTES (~1 minute)
To wrap up with our Resolution: we give trade analysts three concrete actions — anchor diversified sourcing in low-HHI digital hubs, hedge commodity-concentrated exposures above 0.25 HHI, and always track Taiwan (S19) explicitly in electronics supply chains.
From a Big Data Engineering standpoint, the biggest lesson is that disciplined data quality, explicit schema handling, honest soft-flagging, SUM-over-SUM semantic metrics, and automated testing deliver far more business value than spinning up expensive cloud clusters on a 5.8 MB dataset.
Thank you — I am ready for your questions and can demo our interactive dashboard, MongoDB Atlas collection, or automated pytest suite live!""",
    )

    out_path = root / "presentation" / "Ananya_Edara_Global_Trade_Presentation.pptx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    print(f"Generated 10-slide editable PowerPoint presentation -> {out_path} ({out_path.stat().st_size/1024:.1f} KB)")
    return out_path


if __name__ == "__main__":
    main()
