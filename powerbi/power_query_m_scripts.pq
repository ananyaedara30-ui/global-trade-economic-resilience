// =============================================================================
// Power Query M Scripts — Global Trade & Economic Resilience (Gold CSV Import)
// Student: Ananya Edara (BST-CS4BD-08)
//
// HOW TO USE IN POWER BI DESKTOP (Windows):
// 1. Create a Text Parameter named `pGoldCsvFolder` pointing to your local folder:
//    e.g., "C:\Users\<YourName>\Ananya_Big_Data_Project\data\gold\bi_csv\"
// 2. For each query below, open Power Query Editor -> New Source -> Blank Query
//    -> Advanced Editor -> paste the query block.
// =============================================================================

// --- 1. dim_country ---
let
    Source = Csv.Document(File.Contents(pGoldCsvFolder & "dim_country.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"country_sk", Int64.Type},
        {"country_iso3", type text},
        {"baci_country_code", Int64.Type},
        {"standard_country_name", type text},
        {"geographic_region", type text},
        {"in_baci", type logical},
        {"in_wdi", type logical},
        {"has_name_conflict", type logical},
        {"latest_income_tier", type text},
        {"latest_digital_tier", type text},
        {"notes", type text}
    })
in
    Typed

// --- 2. dim_product_hs2 (Explicitly preserves leading zeros '01'..'09' as text!) ---
let
    Source = Csv.Document(File.Contents(pGoldCsvFolder & "dim_product_hs2.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"product_sk", Int64.Type},
        {"hs2_product_chapter", type text},
        {"hs2_description", type text},
        {"sector_group", type text}
    })
in
    Typed

// --- 3. dim_year ---
let
    Source = Csv.Document(File.Contents(pGoldCsvFolder & "dim_year.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"year_sk", Int64.Type},
        {"year", Int64.Type},
        {"macro_period", type text}
    })
in
    Typed

// --- 4. mart_country_year_kpis ---
let
    Source = Csv.Document(File.Contents(pGoldCsvFolder & "mart_country_year_kpis.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"country_sk", Int64.Type},
        {"country_iso3", type text},
        {"standard_country_name", type text},
        {"geographic_region", type text},
        {"year", Int64.Type},
        {"macro_period", type text},
        {"total_exports_usd", type number},
        {"total_imports_usd", type number},
        {"total_trade_usd", type number},
        {"trade_balance_usd", type number},
        {"export_import_ratio", type number},
        {"total_export_flows", Int64.Type},
        {"total_import_flows", Int64.Type},
        {"active_export_chapters", Int64.Type},
        {"active_import_chapters", Int64.Type},
        {"export_hhi", type number},
        {"top_chapter_export_share_pct", type number},
        {"top_export_hs2", type text},
        {"top_export_sector", type text},
        {"has_wdi_record", type logical},
        {"has_valid_gdp", type logical},
        {"gdp_current_usd", type number},
        {"gdp_per_capita_usd", type number},
        {"population", Int64.Type},
        {"internet_users_pct", type number},
        {"urban_population_pct", type number},
        {"income_tier", type text},
        {"digital_tier", type text},
        {"trade_openness_pct", type number},
        {"exports_per_capita_usd", type number},
        {"yoy_export_growth_pct", type number},
        {"yoy_trade_growth_pct", type number}
    })
in
    Typed

// --- 5. fact_country_sector_year ---
let
    Source = Csv.Document(File.Contents(pGoldCsvFolder & "fact_country_sector_year.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"country_sk", Int64.Type},
        {"country_iso3", type text},
        {"year", Int64.Type},
        {"sector_group", type text},
        {"export_value_usd", type number},
        {"import_value_usd", type number},
        {"total_trade_usd", type number},
        {"trade_balance_usd", type number}
    })
in
    Typed

// --- 6. Page 3 Data Quality Tables (dq_source_summary, dq_validation_rules, dq_reconciliation) ---
// Import each via Get Data -> Text/CSV from pGoldCsvFolder (UTF-8, Promote Headers).
