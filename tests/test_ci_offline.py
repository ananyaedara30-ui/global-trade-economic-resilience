"""Offline CI Test Suite (Runs in GitHub Actions Without Raw Datasets or Cloud Secrets).

Verifies repository security, IAM least-privilege rules, Power BI JSON theme,
notebook validity, editable PPTX integrity, secret-free tracked files, and
synthetic quarantine/reconciliation logic cleanly in any clean CI environment.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import nbformat
from pptx import Presentation

from src.utils.config import PROJECT_ROOT


def test_ci_gitignore_and_env_template_security():
    gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in (".env", ".venv/", "*.csv", "*.json", "*.parquet", "!docs/**/*.json", "!powerbi/**/*.json"):
        assert pattern in gitignore

    env_ex = (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
    assert "STORAGE_MODE=local" in env_ex
    assert "AWS_ACCESS_KEY_ID=" not in env_ex
    assert "AWS_SECRET_ACCESS_KEY=" not in env_ex
    assert "MONGODB_URI=mongodb+srv://<username>:<password>" in env_ex


def test_ci_iam_policy_and_powerbi_theme_valid():
    policy = json.loads((PROJECT_ROOT / "docs" / "iam_least_privilege_policy.json").read_text(encoding="utf-8"))
    assert policy["Version"] == "2012-10-17"
    for stmt in policy["Statement"]:
        actions = stmt["Action"] if isinstance(stmt["Action"], list) else [stmt["Action"]]
        resources = stmt["Resource"] if isinstance(stmt["Resource"], list) else [stmt["Resource"]]
        assert all(a.startswith("s3:") for a in actions)
        assert "*" not in resources

    theme = json.loads((PROJECT_ROOT / "powerbi" / "global_trade_theme.json").read_text(encoding="utf-8"))
    assert "dataColors" in theme and len(theme["dataColors"]) >= 8


def test_ci_notebooks_and_pptx_valid():
    for nb_name in ("Day7_ML_Country_Trade_Clustering.ipynb", "Colab_PySpark_Medallion_Mirror.ipynb"):
        with (PROJECT_ROOT / "notebooks" / nb_name).open("r", encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
        nbformat.validate(nb)

    pptx_path = PROJECT_ROOT / "presentation" / "Ananya_Edara_Global_Trade_Presentation.pptx"
    prs = Presentation(str(pptx_path))
    assert len(prs.slides) == 10
    assert all(slide.has_notes_slide and len(slide.notes_slide.notes_text_frame.text.strip()) > 40 for slide in prs.slides)


def test_ci_synthetic_duckdb_quarantine_and_sum_over_sum():
    con = duckdb.connect()
    row = con.execute(
        """
        WITH sample AS (
            SELECT 'DEU' AS iso, 2024 AS yr, 1500.0 AS trd, 4500.0 AS gdp, TRUE AS valid_gdp
            UNION ALL
            SELECT 'ABW', 2024, 2.0, 4.0, TRUE
            UNION ALL
            SELECT 'S19', 2024, 900.0, NULL, FALSE
        )
        SELECT
            ROUND(100.0 * SUM(CASE WHEN valid_gdp THEN trd ELSE 0 END) / SUM(gdp), 2) AS sum_over_sum,
            ROUND(AVG(100.0 * trd / gdp), 2) AS biased_avg
        FROM sample
        """
    ).fetchone()
    con.close()
    assert row[0] == 33.35
    assert row[1] == 41.67
    assert row[0] != row[1]


def test_ci_zero_embedded_secrets_in_tracked_files():
    """Scan all tracked text/code/doc/notebook files (excluding gitignored .env) for leaked credentials."""
    patterns = [
        re.compile(r"mongodb\+srv://[^<\{\s:]+:(?!<|\{)[^@\s]+@", re.I),
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY"),
    ]
    skip_dirs = {".venv", "__pycache__", ".pytest_cache", ".git", "data"}
    text_exts = {".py", ".md", ".json", ".ipynb", ".yml", ".yaml", ".dax", ".pq", ".mmd", ".ini", ".txt", ".example"}

    hits = []
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.name in {".env", ".env.local"}:
            continue
        if path.suffix.lower() not in text_exts:
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        for pat in patterns:
            if pat.search(content):
                hits.append(f"{path.relative_to(PROJECT_ROOT)} matched {pat.pattern}")

    assert hits == [], f"Potential secrets found in tracked files: {hits}"
