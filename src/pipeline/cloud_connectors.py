"""Cloud & NoSQL Connectors: Mandatory MongoDB Atlas + Private Amazon S3 (Boto3).

Aligned with page 9 of the BST-CS4BD-08 project guide:
- **MongoDB Atlas (Free M0 Tier, pymongo):** Stores semi-structured World Bank WDI JSON
  documents (`world_bank_wdi_raw`) with a unique compound index on `(country_iso3, year)`
  preventing duplicate documents.
- **Private Amazon S3 (AWS Free Tier, boto3 via AWS CLI named profile):**
  * Archives ALL original raw sources + reference lookups in S3 Bronze (`bronze/...`)
    using SSE-S3 (`AES256`) encryption and Block All Public Access ON.
  * Exports Gold Parquet tables (and Silver/Quarantine layers) back to private S3 (`gold/...`).

Security & FinOps guardrails:
- MongoDB URI comes strictly from gitignored `.env`; never logged.
- Amazon S3 authenticates strictly via AWS CLI named profiles (`~/.aws/credentials`),
  backed by a least-privilege S3-only IAM policy (`docs/iam_least_privilege_policy.json`).
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

import boto3

from src.utils.config import ProjectConfig

SKIP_FILENAMES = {".gitkeep", ".DS_Store", ".gitignore"}


def _require_mongodb(cfg: ProjectConfig) -> str:
    if not cfg.is_mongodb_configured() or not cfg.mongodb_uri:
        raise RuntimeError(
            "MongoDB Atlas is not configured in `.env`. "
            "Set a valid `MONGODB_URI` (see docs/cloud_setup_guide.md) "
            "or run with `STORAGE_MODE=local` for zero-cost offline execution."
        )
    return cfg.mongodb_uri


def _require_s3_bucket(cfg: ProjectConfig) -> str:
    if not cfg.is_s3_configured():
        raise RuntimeError(
            "Amazon S3 bucket is not configured in `.env`. "
            "Set a valid `AWS_S3_BUCKET` (see docs/cloud_setup_guide.md) "
            "or run with `STORAGE_MODE=local` for zero-cost offline execution."
        )
    return cfg.aws_s3_bucket


def create_aws_session(cfg: ProjectConfig) -> boto3.Session:
    """Create a Boto3 session backed by an AWS CLI named profile (no hardcoded keys)."""
    return boto3.Session(profile_name=cfg.aws_profile, region_name=cfg.aws_region)


# ------------------------------------------------------------------------------
# MongoDB Atlas (Mandatory NoSQL Store for World Bank WDI JSON)
# ------------------------------------------------------------------------------
def upload_wdi_json_to_mongodb(
    cfg: ProjectConfig,
    local_json_path: Path,
    collection: Any | None = None,
) -> dict[str, int]:
    """Idempotently upsert World Bank WDI JSON records into MongoDB Atlas.

    Duplicate prevention:
    1. Deduplicates input records by `(country_iso3, year)` in memory.
    2. Creates a unique compound index on `(country_iso3, year)` and executes
       idempotent `UpdateOne(..., upsert=True)` operations so repeated runs
       never create duplicate documents.
    """
    import certifi
    from pymongo import MongoClient, UpdateOne

    with local_json_path.open("r", encoding="utf-8") as f:
        records: list[dict[str, Any]] = json.load(f)

    deduped: dict[tuple[str, int], dict[str, Any]] = {}
    for rec in records:
        iso = str(rec["country_iso3"]).strip().upper()
        yr = int(rec["year"])
        clean = {**rec, "country_iso3": iso, "year": yr}
        deduped[(iso, yr)] = clean

    client = None
    try:
        if collection is None:
            uri = _require_mongodb(cfg)
            client = MongoClient(
                uri,
                serverSelectionTimeoutMS=10_000,
                tlsCAFile=certifi.where(),
            )
            coll = client[cfg.mongodb_db_name][cfg.mongodb_wdi_collection]
        else:
            coll = collection

        coll.create_index([("country_iso3", 1), ("year", 1)], unique=True)
        ops = [
            UpdateOne(
                {"country_iso3": rec["country_iso3"], "year": rec["year"]},
                {"$set": rec},
                upsert=True,
            )
            for rec in deduped.values()
        ]
        if ops:
            coll.bulk_write(ops, ordered=False)
        stored_total = int(coll.count_documents({}))
        return {
            "input_records": len(records),
            "uploaded_unique": len(deduped),
            "duplicates_prevented": len(records) - len(deduped),
            "stored_documents": stored_total,
        }
    finally:
        if client is not None:
            client.close()


def download_wdi_json_from_mongodb(
    cfg: ProjectConfig,
    destination_json: Path,
    collection: Any | None = None,
) -> int:
    """Extract World Bank WDI documents from MongoDB Atlas into Bronze JSON.

    Excludes MongoDB's internal `_id` field and sorts deterministically by
    `(country_iso3, year)` for reproducible Bronze snapshots.
    """
    from pymongo import MongoClient
    import certifi

    client = None
    try:
        if collection is None:
            uri = _require_mongodb(cfg)
            client = MongoClient(
                uri,
                serverSelectionTimeoutMS=10_000,
                tlsCAFile=certifi.where(),
            )
            coll = client[cfg.mongodb_db_name][cfg.mongodb_wdi_collection]
        else:
            coll = collection

        cursor = coll.find({}, {"_id": 0})
        if not isinstance(cursor, list) and hasattr(cursor, "sort"):
            cursor = cursor.sort([("country_iso3", 1), ("year", 1)])
        docs = list(cursor)
    finally:
        if client is not None:
            client.close()

    if not docs:
        raise RuntimeError(
            f"MongoDB collection '{cfg.mongodb_db_name}.{cfg.mongodb_wdi_collection}' is empty. "
            "Run `python -m src.pipeline.seed_cloud` first."
        )

    docs.sort(key=lambda r: (str(r["country_iso3"]), int(r["year"])))
    destination_json.parent.mkdir(parents=True, exist_ok=True)
    with destination_json.open("w", encoding="utf-8") as f:
        json.dump(docs, f, indent=2, ensure_ascii=False)
    return len(docs)


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest for cryptographic upload/download verification."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ------------------------------------------------------------------------------
# Private Amazon S3 (Boto3 — Raw Archive in S3 Bronze + Gold Parquet Export)
# ------------------------------------------------------------------------------
ALLOWED_S3_PREFIXES = ("bronze/", "silver/", "quarantine/", "gold/")


def _assert_safe_s3_key(s3_key: str) -> None:
    """Enforce application-level prefix guardrail: allow writes ONLY to approved Medallion prefixes."""
    normalized = s3_key.lstrip("/")
    if ".." in normalized or not normalized.startswith(ALLOWED_S3_PREFIXES):
        raise ValueError(
            f"Blocked S3 key '{s3_key}': writes are restricted strictly to {ALLOWED_S3_PREFIXES}."
        )


def upload_file_to_s3(
    cfg: ProjectConfig,
    local_path: Path,
    s3_key: str,
    s3_client: Any | None = None,
) -> int:
    """Upload a local file to private Amazon S3 with SSE-S3 (AES-256) & SHA-256 metadata."""
    bucket = _require_s3_bucket(cfg)
    _assert_safe_s3_key(s3_key)
    client = s3_client or create_aws_session(cfg).client("s3")
    file_hash = sha256_file(local_path)
    client.upload_file(
        Filename=str(local_path),
        Bucket=bucket,
        Key=s3_key,
        ExtraArgs={
            "ServerSideEncryption": "AES256",
            "Metadata": {"sha256": file_hash},
        },
    )
    return local_path.stat().st_size


def download_file_from_s3(
    cfg: ProjectConfig,
    s3_key: str,
    destination_path: Path,
    s3_client: Any | None = None,
) -> int:
    """Download a private object from Amazon S3 to a local destination path."""
    bucket = _require_s3_bucket(cfg)
    client = s3_client or create_aws_session(cfg).client("s3")
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    client.download_file(Bucket=bucket, Key=s3_key, Filename=str(destination_path))
    return destination_path.stat().st_size


def verify_s3_object_sha256(
    cfg: ProjectConfig,
    local_path: Path,
    s3_key: str,
    s3_client: Any | None = None,
) -> dict[str, Any]:
    """Download an S3 object into a temporary path and verify exact SHA-256 match."""
    expected = sha256_file(local_path)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_dl = Path(tmpdir) / local_path.name
        download_file_from_s3(cfg, s3_key, tmp_dl, s3_client=s3_client)
        actual = sha256_file(tmp_dl)
    if actual != expected:
        raise ValueError(
            f"SHA-256 mismatch for s3://{cfg.aws_s3_bucket}/{s3_key}: "
            f"expected {expected[:12]}, got {actual[:12]}"
        )
    return {
        "s3_key": s3_key,
        "sha256": actual,
        "bytes": local_path.stat().st_size,
        "verified": True,
    }


def sync_directory_to_s3(
    cfg: ProjectConfig,
    local_dir: Path,
    s3_prefix: str,
    s3_client: Any | None = None,
) -> list[str]:
    """Recursively upload all data files in `local_dir` to private S3 (AES-256)."""
    if not local_dir.exists():
        return []
    client = s3_client or create_aws_session(cfg).client("s3")
    uploaded_keys: list[str] = []
    prefix = s3_prefix.strip("/")
    for path in sorted(local_dir.rglob("*")):
        if not path.is_file() or path.name in SKIP_FILENAMES:
            continue
        rel = path.relative_to(local_dir).as_posix()
        key = f"{prefix}/{rel}" if prefix else rel
        upload_file_to_s3(cfg, path, key, s3_client=client)
        uploaded_keys.append(key)
    return uploaded_keys


def archive_raw_sources_to_s3_bronze(
    cfg: ProjectConfig, s3_client: Any | None = None
) -> list[str]:
    """Archive ALL original raw sources + lookups in private S3 Bronze (`bronze/...`)."""
    client = s3_client or create_aws_session(cfg).client("s3")
    assets = [
        (cfg.local_baci_csv, cfg.s3_bronze_baci_key),
        (cfg.local_wdi_json, cfg.s3_bronze_wdi_key),
        (cfg.reference_dir / "country_lookup_iso3.csv", cfg.s3_bronze_country_lookup_key),
        (cfg.reference_dir / "hs2_product_lookup.csv", cfg.s3_bronze_hs2_lookup_key),
    ]
    uploaded: list[str] = []
    for local_path, s3_key in assets:
        if not local_path.exists():
            raise FileNotFoundError(f"Missing required source file for S3 Bronze archive: {local_path}")
        upload_file_to_s3(cfg, local_path, s3_key, s3_client=client)
        uploaded.append(s3_key)
    return uploaded


def export_gold_and_layers_to_s3(
    cfg: ProjectConfig,
    include_silver_quarantine: bool = True,
    s3_client: Any | None = None,
) -> dict[str, int]:
    """Export Gold Parquet (plus Bronze manifest & optional Silver/Quarantine) to private S3."""
    client = s3_client or create_aws_session(cfg).client("s3")
    counts: dict[str, int] = {}

    bronze_manifest = cfg.bronze_dir / "_bronze_manifest.json"
    if bronze_manifest.exists():
        upload_file_to_s3(
            cfg, bronze_manifest, f"{cfg.aws_s3_prefix_bronze}/_bronze_manifest.json", s3_client=client
        )

    if include_silver_quarantine:
        counts["silver"] = len(
            sync_directory_to_s3(cfg, cfg.silver_dir, cfg.aws_s3_prefix_silver, s3_client=client)
        )
        counts["quarantine"] = len(
            sync_directory_to_s3(
                cfg, cfg.quarantine_dir, cfg.aws_s3_prefix_quarantine, s3_client=client
            )
        )

    counts["gold"] = len(
        sync_directory_to_s3(cfg, cfg.gold_dir, cfg.aws_s3_prefix_gold, s3_client=client)
    )
    return counts
