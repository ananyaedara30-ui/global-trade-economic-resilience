"""Live MongoDB Atlas Connection Test, Upload, Idempotency & Data Parity Verifier.

Completes ONLY MongoDB Atlas tasks (does NOT touch AWS S3, DuckDB pipeline,
dashboard, ML model, or original datasets):
  1. Tests live connection to MongoDB Atlas via PyMongo (`ping`) without logging credentials.
  2. Uploads `World_Bank_WDI_2020_2024.json` into `ananya_big_data_trade.world_bank_wdi_raw`
     with a unique compound index on `(country_iso3, year)` and idempotent upserts.
  3. Verifies exact document count (1,085), distinct economies (217), and years (2020–2024).
  4. Downloads all documents back (excluding `_id`) and verifies 100% field-by-field
     value and null-value parity against the untouched local JSON dataset.
  5. Re-runs the upload a SECOND time to prove zero duplicate documents are created.
  6. Writes a credential-free verification JSON summary to `docs/mongodb_verification_results.json`.
"""

from __future__ import annotations

import json
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import certifi
from pymongo import MongoClient

from src.pipeline.cloud_connectors import (
    download_wdi_json_from_mongodb,
    upload_wdi_json_to_mongodb,
)
from src.utils.config import load_config


def main() -> dict:
    cfg = load_config()
    if not cfg.is_mongodb_configured() or not cfg.mongodb_uri:
        raise RuntimeError(
            "MongoDB Atlas password is not configured yet in `.env`.\n"
            "Run `python -m src.utils.configure_mongodb_password` in your Terminal first."
        )

    print("=" * 72)
    print("Live MongoDB Atlas Connection, Upload & Verification (No AWS S3 Calls)")
    print("=" * 72)
    print(f"Database   : {cfg.mongodb_db_name}")
    print(f"Collection : {cfg.mongodb_wdi_collection}")
    print(f"Source     : {cfg.local_wdi_json.name} (read-only)")
    print(f"StorageMode: {cfg.storage_mode} (preserved as local)")

    # 1. Test live connection via ping (never print URI!)
    t0 = time.perf_counter()
    client = MongoClient(
        cfg.mongodb_uri,
        serverSelectionTimeoutMS=15_000,
        tlsCAFile=certifi.where(),
    )
    try:
        ping_resp = client.admin.command("ping")
        ping_ms = round((time.perf_counter() - t0) * 1000, 1)
        assert ping_resp.get("ok") == 1.0, f"Unexpected ping response: {ping_resp}"
        print(f"[1/6] Connection ping     : OK ({ping_ms} ms)")

        # 2. First idempotent upload + unique compound index creation
        t_up1 = time.perf_counter()
        upload_1 = upload_wdi_json_to_mongodb(cfg, cfg.local_wdi_json)
        up1_sec = round(time.perf_counter() - t_up1, 2)
        print(
            f"[2/6] First upload        : {upload_1['uploaded_unique']:,} upserted "
            f"| stored={upload_1['stored_documents']:,} ({up1_sec}s)"
        )

        # 3. Verify unique compound index, document count, distinct countries, years
        coll = client[cfg.mongodb_db_name][cfg.mongodb_wdi_collection]
        indexes = coll.index_information()
        unique_compound_index = None
        for idx_name, idx_meta in indexes.items():
            if idx_meta.get("key") == [("country_iso3", 1), ("year", 1)] and idx_meta.get("unique") is True:
                unique_compound_index = idx_name
                break
        assert unique_compound_index is not None, f"Missing unique (country_iso3, year) index: {indexes}"

        doc_count = coll.count_documents({})
        distinct_countries = sorted(coll.distinct("country_iso3"))
        distinct_years = sorted(coll.distinct("year"))

        assert doc_count == 1085, f"Expected 1,085 documents, got {doc_count}"
        assert len(distinct_countries) == 217, f"Expected 217 economies, got {len(distinct_countries)}"
        assert distinct_years == [2020, 2021, 2022, 2023, 2024], f"Unexpected years: {distinct_years}"
        print(
            f"[3/6] Coverage & Index    : {doc_count:,} docs | {len(distinct_countries)} economies "
            f"| years={distinct_years} | unique index='{unique_compound_index}'"
        )

        # 4. Exact value & null parity check against untouched local JSON
        original = json.loads(cfg.local_wdi_json.read_text(encoding="utf-8"))
        orig_sorted = sorted(original, key=lambda r: (str(r["country_iso3"]), int(r["year"])))

        with tempfile.TemporaryDirectory() as tmpdir:
            roundtrip_path = Path(tmpdir) / "mongodb_roundtrip_wdi.json"
            n_dl = download_wdi_json_from_mongodb(cfg, roundtrip_path)
            downloaded = json.loads(roundtrip_path.read_text(encoding="utf-8"))

        assert n_dl == 1085 and len(downloaded) == 1085
        assert all("_id" not in d for d in downloaded)
        assert downloaded == orig_sorted, "Mismatch detected between MongoDB documents and local WDI JSON!"

        null_counts = {
            field: sum(1 for r in downloaded if r.get(field) is None)
            for field in orig_sorted[0].keys()
        }
        assert null_counts["gdp_current_usd"] == 52
        assert null_counts["gdp_per_capita_usd"] == 52
        assert null_counts["internet_users_pct"] == 176
        print(
            f"[4/6] Value & Null Parity : EXACT MATCH (100% of 1,085 docs & nulls preserved: "
            f"GDP nulls={null_counts['gdp_current_usd']}, Internet nulls={null_counts['internet_users_pct']})"
        )

        # 5. Re-run upload a SECOND time to prove zero duplicates are created
        t_up2 = time.perf_counter()
        upload_2 = upload_wdi_json_to_mongodb(cfg, cfg.local_wdi_json)
        up2_sec = round(time.perf_counter() - t_up2, 2)
        doc_count_after_2 = coll.count_documents({})
        assert doc_count_after_2 == 1085, f"Duplicates created! Count became {doc_count_after_2}"
        print(
            f"[5/6] Second upload test  : PASS — count stayed exactly {doc_count_after_2:,} "
            f"(0 duplicates created, {up2_sec}s)"
        )
    finally:
        client.close()

    # 6. Write safe, credential-free verification summary
    results = {
        "verified_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cluster_name": "AnanyaCluster",
        "tier": "M0 Free",
        "cloud_provider_region": "AWS eu-central-1 (Frankfurt)",
        "database": cfg.mongodb_db_name,
        "collection": cfg.mongodb_wdi_collection,
        "storage_mode_preserved": cfg.storage_mode,
        "ping_ms": ping_ms,
        "unique_compound_index": unique_compound_index,
        "document_count_after_first_upload": doc_count,
        "document_count_after_second_upload": doc_count_after_2,
        "duplicates_created_on_rerun": doc_count_after_2 - doc_count,
        "distinct_economies": len(distinct_countries),
        "years_covered": distinct_years,
        "exact_value_and_null_parity": True,
        "preserved_null_counts": null_counts,
        "upload_durations_sec": {"first_run": up1_sec, "second_run": up2_sec},
    }
    out_path = cfg.docs_dir / "mongodb_verification_results.json"
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"[6/6] Verification report : saved (credential-free) -> {out_path}")
    print("=" * 72)
    print("ALL LIVE MONGODB ATLAS VERIFICATION CHECKS PASSED!")
    print("=" * 72)
    return results


if __name__ == "__main__":
    main()
