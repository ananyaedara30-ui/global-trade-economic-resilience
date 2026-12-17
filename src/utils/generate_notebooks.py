"""Generate schema-valid Jupyter notebooks for Phase 7 extensions.

Creates:
1. `notebooks/Day7_ML_Country_Trade_Clustering.ipynb` — interactive walkthrough
   of the Day 7 ML clustering model reading strictly from Gold Parquet.
2. `notebooks/Colab_PySpark_Medallion_Mirror.ipynb` — standalone Google Colab
   Apache Spark (PySpark) mirror reproducing the exact DuckDB Bronze -> Silver/Quarantine
   -> Gold Medallion counts, broadcast joins, window functions, and assertions.
"""

from __future__ import annotations

import nbformat as nbf
from pathlib import Path

from src.utils.config import load_config


def build_ml_notebook(out_path: Path) -> None:
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb.cells = [
        nbf.v4.new_markdown_cell(
            """# Day 7 ML Extension — Country Trade-Profile Clustering

**Author:** Ananya (`BST-CS4BD-08`, SRH University)  
**Principle (Day 7):** Feature engineering runs inside the analytical SQL engine (DuckDB/Spark on Gold), while K-Means trains on a single machine over the compact aggregated country feature table (`COST` principle).

### What This Notebook Does
1. Loads pre-validated country-year KPIs strictly from `data/gold/mart_country_year_kpis.parquet` (never raw Bronze).
2. Builds 6 clean, log-scaled country trade & macro features across 2020–2024.
3. Evaluates `k = 2..7` with **Elbow (Inertia)** and **Silhouette Score**.
4. Fits **K-Means (`k = 4`)**, maps clusters to business archetypes, and visualizes them via **2D PCA**.
"""
        ),
        nbf.v4.new_code_cell(
            """from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score

PROJECT_ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
GOLD_MART = PROJECT_ROOT / "data" / "gold" / "mart_country_year_kpis.parquet"
assert GOLD_MART.exists(), f"Run `python -m src.pipeline.run` first! Missing {GOLD_MART}"
print("Using Gold Mart:", GOLD_MART)
"""
        ),
        nbf.v4.new_markdown_cell(
            """## 1. Load & Aggregate Country Features Strictly from Gold

We compute 5-year (2020–2024) averages per country and true `SUM / SUM` 5-year Trade Openness. Countries missing World Bank WDI GDP or internet series (such as `S19` Taiwan) are explicitly tracked and excluded rather than silently imputed."""
        ),
        nbf.v4.new_code_cell(
            """con = duckdb.connect()
df_all = con.execute(f\"\"\"
    SELECT
        country_iso3,
        MAX(standard_country_name) AS standard_country_name,
        MAX(geographic_region) AS geographic_region,
        AVG(total_exports_usd) AS avg_exports_usd,
        AVG(gdp_per_capita_usd) AS avg_gdp_per_capita_usd,
        ROUND(
            100.0 * SUM(CASE WHEN has_valid_gdp THEN total_trade_usd ELSE 0 END)
            / NULLIF(SUM(gdp_current_usd), 0),
            2
        ) AS openness_5y_pct,
        AVG(export_hhi) AS avg_export_hhi,
        AVG(internet_users_pct) AS avg_internet_users_pct,
        AVG(active_export_chapters) AS avg_active_chapters
    FROM read_parquet('{GOLD_MART.as_posix()}')
    GROUP BY country_iso3
    ORDER BY avg_exports_usd DESC
\"\"\").fetchdf()
con.close()

req = ["avg_exports_usd", "avg_gdp_per_capita_usd", "openness_5y_pct",
       "avg_export_hhi", "avg_internet_users_pct", "avg_active_chapters"]
df = df_all[df_all[req].notna().all(axis=1) & (df_all["avg_exports_usd"] > 0)].copy().reset_index(drop=True)
excluded = df_all[~df_all.index.isin(df.index)]
print(f"Clustered economies: {len(df)} | Excluded (missing WDI macro/internet): {len(excluded)}")
df.head()
"""
        ),
        nbf.v4.new_markdown_cell(
            """## 2. Standardize Features & Evaluate `k = 2..7` (Elbow + Silhouette)"""
        ),
        nbf.v4.new_code_cell(
            """X_raw = np.column_stack([
    np.log1p(df["avg_exports_usd"].to_numpy() / 1e6),
    np.log1p(df["avg_gdp_per_capita_usd"].to_numpy()),
    np.log1p(np.clip(df["openness_5y_pct"].to_numpy(), 0, None)),
    df["avg_export_hhi"].to_numpy(),
    df["avg_internet_users_pct"].to_numpy(),
    df["avg_active_chapters"].to_numpy(),
])
X_scaled = StandardScaler().fit_transform(X_raw)

results = []
for k in range(2, 8):
    km = KMeans(n_clusters=k, random_state=42, n_init=20)
    labels = km.fit_predict(X_scaled)
    results.append({"k": k, "inertia": round(km.inertia_, 1), "silhouette": round(silhouette_score(X_scaled, labels), 4)})
eval_df = pd.DataFrame(results)
display(eval_df)
"""
        ),
        nbf.v4.new_markdown_cell(
            """## 3. Fit K-Means (`k = 4`), Inspect Archetype Profiles & 2D PCA Plot"""
        ),
        nbf.v4.new_code_cell(
            """km4 = KMeans(n_clusters=4, random_state=42, n_init=20)
df["cluster_id"] = km4.fit_predict(X_scaled)

pca = PCA(n_components=2, random_state=42)
coords = pca.fit_transform(X_scaled)
df["pca_1"], df["pca_2"] = coords[:, 0], coords[:, 1]
print(f"2D PCA explained variance: {100*pca.explained_variance_ratio_.sum():.1f}%")

profile = df.groupby("cluster_id").agg(
    countries=("country_iso3", "count"),
    med_exports_b=("avg_exports_usd", lambda s: round(s.median()/1e9, 2)),
    med_gdp_pc=("avg_gdp_per_capita_usd", lambda s: round(s.median(), 0)),
    med_hhi=("avg_export_hhi", lambda s: round(s.median(), 3)),
    med_internet=("avg_internet_users_pct", lambda s: round(s.median(), 1)),
    med_chapters=("avg_active_chapters", lambda s: round(s.median(), 0)),
).sort_values("med_exports_b", ascending=False)
display(profile)
"""
        ),
        nbf.v4.new_markdown_cell(
            """## 4. Reproduce Full Production Outputs (`gold_ml_country_clusters.parquet`, Slide PNG & Model Card)

Run the standalone pipeline script `python -m src.ml.country_clustering` from the project root to export the Gold ML Parquet table, BI CSV, slide chart (`dashboard/charts/05_ml_country_trade_clusters.png`), and formal Model Card (`docs/ml_model_card.md`)."""
        ),
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)


