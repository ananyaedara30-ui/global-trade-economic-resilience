"""Phase 7 Automated Verification Tests (Day 7 ML Extension & Colab PySpark Notebook)."""

from __future__ import annotations

import json

import duckdb
import nbformat
import pytest

from src.utils.config import load_config


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def test_ml_gold_cluster_outputs_and_archetypes(cfg):
    pq = cfg.gold_dir / "gold_ml_country_clusters.parquet"
    csv_bi = cfg.gold_dir / "bi_csv" / "gold_ml_country_clusters.csv"
    png = cfg.project_root / "dashboard" / "charts" / "05_ml_country_trade_clusters.png"
    card = cfg.docs_dir / "ml_model_card.md"
    manifest = json.loads((cfg.gold_dir / "_ml_manifest.json").read_text(encoding="utf-8"))

    for p in (pq, csv_bi, png, card):
        assert p.exists() and p.stat().st_size > 0, f"Missing Phase 7 ML artifact: {p}"

    con = duckdb.connect()
    n_rows, n_clusters, n_null_arch, s19_cnt = con.execute(
        f"""
        SELECT
            COUNT(*),
            COUNT(DISTINCT trade_archetype),
            SUM(CASE WHEN trade_archetype IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN country_iso3 = 'S19' THEN 1 ELSE 0 END)
        FROM read_parquet('{pq.as_posix()}')
        """
    ).fetchone()
    con.close()

    assert n_rows == manifest["clustered_countries"] == 184
    assert n_clusters == 4
    assert n_null_arch == 0
    assert s19_cnt == 0, "S19 (missing WDI macro/internet) must not be silently imputed into ML clusters"


def test_notebooks_are_valid_nbformat_v4(cfg):
    nb_dir = cfg.project_root / "notebooks"
    for fname in (
        "Day7_ML_Country_Trade_Clustering.ipynb",
        "Colab_PySpark_Medallion_Mirror.ipynb",
    ):
        nb_path = nb_dir / fname
        assert nb_path.exists(), f"Missing notebook: {nb_path}"
        with nb_path.open("r", encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        nbformat.validate(nb)
        code_cells = [c for c in nb.cells if c.cell_type == "code"]
        md_cells = [c for c in nb.cells if c.cell_type == "markdown"]
        assert len(code_cells) >= 3
        assert len(md_cells) >= 2
