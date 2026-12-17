"""Phase 2A: Build Standardized Reference Lookup Tables (No Fact Merging).

Creates two clean lookup tables inside `data/reference/`:
1. `country_lookup_iso3.csv` — harmonizes all 235 ISO-3 codes across BACI & WDI,
   resolves the 40 country-name conflicts, tags geographic regions, and labels
   special codes like `S19` (Taiwan / Other Asia, nes). Ready for Private Amazon S3 Bronze.
2. `hs2_product_lookup.csv` — official WCO Harmonized System (HS) 2-digit chapter
   descriptions and high-level sector groupings for all 96 chapters in BACI.

Original raw datasets remain strictly read-only and are NOT merged here.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from src.utils.config import load_config

# Official World Bank / UN geographic region classification for all 235 ISO-3 codes
ISO3_TO_REGION: dict[str, str] = {
    # North America
    "BMU": "North America", "CAN": "North America", "SPM": "North America", "USA": "North America",
    # Europe & Central Asia
    "ALB": "Europe & Central Asia", "AND": "Europe & Central Asia", "ARM": "Europe & Central Asia",
    "AUT": "Europe & Central Asia", "AZE": "Europe & Central Asia", "BEL": "Europe & Central Asia",
    "BGR": "Europe & Central Asia", "BIH": "Europe & Central Asia", "BLR": "Europe & Central Asia",
    "CHE": "Europe & Central Asia", "CHI": "Europe & Central Asia", "CYP": "Europe & Central Asia",
    "CZE": "Europe & Central Asia", "DEU": "Europe & Central Asia", "DNK": "Europe & Central Asia",
    "ESP": "Europe & Central Asia", "EST": "Europe & Central Asia", "FIN": "Europe & Central Asia",
    "FRA": "Europe & Central Asia", "FRO": "Europe & Central Asia", "GBR": "Europe & Central Asia",
    "GEO": "Europe & Central Asia", "GIB": "Europe & Central Asia", "GRC": "Europe & Central Asia",
    "GRL": "Europe & Central Asia", "HRV": "Europe & Central Asia", "HUN": "Europe & Central Asia",
    "IMN": "Europe & Central Asia", "IRL": "Europe & Central Asia", "ISL": "Europe & Central Asia",
    "ITA": "Europe & Central Asia", "KAZ": "Europe & Central Asia", "KGZ": "Europe & Central Asia",
    "LIE": "Europe & Central Asia", "LTU": "Europe & Central Asia", "LUX": "Europe & Central Asia",
    "LVA": "Europe & Central Asia", "MCO": "Europe & Central Asia", "MDA": "Europe & Central Asia",
    "MKD": "Europe & Central Asia", "MNE": "Europe & Central Asia", "NLD": "Europe & Central Asia",
    "NOR": "Europe & Central Asia", "POL": "Europe & Central Asia", "PRT": "Europe & Central Asia",
    "ROU": "Europe & Central Asia", "RUS": "Europe & Central Asia", "SMR": "Europe & Central Asia",
    "SRB": "Europe & Central Asia", "SVK": "Europe & Central Asia", "SVN": "Europe & Central Asia",
    "SWE": "Europe & Central Asia", "TJK": "Europe & Central Asia", "TKM": "Europe & Central Asia",
    "TUR": "Europe & Central Asia", "UKR": "Europe & Central Asia", "UZB": "Europe & Central Asia",
    "XKX": "Europe & Central Asia",
    # East Asia & Pacific
    "ASM": "East Asia & Pacific", "AUS": "East Asia & Pacific", "BRN": "East Asia & Pacific",
    "CCK": "East Asia & Pacific", "CHN": "East Asia & Pacific", "COK": "East Asia & Pacific",
    "CXR": "East Asia & Pacific", "FJI": "East Asia & Pacific", "FSM": "East Asia & Pacific",
    "GUM": "East Asia & Pacific", "HKG": "East Asia & Pacific", "IDN": "East Asia & Pacific",
    "JPN": "East Asia & Pacific", "KHM": "East Asia & Pacific", "KIR": "East Asia & Pacific",
    "KOR": "East Asia & Pacific", "LAO": "East Asia & Pacific", "MAC": "East Asia & Pacific",
    "MHL": "East Asia & Pacific", "MMR": "East Asia & Pacific", "MNG": "East Asia & Pacific",
    "MNP": "East Asia & Pacific", "MYS": "East Asia & Pacific", "NCL": "East Asia & Pacific",
    "NFK": "East Asia & Pacific", "NIU": "East Asia & Pacific", "NRU": "East Asia & Pacific",
    "NZL": "East Asia & Pacific", "PCN": "East Asia & Pacific", "PHL": "East Asia & Pacific",
    "PLW": "East Asia & Pacific", "PNG": "East Asia & Pacific", "PRK": "East Asia & Pacific",
    "PYF": "East Asia & Pacific", "S19": "East Asia & Pacific", "SGP": "East Asia & Pacific",
    "SLB": "East Asia & Pacific", "THA": "East Asia & Pacific", "TKL": "East Asia & Pacific",
    "TLS": "East Asia & Pacific", "TON": "East Asia & Pacific", "TUV": "East Asia & Pacific",
    "VNM": "East Asia & Pacific", "VUT": "East Asia & Pacific", "WLF": "East Asia & Pacific",
    "WSM": "East Asia & Pacific",
    # South Asia
    "AFG": "South Asia", "BGD": "South Asia", "BTN": "South Asia", "IND": "South Asia",
    "LKA": "South Asia", "MDV": "South Asia", "NPL": "South Asia", "PAK": "South Asia",
    # Middle East & North Africa
    "ARE": "Middle East & North Africa", "BHR": "Middle East & North Africa",
    "DJI": "Middle East & North Africa", "DZA": "Middle East & North Africa",
    "EGY": "Middle East & North Africa", "IRN": "Middle East & North Africa",
    "IRQ": "Middle East & North Africa", "ISR": "Middle East & North Africa",
    "JOR": "Middle East & North Africa", "KWT": "Middle East & North Africa",
    "LBN": "Middle East & North Africa", "LBY": "Middle East & North Africa",
    "MAR": "Middle East & North Africa", "MLT": "Middle East & North Africa",
    "OMN": "Middle East & North Africa", "PSE": "Middle East & North Africa",
    "QAT": "Middle East & North Africa", "SAU": "Middle East & North Africa",
    "SYR": "Middle East & North Africa", "TUN": "Middle East & North Africa",
    "YEM": "Middle East & North Africa",
    # Latin America & Caribbean
    "ABW": "Latin America & Caribbean", "AIA": "Latin America & Caribbean",
    "ARG": "Latin America & Caribbean", "ATG": "Latin America & Caribbean",
    "BES": "Latin America & Caribbean", "BHS": "Latin America & Caribbean",
    "BLM": "Latin America & Caribbean", "BLZ": "Latin America & Caribbean",
    "BOL": "Latin America & Caribbean", "BRA": "Latin America & Caribbean",
    "BRB": "Latin America & Caribbean", "CHL": "Latin America & Caribbean",
    "COL": "Latin America & Caribbean", "CRI": "Latin America & Caribbean",
    "CUB": "Latin America & Caribbean", "CUW": "Latin America & Caribbean",
    "CYM": "Latin America & Caribbean", "DMA": "Latin America & Caribbean",
    "DOM": "Latin America & Caribbean", "ECU": "Latin America & Caribbean",
    "FLK": "Latin America & Caribbean", "GRD": "Latin America & Caribbean",
    "GTM": "Latin America & Caribbean", "GUY": "Latin America & Caribbean",
    "HND": "Latin America & Caribbean", "HTI": "Latin America & Caribbean",
    "JAM": "Latin America & Caribbean", "KNA": "Latin America & Caribbean",
    "LCA": "Latin America & Caribbean", "MAF": "Latin America & Caribbean",
    "MEX": "Latin America & Caribbean", "MSR": "Latin America & Caribbean",
    "NIC": "Latin America & Caribbean", "PAN": "Latin America & Caribbean",
    "PER": "Latin America & Caribbean", "PRI": "Latin America & Caribbean",
    "PRY": "Latin America & Caribbean", "SLV": "Latin America & Caribbean",
    "SUR": "Latin America & Caribbean", "SXM": "Latin America & Caribbean",
    "TCA": "Latin America & Caribbean", "TTO": "Latin America & Caribbean",
    "URY": "Latin America & Caribbean", "VCT": "Latin America & Caribbean",
    "VEN": "Latin America & Caribbean", "VGB": "Latin America & Caribbean",
    "VIR": "Latin America & Caribbean",
    # Sub-Saharan Africa
    "AGO": "Sub-Saharan Africa", "BDI": "Sub-Saharan Africa", "BEN": "Sub-Saharan Africa",
    "BFA": "Sub-Saharan Africa", "BWA": "Sub-Saharan Africa", "CAF": "Sub-Saharan Africa",
    "CIV": "Sub-Saharan Africa", "CMR": "Sub-Saharan Africa", "COD": "Sub-Saharan Africa",
    "COG": "Sub-Saharan Africa", "COM": "Sub-Saharan Africa", "CPV": "Sub-Saharan Africa",
    "ERI": "Sub-Saharan Africa", "ETH": "Sub-Saharan Africa", "GAB": "Sub-Saharan Africa",
    "GHA": "Sub-Saharan Africa", "GIN": "Sub-Saharan Africa", "GMB": "Sub-Saharan Africa",
    "GNB": "Sub-Saharan Africa", "GNQ": "Sub-Saharan Africa", "KEN": "Sub-Saharan Africa",
    "LBR": "Sub-Saharan Africa", "LSO": "Sub-Saharan Africa", "MDG": "Sub-Saharan Africa",
    "MLI": "Sub-Saharan Africa", "MOZ": "Sub-Saharan Africa", "MRT": "Sub-Saharan Africa",
    "MUS": "Sub-Saharan Africa", "MWI": "Sub-Saharan Africa", "NAM": "Sub-Saharan Africa",
    "NER": "Sub-Saharan Africa", "NGA": "Sub-Saharan Africa", "RWA": "Sub-Saharan Africa",
    "SDN": "Sub-Saharan Africa", "SEN": "Sub-Saharan Africa", "SHN": "Sub-Saharan Africa",
    "SLE": "Sub-Saharan Africa", "SOM": "Sub-Saharan Africa", "SSD": "Sub-Saharan Africa",
    "STP": "Sub-Saharan Africa", "SWZ": "Sub-Saharan Africa", "SYC": "Sub-Saharan Africa",
    "TCD": "Sub-Saharan Africa", "TGO": "Sub-Saharan Africa", "TZA": "Sub-Saharan Africa",
    "UGA": "Sub-Saharan Africa", "ZAF": "Sub-Saharan Africa", "ZMB": "Sub-Saharan Africa",
    "ZWE": "Sub-Saharan Africa",
    # Special / Remote Ocean Territories
    "ATF": "Other / Remote Territories",
    "IOT": "Other / Remote Territories",
}

# Explicit harmonized display names for special codes or verbose source names
STANDARD_NAME_OVERRIDES: dict[str, str] = {
    "S19": "Taiwan (Other Asia, nes)",
    "HKG": "Hong Kong SAR, China",
    "MAC": "Macao SAR, China",
    "KOR": "South Korea",
    "PRK": "North Korea",
    "USA": "United States",
    "GBR": "United Kingdom",
    "RUS": "Russia",
    "IRN": "Iran",
    "SYR": "Syria",
    "VEN": "Venezuela",
    "BOL": "Bolivia",
    "VNM": "Vietnam",
    "LAO": "Laos",
    "TUR": "Turkey",
    "EGY": "Egypt",
    "YEM": "Yemen",
    "BHS": "Bahamas",
    "GMB": "Gambia",
    "CIV": "Cote d'Ivoire",
    "COD": "DR Congo",
    "COG": "Republic of the Congo",
    "TZA": "Tanzania",
    "MDA": "Moldova",
    "SVK": "Slovakia",
    "CZE": "Czechia",
    "KGZ": "Kyrgyzstan",
    "PSE": "West Bank and Gaza",
}

# Official WCO HS2 chapter titles and high-level sector groupings (01–97, excl. reserved 77)
HS2_CATALOG: dict[str, tuple[str, str]] = {
    "01": ("Live animals", "Agriculture & Food"),
    "02": ("Meat and edible meat offal", "Agriculture & Food"),
    "03": ("Fish and crustaceans", "Agriculture & Food"),
    "04": ("Dairy produce, eggs, and honey", "Agriculture & Food"),
    "05": ("Products of animal origin, n.e.s.", "Agriculture & Food"),
    "06": ("Live trees and other plants", "Agriculture & Food"),
    "07": ("Edible vegetables and roots", "Agriculture & Food"),
    "08": ("Edible fruit and nuts", "Agriculture & Food"),
    "09": ("Coffee, tea, mate, and spices", "Agriculture & Food"),
    "10": ("Cereals", "Agriculture & Food"),
    "11": ("Milling industry products, malt, starches", "Agriculture & Food"),
    "12": ("Oil seeds and oleaginous fruits", "Agriculture & Food"),
    "13": ("Lac, gums, resins, and vegetable saps", "Agriculture & Food"),
    "14": ("Vegetable plaiting materials", "Agriculture & Food"),
    "15": ("Animal or vegetable fats and oils", "Agriculture & Food"),
    "16": ("Preparations of meat or fish", "Agriculture & Food"),
    "17": ("Sugars and sugar confectionery", "Agriculture & Food"),
    "18": ("Cocoa and cocoa preparations", "Agriculture & Food"),
    "19": ("Preparations of cereals, flour, or milk", "Agriculture & Food"),
    "20": ("Preparations of vegetables, fruit, or nuts", "Agriculture & Food"),
    "21": ("Miscellaneous edible preparations", "Agriculture & Food"),
    "22": ("Beverages, spirits, and vinegar", "Agriculture & Food"),
    "23": ("Residues from food industries; animal fodder", "Agriculture & Food"),
    "24": ("Tobacco and manufactured tobacco substitutes", "Agriculture & Food"),
    "25": ("Salt, sulphur, earths, stone, lime, and cement", "Minerals & Metals"),
    "26": ("Ores, slag, and ash", "Minerals & Metals"),
    "27": ("Mineral fuels, mineral oils, and waxes", "Energy & Fuels"),
    "28": ("Inorganic chemicals and precious metal compounds", "Chemicals & Pharma"),
    "29": ("Organic chemicals", "Chemicals & Pharma"),
    "30": ("Pharmaceutical products", "Chemicals & Pharma"),
    "31": ("Fertilisers", "Chemicals & Pharma"),
    "32": ("Tanning, dyeing extracts, paints, and inks", "Chemicals & Pharma"),
    "33": ("Essential oils, perfumery, and cosmetics", "Chemicals & Pharma"),
    "34": ("Soap, waxes, and washing preparations", "Chemicals & Pharma"),
    "35": ("Albuminoidal substances, glues, and enzymes", "Chemicals & Pharma"),
    "36": ("Explosives, pyrotechnics, and matches", "Chemicals & Pharma"),
    "37": ("Photographic or cinematographic goods", "Chemicals & Pharma"),
    "38": ("Miscellaneous chemical products", "Chemicals & Pharma"),
    "39": ("Plastics and articles thereof", "Plastics & Rubber"),
    "40": ("Rubber and articles thereof", "Plastics & Rubber"),
    "41": ("Raw hides, skins, and leather", "Textiles & Leather"),
    "42": ("Articles of leather, travel goods, handbags", "Textiles & Leather"),
    "43": ("Furskins and artificial fur", "Textiles & Leather"),
    "44": ("Wood and articles of wood; wood charcoal", "Wood, Paper & Pulp"),
    "45": ("Cork and articles of cork", "Wood, Paper & Pulp"),
    "46": ("Manufactures of straw and basketware", "Wood, Paper & Pulp"),
    "47": ("Pulp of wood or fibrous cellulosic material", "Wood, Paper & Pulp"),
    "48": ("Paper, paperboard, and paper articles", "Wood, Paper & Pulp"),
    "49": ("Printed books, newspapers, and manuscripts", "Wood, Paper & Pulp"),
    "50": ("Silk", "Textiles & Leather"),
    "51": ("Wool and fine or coarse animal hair", "Textiles & Leather"),
    "52": ("Cotton", "Textiles & Leather"),
    "53": ("Other vegetable textile fibres and paper yarn", "Textiles & Leather"),
    "54": ("Man-made filaments", "Textiles & Leather"),
    "55": ("Man-made staple fibres", "Textiles & Leather"),
    "56": ("Wadding, felt, nonwovens, and cordage", "Textiles & Leather"),
    "57": ("Carpets and other textile floor coverings", "Textiles & Leather"),
    "58": ("Special woven fabrics, lace, and embroidery", "Textiles & Leather"),
    "59": ("Impregnated, coated, or laminated textile fabrics", "Textiles & Leather"),
    "60": ("Knitted or crocheted fabrics", "Textiles & Leather"),
    "61": ("Apparel and clothing accessories, knitted", "Textiles & Leather"),
    "62": ("Apparel and clothing accessories, not knitted", "Textiles & Leather"),
    "63": ("Other made-up textile articles and rags", "Textiles & Leather"),
    "64": ("Footwear, gaiters, and parts thereof", "Textiles & Leather"),
    "65": ("Headgear and parts thereof", "Textiles & Leather"),
    "66": ("Umbrellas, walking-sticks, and whips", "Textiles & Leather"),
    "67": ("Prepared feathers and artificial flowers", "Textiles & Leather"),
    "68": ("Articles of stone, plaster, cement, or mica", "Minerals & Metals"),
    "69": ("Ceramic products", "Minerals & Metals"),
    "70": ("Glass and glassware", "Minerals & Metals"),
    "71": ("Natural/cultured pearls, precious stones, and metals", "Precious Stones & Metals"),
    "72": ("Iron and steel", "Minerals & Metals"),
    "73": ("Articles of iron or steel", "Minerals & Metals"),
    "74": ("Copper and articles thereof", "Minerals & Metals"),
    "75": ("Nickel and articles thereof", "Minerals & Metals"),
    "76": ("Aluminium and articles thereof", "Minerals & Metals"),
    "78": ("Lead and articles thereof", "Minerals & Metals"),
    "79": ("Zinc and articles thereof", "Minerals & Metals"),
    "80": ("Tin and articles thereof", "Minerals & Metals"),
    "81": ("Other base metals and cermets", "Minerals & Metals"),
    "82": ("Tools, implements, and cutlery of base metal", "Minerals & Metals"),
    "83": ("Miscellaneous articles of base metal", "Minerals & Metals"),
    "84": ("Nuclear reactors, boilers, and mechanical machinery", "Machinery & Electronics"),
    "85": ("Electrical machinery, electronics, and semiconductors", "Machinery & Electronics"),
    "86": ("Railway or tramway locomotives and rolling stock", "Vehicles & Transport"),
    "87": ("Vehicles other than railway; automotive parts", "Vehicles & Transport"),
    "88": ("Aircraft, spacecraft, and parts thereof", "Vehicles & Transport"),
    "89": ("Ships, boats, and floating structures", "Vehicles & Transport"),
    "90": ("Optical, medical, and precision instruments", "Precision & Instruments"),
    "91": ("Clocks, watches, and parts thereof", "Precision & Instruments"),
    "92": ("Musical instruments and parts thereof", "Other Manufacturing"),
    "93": ("Arms and ammunition", "Other Manufacturing"),
    "94": ("Furniture, bedding, lamps, and prefabricated buildings", "Other Manufacturing"),
    "95": ("Toys, games, and sports requisites", "Other Manufacturing"),
    "96": ("Miscellaneous manufactured articles", "Other Manufacturing"),
    "97": ("Works of art, collectors' pieces, and antiques", "Other Manufacturing"),
}


def build_country_lookup(baci_csv: Path, wdi_json: Path, out_csv: Path) -> int:
    """Create `country_lookup_iso3.csv` from distinct ISO-3 codes in BACI and WDI."""
    baci_countries: dict[str, tuple[str, str]] = {}
    with baci_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            iso = row["country_iso3"].strip()
            if iso not in baci_countries:
                baci_countries[iso] = (
                    row["baci_country_code"].strip(),
                    row["country_name"].strip(),
                )

    with wdi_json.open("r", encoding="utf-8") as f:
        wdi_records = json.load(f)
    wdi_countries: dict[str, str] = {}
    for rec in wdi_records:
        iso = str(rec["country_iso3"]).strip()
        if iso not in wdi_countries:
            wdi_countries[iso] = str(rec["country_name"]).strip()

    all_iso3 = sorted(set(baci_countries) | set(wdi_countries))
    missing_regions = [iso for iso in all_iso3 if iso not in ISO3_TO_REGION]
    if missing_regions:
        raise ValueError(f"Unmapped ISO-3 region codes: {missing_regions}")

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "country_iso3",
        "baci_country_code",
        "standard_country_name",
        "baci_country_name",
        "wdi_country_name",
        "geographic_region",
        "in_baci",
        "in_wdi",
        "has_name_conflict",
        "notes",
    ]
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for iso in all_iso3:
            baci_code, baci_name = baci_countries.get(iso, ("", ""))
            wdi_name = wdi_countries.get(iso, "")
            in_baci = iso in baci_countries
            in_wdi = iso in wdi_countries
            has_conflict = in_baci and in_wdi and (baci_name != wdi_name)
            std_name = STANDARD_NAME_OVERRIDES.get(iso) or wdi_name or baci_name

            note = ""
            if iso == "S19":
                note = "CEPII BACI code for Taiwan (Other Asia, nes); absent from World Bank WDI; preserve via LEFT JOIN."
            elif in_baci and not in_wdi:
                note = "Present in BACI trade data only (no World Bank WDI macro series)."
            elif in_wdi and not in_baci:
                note = "Present in World Bank WDI only (no BACI merchandise trade series)."
            elif has_conflict:
                note = "Source name spelling differs between BACI and WDI; harmonized via ISO-3."

            writer.writerow(
                {
                    "country_iso3": iso,
                    "baci_country_code": baci_code,
                    "standard_country_name": std_name,
                    "baci_country_name": baci_name,
                    "wdi_country_name": wdi_name,
                    "geographic_region": ISO3_TO_REGION[iso],
                    "in_baci": str(in_baci).lower(),
                    "in_wdi": str(in_wdi).lower(),
                    "has_name_conflict": str(has_conflict).lower(),
                    "notes": note,
                }
            )
    return len(all_iso3)


def build_hs2_lookup(baci_csv: Path, out_csv: Path) -> int:
    """Create `hs2_product_lookup.csv` covering all 96 HS2 chapters in BACI."""
    chapters: set[str] = set()
    with baci_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            chapters.add(row["hs2_product_chapter"].strip().zfill(2))

    unmapped = sorted(chapters - set(HS2_CATALOG))
    if unmapped:
        raise ValueError(f"Unmapped HS2 chapters found: {unmapped}")

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["hs2_product_chapter", "hs2_description", "sector_group"]
        )
        writer.writeheader()
        for ch in sorted(chapters):
            desc, sector = HS2_CATALOG[ch]
            writer.writerow(
                {
                    "hs2_product_chapter": ch,
                    "hs2_description": desc,
                    "sector_group": sector,
                }
            )
    return len(chapters)


def main() -> None:
    cfg = load_config()
    country_out = cfg.reference_dir / "country_lookup_iso3.csv"
    hs2_out = cfg.reference_dir / "hs2_product_lookup.csv"

    n_countries = build_country_lookup(cfg.local_baci_csv, cfg.local_wdi_json, country_out)
    n_hs2 = build_hs2_lookup(cfg.local_baci_csv, hs2_out)

    print("=" * 72)
    print("Phase 2A Reference Lookup Tables Built (No Fact Merging)")
    print("=" * 72)
    print(f"Country lookup : {n_countries} ISO-3 rows -> {country_out}")
    print(f"HS2 lookup     : {n_hs2} product chapters -> {hs2_out}")


if __name__ == "__main__":
    main()