def build_colab_pyspark_notebook(out_path: Path) -> None:
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb.cells = [
        nbf.v4.new_markdown_cell(
            """# Google Colab PySpark Medallion Mirror (`BST-CS4BD-08` — Days 3 & 4)

**Author:** Ananya (Individual Portfolio Project)  
**Purpose (Day 4, Discussion D6.2 — "The Middle Path"):** Our local pipeline uses **DuckDB + Parquet** because the combined dataset is ~5.8 MB (`< 5 GB`, Day 4 §6.4). This standalone **Google Colab PySpark** notebook proves distributed scale-out portability by reproducing the **exact same Bronze → Silver/Quarantine → Gold pipeline** in Apache Spark and asserting identical row counts and `$0.00` reconciliation against DuckDB!

### Spark Skills Demonstrated (Days 3 & 4)
1. Explicit CSV parsing (`quote='"'`, `escape='"'`, `hs2_product_chapter` as `StringType`) preventing the line-41,425 quote-sniffing bug.
2. **`F.broadcast()`** joins for small lookup tables (`country_lookup_iso3.csv`, `hs2_product_lookup.csv`) to eliminate unnecessary shuffles.
3. **`df.explain(True)`** Catalyst optimizer & physical plan inspection.
4. Declarative **16-rule Quarantine** using `F.array_compact(F.array(...))` + soft completeness flags (`S19` Taiwan `$2.47T` preserved via `LEFT JOIN`).
5. **Spark Window Functions** (`LAG()` for YoY growth, `SUM() OVER` for Export HHI & world share) and **Hive-partitioned Parquet** writes (`partitionBy("year")`).
"""
        ),
        nbf.v4.new_code_cell(
            """# Step 1: Install PySpark in Google Colab (run once per Colab session)
!pip -q install pyspark
"""
        ),
        nbf.v4.new_code_cell(
            """# Step 2: Upload the 2 raw files + 2 reference lookup CSVs from your project folder
# (CEPII_BACI_Trade_2020_2024.csv, World_Bank_WDI_2020_2024.json,
#  country_lookup_iso3.csv, hs2_product_lookup.csv)
# Tip: You can alternatively mount Google Drive or pull from Private Amazon S3 / MongoDB Atlas.
import os
try:
    from google.colab import files
    print("Running in Google Colab — upload the 4 files if not already in /content:")
    expected = [
        "CEPII_BACI_Trade_2020_2024.csv",
        "World_Bank_WDI_2020_2024.json",
        "country_lookup_iso3.csv",
        "hs2_product_lookup.csv",
    ]
    missing = [f for f in expected if not os.path.exists(f)]
    if missing:
        print("Please select:", missing)
        files.upload()
except ImportError:
    print("Not in Colab — assuming files are available in current working directory.")
"""
        ),
        nbf.v4.new_code_cell(
            """# Step 3: Start SparkSession & Read Bronze Sources with Explicit Schemas
from pyspark.sql import SparkSession, functions as F, Window
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType, LongType

spark = (
    SparkSession.builder
    .appName("Ananya_Global_Trade_Medallion_Spark")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

baci_schema = StructType([
    StructField("country_iso3", StringType(), True),
    StructField("year", IntegerType(), True),
    StructField("baci_country_code", IntegerType(), True),
    StructField("country_name", StringType(), True),
    StructField("hs2_product_chapter", StringType(), True),  # preserve leading zeros '01'..'09'
    StructField("export_value_thousand_usd", DoubleType(), True),
    StructField("import_value_thousand_usd", DoubleType(), True),
    StructField("export_flow_count", LongType(), True),
    StructField("import_flow_count", LongType(), True),
])

bronze_baci = (
    spark.read
    .option("header", True)
    .option("quote", '"')
    .option("escape", '"')
    .schema(baci_schema)
    .csv("CEPII_BACI_Trade_2020_2024.csv")
)
bronze_wdi = spark.read.option("multiline", True).json("World_Bank_WDI_2020_2024.json")
ref_country = spark.read.option("header", True).option("quote", '"').csv("country_lookup_iso3.csv")
ref_hs2 = (
    spark.read.option("header", True).option("quote", '"').csv("hs2_product_lookup.csv")
    .withColumn("hs2_product_chapter", F.lpad(F.trim("hs2_product_chapter"), 2, "0"))
)

print(f"Bronze BACI rows: {bronze_baci.count():,} | Bronze WDI rows: {bronze_wdi.count():,}")
"""
        ),
        nbf.v4.new_markdown_cell(
            """## 4. Silver + Quarantine Rules with `F.broadcast()` Joins (No Shuffle!)

We validate every BACI and WDI row against the same 16 hard rules used in our local DuckDB pipeline, preserve `S19` (Taiwan, `$2.47T`) via `LEFT JOIN`, and inspect the Spark physical execution plan to verify `BroadcastHashJoin`."""
        ),
        nbf.v4.new_code_cell(
            """# Validate World Bank WDI (8 hard rules + soft completeness flags)
wdi_checked = (
    bronze_wdi
    .withColumn("country_iso3", F.upper(F.trim(F.col("country_iso3"))))
    .withColumn("year", F.col("year").cast("int"))
    .join(F.broadcast(ref_country.select("country_iso3", "standard_country_name", "geographic_region")),
          on="country_iso3", how="left")
    .withColumn(
        "failed_rules",
        F.array_compact(F.array(
            F.when(F.length("country_iso3") != 3, F.lit("iso3_present")),
            F.when(~F.col("year").between(2020, 2024), F.lit("valid_year_range")),
            F.when(F.col("standard_country_name").isNull(), F.lit("country_in_lookup")),
            F.when(~(F.col("population") > 0), F.lit("population_positive")),
            F.when(F.col("gdp_current_usd").isNotNull() & ~(F.col("gdp_current_usd") > 0), F.lit("gdp_positive_when_present")),
            F.when(F.col("gdp_per_capita_usd").isNotNull() & ~(F.col("gdp_per_capita_usd") > 0), F.lit("gdp_pc_positive_when_present")),
            F.when(F.col("internet_users_pct").isNotNull() & ~F.col("internet_users_pct").between(0, 100), F.lit("internet_pct_in_bounds")),
            F.when(F.col("urban_population_pct").isNotNull() & ~F.col("urban_population_pct").between(0, 100), F.lit("urban_pct_in_bounds")),
        ))
    )
)

quarantine_wdi = wdi_checked.filter(F.size("failed_rules") > 0)
silver_wdi = (
    wdi_checked.filter(F.size("failed_rules") == 0)
    .drop("failed_rules")
    .dropDuplicates(["country_iso3", "year"])
    .withColumn("is_gdp_missing", F.col("gdp_current_usd").isNull())
    .withColumn("is_internet_missing", F.col("internet_users_pct").isNull())
    .cache()
)

# Validate CEPII BACI (8 hard rules + unit standardization thousand USD -> USD)
baci_checked = (
    bronze_baci
    .withColumn("country_iso3", F.upper(F.trim("country_iso3")))
    .withColumn("hs2_product_chapter", F.lpad(F.trim("hs2_product_chapter"), 2, "0"))
    .join(F.broadcast(ref_country.select("country_iso3", "standard_country_name", "geographic_region")),
          on="country_iso3", how="left")
    .join(F.broadcast(ref_hs2), on="hs2_product_chapter", how="left")
    .withColumn(
        "failed_rules",
        F.array_compact(F.array(
            F.when(F.length("country_iso3") != 3, F.lit("iso3_present")),
            F.when(~F.col("year").between(2020, 2024), F.lit("valid_year_range")),
            F.when(F.col("hs2_description").isNull(), F.lit("valid_hs2_code")),
            F.when(F.col("standard_country_name").isNull(), F.lit("country_in_lookup")),
            F.when(~(F.col("export_value_thousand_usd") >= 0), F.lit("export_non_negative")),
            F.when(~(F.col("import_value_thousand_usd") >= 0), F.lit("import_non_negative")),
            F.when(~((F.col("export_value_thousand_usd") + F.col("import_value_thousand_usd")) > 0), F.lit("non_zero_trade_activity")),
            F.when(~((F.col("export_flow_count") >= 0) & (F.col("import_flow_count") >= 0)), F.lit("flow_counts_non_negative")),
        ))
    )
)

quarantine_baci = baci_checked.filter(F.size("failed_rules") > 0)
silver_baci = (
    baci_checked.filter(F.size("failed_rules") == 0)
    .drop("failed_rules")
    .dropDuplicates(["country_iso3", "year", "hs2_product_chapter"])
    .withColumn("export_value_usd", F.round(F.col("export_value_thousand_usd") * 1000.0, 2))
    .withColumn("import_value_usd", F.round(F.col("import_value_thousand_usd") * 1000.0, 2))
    .withColumn("total_trade_usd", F.round((F.col("export_value_thousand_usd") + F.col("import_value_thousand_usd")) * 1000.0, 2))
    .join(
        F.broadcast(
            silver_wdi.select(
                "country_iso3", "year",
                F.lit(True).alias("has_wdi_record"),
                (~F.col("is_gdp_missing")).alias("has_valid_gdp"),
                "gdp_current_usd", "population", "internet_users_pct"
            )
        ),
        on=["country_iso3", "year"],
        how="left",
    )
    .fillna({"has_wdi_record": False, "has_valid_gdp": False})
    .cache()
)

print("Physical Plan Check (look for BroadcastHashJoin):")
silver_baci.explain(False)
print(f"Spark Silver BACI: {silver_baci.count():,} | Quarantined: {quarantine_baci.count():,}")
print(f"Spark Silver WDI : {silver_wdi.count():,} | Quarantined: {quarantine_wdi.count():,}")
"""
        ),
        nbf.v4.new_markdown_cell(
            """## 5. Gold KPI Marts (Window `LAG()` + `SUM / SUM` Openness), Partitioned Parquet & DuckDB Parity Proof"""
        ),
        nbf.v4.new_code_cell(
            """# Build Gold Country-Year KPIs & Regional SUM/SUM KPIs
country_kpis = (
    silver_baci.groupBy("country_iso3", "standard_country_name", "geographic_region", "year")
    .agg(
        F.round(F.sum("export_value_usd"), 2).alias("total_exports_usd"),
        F.round(F.sum("import_value_usd"), 2).alias("total_imports_usd"),
        F.round(F.sum("total_trade_usd"), 2).alias("total_trade_usd"),
        F.first("has_valid_gdp").alias("has_valid_gdp"),
        F.first("gdp_current_usd").alias("gdp_current_usd"),
    )
)

w_yoy = Window.partitionBy("country_iso3").orderBy("year")
country_kpis = country_kpis.withColumn(
    "yoy_export_growth_pct",
    F.round(100.0 * (F.col("total_exports_usd") - F.lag("total_exports_usd").over(w_yoy)) / F.lag("total_exports_usd").over(w_yoy), 2),
)

region_kpis = (
    country_kpis.groupBy("geographic_region", "year")
    .agg(
        F.round(F.sum("total_exports_usd"), 2).alias("total_exports_usd"),
        F.round(
            100.0 * F.sum(F.when(F.col("has_valid_gdp"), F.col("total_trade_usd")).otherwise(0.0))
            / F.sum("gdp_current_usd"),
            2,
        ).alias("region_trade_openness_pct"),
    )
    .orderBy("year", F.desc("total_exports_usd"))
)

# Write Hive-partitioned Gold Parquet (Day 2 Part 4)
silver_baci.write.mode("overwrite").partitionBy("year").parquet("spark_gold/fact_trade_partitioned")

# Exact Parity Assertions against Local DuckDB Pipeline!
silver_exp = silver_baci.agg(F.sum("export_value_usd")).collect()[0][0]
gold_exp = country_kpis.agg(F.sum("total_exports_usd")).collect()[0][0]
s19_exp = silver_baci.filter("country_iso3 = 'S19'").agg(F.sum("export_value_usd")).collect()[0][0]

assert silver_baci.count() == 106400, "Must match DuckDB Silver BACI count (106,400)"
assert silver_wdi.count() == 1085, "Must match DuckDB Silver WDI count (1,085)"
assert abs(silver_exp - gold_exp) < 1.0, f"Reconciliation failed: diff={abs(silver_exp - gold_exp)}"
assert abs(s19_exp / 1e9 - 2466.04) < 0.5, "S19 Taiwan ~$2,466.04B exports must be preserved!"

print(f"ALL SPARK <-> DUCKDB PARITY ASSERTIONS PASSED!")
print(f"  Total 5-yr Exports : ${gold_exp/1e12:,.4f} Trillion ($0.00 diff vs Silver)")
print(f"  S19 Taiwan Preserved: ${s19_exp/1e9:,.2f} Billion")
region_kpis.filter("year = 2024").show(truncate=False)
"""
        ),
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)


def main() -> None:
    cfg = load_config()
    nb_dir = cfg.project_root / "notebooks"
    ml_nb = nb_dir / "Day7_ML_Country_Trade_Clustering.ipynb"
    spark_nb = nb_dir / "Colab_PySpark_Medallion_Mirror.ipynb"

    build_ml_notebook(ml_nb)
    build_colab_pyspark_notebook(spark_nb)
    print(f"Created ML notebook      -> {ml_nb}")
    print(f"Created PySpark notebook -> {spark_nb}")


if __name__ == "__main__":
    main()
