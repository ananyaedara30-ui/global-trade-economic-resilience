# ADR-0001: Polyglot Cloud Storage + DuckDB Medallion Architecture

## Status
Amended by [ADR-0004](0004-aws-s3-and-mongodb-atlas-architecture.md) (2026-12-16) — Azure Blob Storage replaced by Private Amazon S3; mandatory MongoDB Atlas retained.

## Context
This individual portfolio project for **BST-CS4BD-08 (Big Data & Business Intelligence)** integrates two heterogeneous international datasets covering 2020–2024:
1. `CEPII_BACI_Trade_2020_2024.csv` (5.48 MB, 106,400 tabular rows of bilateral-aggregated merchandise trade by HS2 chapter).
2. `World_Bank_WDI_2020_2024.json` (303 KB, 1,085 semi-structured JSON records with sparse macroeconomic indicators).

Two course principles must be balanced:
- **Day 4 (§6.4):** *"Choose tools by data size, not by fashion"* — for datasets `< 5 GB`, DuckDB + Parquet is recommended over running a heavy local Spark cluster (and this workstation has no local Java runtime).
- **Days 5–6 (Parts 1–3):** Demonstrate **polyglot persistence** (choosing a document store for JSON and object storage for immutable files), **separation of storage and compute**, and **FinOps** cost discipline ($0 spend).

## Options Considered
1. **Local CSV/JSON files + pandas only:** Simplest, but does not demonstrate cloud object storage, NoSQL document storage, or columnar Parquet/SQL lakehouse patterns.
2. **Full cloud Databricks + Azure Data Factory + paid cloud warehouse:** Over-engineered for 5.8 MB and risks cloud billing / credit card charges.
3. **Polyglot Cloud Source Layer (MongoDB Atlas M0 Free + Azure Blob Storage Free/Local Fallback) + Local DuckDB Medallion Lakehouse (Parquet) + Colab PySpark Mirror:** Uses the right storage family per data shape, keeps compute fast and $0 locally, and proves Spark scale-out on Colab.

## Decision
We adopt **Option 3**:
- Store semi-structured World Bank WDI JSON documents in **MongoDB Atlas (Free M0 Sandbox, 512 MB, $0/month)**.
- Store immutable `CEPII_BACI_Trade_2020_2024.csv` and the standardized `country_lookup_iso3.csv` lookup table in **Azure Blob Storage** (Free Tier / Azure for Students, with an automatic `STORAGE_MODE=local` fallback so no paid cloud resources are ever required).
- Run the Bronze → Silver/Quarantine → Gold pipeline locally with **DuckDB + Parquet**, and deliver an identical **Colab-ready PySpark** notebook after core requirements are complete.
- Deliver the BI layer **without Streamlit**: export clean Gold tables for **Power BI Desktop / Looker Studio** and generate a self-contained **Plotly HTML** interactive report + static slide charts directly from Gold.
- Keep all credentials in a gitignored `.env` file (never committed to code or shared with external tools).

## Consequences
- **Positive:** Directly maps to every module of `BST-CS4BD-08` (Days 1–7); zero cloud cost; pipeline runs end-to-end in seconds locally and works offline via `STORAGE_MODE=local`.
- **Negative / Risks:** Cloud mode requires one-time free account setup (MongoDB Atlas M0 + Azure Storage). Mitigated by designing `src/utils/config.py` to support seamless switching between `STORAGE_MODE=local` and `STORAGE_MODE=cloud`.
