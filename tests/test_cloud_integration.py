"""Cloud Integration Tests: MongoDB Atlas + Private Amazon S3 (Parity, Duplicates, IAM).

Tests cloud connectors deterministically offline (zero AWS/MongoDB billing) using
stateful in-memory fakes that enforce real MongoDB unique-index upsert semantics
and Boto3 S3 SSE-S3 encryption headers:
  1. MongoDB Atlas duplicate prevention on `(country_iso3, year)` across repeated & duplicate loads
  2. MongoDB Atlas exact 1,085-record data parity (preserving floats, ints, and None nulls)
  3. Private Amazon S3 Bronze archival of ALL original raw sources + lookups with AES-256 encryption
  4. Private Amazon S3 Gold Parquet + Silver/Quarantine export & SHA-256 byte parity
  5. Least-privilege S3-only IAM policy & credential-hygiene verification
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from src.pipeline.cloud_connectors import (
    archive_raw_sources_to_s3_bronze,
    download_file_from_s3,
    download_wdi_json_from_mongodb,
    export_gold_and_layers_to_s3,
    upload_wdi_json_to_mongodb,
    verify_s3_object_sha256,
)
from src.utils.config import load_config


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class FakeMongoCollection:
    """Stateful in-memory MongoDB collection enforcing unique `(country_iso3, year)` index."""

    def __init__(self) -> None:
        self.indexes: list[tuple[list[tuple[str, int]], bool]] = []
        self.docs: dict[tuple[str, int], dict] = {}

    def create_index(self, keys, unique: bool = False):
        self.indexes.append((list(keys), unique))

    def bulk_write(self, ops, ordered: bool = False):
        for op in ops:
            flt = op._filter
            doc = dict(op._doc["$set"])
            pk = (flt["country_iso3"], int(flt["year"]))
            self.docs[pk] = {"_id": f"{pk[0]}_{pk[1]}", **doc}

    def count_documents(self, query: dict) -> int:
        return len(self.docs)

    def find(self, query: dict, projection: dict | None = None):
        exclude_id = bool(projection and projection.get("_id") == 0)
        results = []
        for doc in self.docs.values():
            copy = dict(doc)
            if exclude_id:
                copy.pop("_id", None)
            results.append(copy)
        return results


class FakeS3Client:
    """Stateful in-memory Boto3 S3 client capturing bytes and SSE-S3 encryption headers."""

    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}
        self.extra_args: dict[tuple[str, str], dict] = {}

    def upload_file(self, Filename: str, Bucket: str, Key: str, ExtraArgs: dict | None = None):
        self.objects[(Bucket, Key)] = Path(Filename).read_bytes()
        self.extra_args[(Bucket, Key)] = dict(ExtraArgs or {})

    def download_file(self, Bucket: str, Key: str, Filename: str):
        if (Bucket, Key) not in self.objects:
            raise KeyError(f"Missing S3 object s3://{Bucket}/{Key}")
        Path(Filename).write_bytes(self.objects[(Bucket, Key)])


@pytest.fixture
def cloud_cfg():
    base = load_config()
    return replace(
        base,
        storage_mode="cloud",
        aws_s3_bucket="ananya-big-data-trade-portfolio-test",
        mongodb_uri="mongodb+srv://mock-unit-test.example.invalid/",
    )


def test_mongodb_wdi_duplicate_prevention_and_exact_parity(cloud_cfg, tmp_path):
    coll = FakeMongoCollection()

    # 1. First upload of all 1,085 real World Bank WDI records
    stats_1 = upload_wdi_json_to_mongodb(cloud_cfg, cloud_cfg.local_wdi_json, collection=coll)
    assert stats_1["input_records"] == 1085
    assert stats_1["uploaded_unique"] == 1085
    assert stats_1["stored_documents"] == 1085
    assert ([("country_iso3", 1), ("year", 1)], True) in coll.indexes

    # 2. Second identical upload -> idempotent upsert, zero duplicates added
    stats_2 = upload_wdi_json_to_mongodb(cloud_cfg, cloud_cfg.local_wdi_json, collection=coll)
    assert stats_2["stored_documents"] == 1085

    # 3. Upload a file with deliberate duplicate (country_iso3, year) rows
    original_records = json.loads(cloud_cfg.local_wdi_json.read_text(encoding="utf-8"))
    dup_file = tmp_path / "wdi_with_dups.json"
    dup_file.write_text(json.dumps(original_records + original_records[:25]), encoding="utf-8")
    stats_3 = upload_wdi_json_to_mongodb(cloud_cfg, dup_file, collection=coll)
    assert stats_3["input_records"] == 1110
    assert stats_3["duplicates_prevented"] == 25
    assert stats_3["stored_documents"] == 1085

    # 4. Round-trip download from MongoDB -> exact 1,085-record data parity (no _id leaked)
    out_json = tmp_path / "downloaded_wdi.json"
    n_out = download_wdi_json_from_mongodb(cloud_cfg, out_json, collection=coll)
    assert n_out == 1085

    downloaded = json.loads(out_json.read_text(encoding="utf-8"))
    orig_sorted = sorted(original_records, key=lambda r: (r["country_iso3"], int(r["year"])))
    assert len(downloaded) == len(orig_sorted)
    assert all("_id" not in rec for rec in downloaded)
    assert downloaded == orig_sorted


def test_s3_bronze_archive_and_gold_export_parity(cloud_cfg, tmp_path):
    s3 = FakeS3Client()
    bucket = cloud_cfg.aws_s3_bucket

    # 1. Archive ALL original raw sources + lookups in S3 Bronze
    bronze_keys = archive_raw_sources_to_s3_bronze(cloud_cfg, s3_client=s3)
    expected_bronze = [
        "bronze/CEPII_BACI_Trade_2020_2024.csv",
        "bronze/World_Bank_WDI_2020_2024.json",
        "bronze/country_lookup_iso3.csv",
        "bronze/hs2_product_lookup.csv",
    ]
    assert bronze_keys == expected_bronze

    # Every S3 object must enforce AES-256 Server-Side Encryption & SHA-256 metadata (zero public ACLs)
    for k in expected_bronze:
        assert s3.extra_args[(bucket, k)]["ServerSideEncryption"] == "AES256"
        assert len(s3.extra_args[(bucket, k)]["Metadata"]["sha256"]) == 64

    # Round-trip S3 download matches original BACI CSV & WDI JSON SHA-256 byte-for-byte
    dl_baci = tmp_path / "baci_from_s3.csv"
    dl_wdi = tmp_path / "wdi_from_s3.json"
    download_file_from_s3(cloud_cfg, cloud_cfg.s3_bronze_baci_key, dl_baci, s3_client=s3)
    download_file_from_s3(cloud_cfg, cloud_cfg.s3_bronze_wdi_key, dl_wdi, s3_client=s3)
    assert _sha256(dl_baci) == _sha256(cloud_cfg.local_baci_csv)
    assert _sha256(dl_wdi) == _sha256(cloud_cfg.local_wdi_json)

    # Built-in verify_s3_object_sha256 helper passes
    v_res = verify_s3_object_sha256(cloud_cfg, cloud_cfg.local_baci_csv, cloud_cfg.s3_bronze_baci_key, s3_client=s3)
    assert v_res["verified"] is True

    # 2. Export Gold Parquet (plus Silver & Quarantine) back to Private S3
    counts = export_gold_and_layers_to_s3(cloud_cfg, s3_client=s3)
    assert counts["gold"] >= 15  # 8 Star/Mart Parquets + 5 Hive partitions + ML + manifests + BI CSVs
    assert counts["silver"] >= 2
    assert counts["quarantine"] >= 2
    assert (bucket, "gold/fact_trade_country_hs2_year.parquet") in s3.objects
    assert (bucket, "gold/mart_country_year_kpis.parquet") in s3.objects
    assert (bucket, "gold/gold_ml_country_clusters.parquet") in s3.objects
    assert all(
        args["ServerSideEncryption"] == "AES256"
        for args in s3.extra_args.values()
    )


def test_least_privilege_iam_policy_and_credential_hygiene():
    cfg = load_config()
    policy_path = cfg.docs_dir / "iam_least_privilege_policy.json"
    policy = json.loads(policy_path.read_text(encoding="utf-8"))

    assert policy["Version"] == "2012-10-17"
    all_actions = []
    all_resources = []
    for stmt in policy["Statement"]:
        assert stmt["Effect"] == "Allow"
        actions = stmt["Action"] if isinstance(stmt["Action"], list) else [stmt["Action"]]
        resources = stmt["Resource"] if isinstance(stmt["Resource"], list) else [stmt["Resource"]]
        all_actions.extend(actions)
        all_resources.extend(resources)

    # Strictly S3-only, no wildcards, no DynamoDB or admin actions
    assert all(a.startswith("s3:") for a in all_actions)
    assert "*" not in all_resources
    assert not any("dynamodb" in a.lower() for a in all_actions)

    # .env.example must never ask for raw AWS secret keys
    env_example = (cfg.project_root / ".env.example").read_text(encoding="utf-8")
    assert "AWS_ACCESS_KEY_ID=" not in env_example
    assert "AWS_SECRET_ACCESS_KEY=" not in env_example
    assert "AWS_PROFILE=" in env_example
    assert "MONGODB_URI=" in env_example

    # Local fallback config summary must never expose MongoDB URI or AWS secrets
    summary = cfg.safe_summary()
    assert summary["storage_mode"] == "local"
    assert "mongodb_uri" not in summary
