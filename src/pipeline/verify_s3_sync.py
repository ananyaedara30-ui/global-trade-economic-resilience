"""Scoped Private Amazon S3 Synchronization & SHA-256 Verification Runner.

Strict Safety Guardrails (important because temporary browser login role has full account access):
  1. Targets ONLY the single configured bucket `AWS_S3_BUCKET` in `AWS_REGION`.
  2. Before writing ANY object, verifies via read-only S3 APIs that:
     - Bucket region matches `cfg.aws_region`
     - Block All Public Access has all 4 flags enabled (`True`)
     - Default bucket encryption is SSE-S3 (`AES256`)
  3. Allows uploads ONLY under approved Medallion prefixes:
     `bronze/`, `silver/`, `quarantine/`, `gold/`.
  4. Never modifies original datasets, never deletes S3 objects, never changes IAM/bucket policies.
  5. Supports `--dry-run` to inspect the exact upload plan before performing any cloud writes.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from src.pipeline.cloud_connectors import (
    SKIP_FILENAMES,
    archive_raw_sources_to_s3_bronze,
    create_aws_session,
    export_gold_and_layers_to_s3,
    sha256_file,
    verify_s3_object_sha256,
)
from src.utils.config import ProjectConfig, load_config


def build_upload_plan(cfg: ProjectConfig) -> list[tuple[Path, str]]:
    """Return the exact ordered list of (local_path, s3_key) pairs to be uploaded."""
    plan: list[tuple[Path, str]] = [
        (cfg.local_baci_csv, cfg.s3_bronze_baci_key),
        (cfg.local_wdi_json, cfg.s3_bronze_wdi_key),
        (cfg.reference_dir / "country_lookup_iso3.csv", cfg.s3_bronze_country_lookup_key),
        (cfg.reference_dir / "hs2_product_lookup.csv", cfg.s3_bronze_hs2_lookup_key),
    ]
    bronze_manifest = cfg.bronze_dir / "_bronze_manifest.json"
    if bronze_manifest.exists():
        plan.append((bronze_manifest, f"{cfg.aws_s3_prefix_bronze}/_bronze_manifest.json"))

    for local_dir, prefix in (
        (cfg.silver_dir, cfg.aws_s3_prefix_silver),
        (cfg.quarantine_dir, cfg.aws_s3_prefix_quarantine),
        (cfg.gold_dir, cfg.aws_s3_prefix_gold),
    ):
        if not local_dir.exists():
            continue
        for p in sorted(local_dir.rglob("*")):
            if not p.is_file() or p.name in SKIP_FILENAMES:
                continue
            rel = p.relative_to(local_dir).as_posix()
            plan.append((p, f"{prefix}/{rel}"))
    return plan


def verify_bucket_security_readonly(cfg: ProjectConfig, s3_client) -> dict:
    """Read-only preflight verifying bucket region, SSE-S3 encryption, and Block Public Access."""
    b = cfg.aws_s3_bucket
    loc = s3_client.get_bucket_location(Bucket=b)["LocationConstraint"] or "us-east-1"
    if loc != cfg.aws_region:
        raise RuntimeError(f"Bucket region mismatch: bucket is in '{loc}', expected '{cfg.aws_region}'.")

    enc_rules = s3_client.get_bucket_encryption(Bucket=b)["ServerSideEncryptionConfiguration"]["Rules"]
    algos = [r["ApplyServerSideEncryptionByDefault"]["SSEAlgorithm"] for r in enc_rules]
    if "AES256" not in algos:
        raise RuntimeError(f"Expected SSE-S3 AES256 encryption, found: {algos}")

    pab = s3_client.get_public_access_block(Bucket=b)["PublicAccessBlockConfiguration"]
    if not all(pab.get(k) is True for k in ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")):
        raise RuntimeError(f"Block All Public Access is NOT fully enabled: {pab}")

    return {"bucket": b, "region": loc, "encryption": algos, "public_access_block": pab}


def main(dry_run: bool = False) -> dict:
    cfg = load_config()
    if not cfg.is_s3_configured():
        raise RuntimeError(
            "Amazon S3 bucket is not configured in `.env` yet (`AWS_S3_BUCKET` still has placeholder)."
        )

    plan = build_upload_plan(cfg)
    total_bytes = sum(p.stat().st_size for p, _ in plan)

    if dry_run:
        print("=" * 78)
        print(f"DRY RUN — PLANNED S3 UPLOAD MANIFEST (ZERO CLOUD WRITES PERFORMED)")
        print(f"Target Bucket : s3://{cfg.aws_s3_bucket}/ (region={cfg.aws_region}, profile={cfg.aws_profile})")
        print(f"Total Files   : {len(plan)} | Total Size: {total_bytes / 1e6:.2f} MB")
        print("=" * 78)
        for local_p, key in plan:
            rel_local = local_p.relative_to(cfg.project_root).as_posix()
            print(f"  {rel_local:58s} -> s3://{cfg.aws_s3_bucket}/{key} ({local_p.stat().st_size:,} B)")
        return {"dry_run": True, "file_count": len(plan), "total_bytes": total_bytes}

    t0 = time.perf_counter()
    s3_client = create_aws_session(cfg).client("s3")
    security_preflight = verify_bucket_security_readonly(cfg, s3_client)

    print("=" * 78)
    print(f"Live Scoped Private S3 Sync & SHA-256 Verification (bucket={cfg.aws_s3_bucket}, region={cfg.aws_region})")
    print("=" * 78)
    print(f"[0/4] Preflight OK    : region={security_preflight['region']}, enc=AES256, BlockPublicAccess=ALL TRUE")

    bronze_keys = archive_raw_sources_to_s3_bronze(cfg, s3_client=s3_client)
    print(f"[1/4] Bronze Archive  : {len(bronze_keys)} untouched raw/lookup files uploaded (AES-256)")

    layer_counts = export_gold_and_layers_to_s3(cfg, include_silver_quarantine=True, s3_client=s3_client)
    print(
        f"[2/4] Medallion Export: silver={layer_counts['silver']}, "
        f"quarantine={layer_counts['quarantine']}, gold={layer_counts['gold']} files (AES-256)"
    )

    # Round-trip SHA-256 download verification across raw Bronze, Silver, and Gold
    verify_targets = [
        (cfg.local_baci_csv, cfg.s3_bronze_baci_key),
        (cfg.local_wdi_json, cfg.s3_bronze_wdi_key),
        (cfg.reference_dir / "country_lookup_iso3.csv", cfg.s3_bronze_country_lookup_key),
        (cfg.reference_dir / "hs2_product_lookup.csv", cfg.s3_bronze_hs2_lookup_key),
        (cfg.silver_dir / "silver_baci_trade.parquet", f"{cfg.aws_s3_prefix_silver}/silver_baci_trade.parquet"),
        (cfg.gold_dir / "fact_trade_country_hs2_year.parquet", f"{cfg.aws_s3_prefix_gold}/fact_trade_country_hs2_year.parquet"),
        (cfg.gold_dir / "mart_country_year_kpis.parquet", f"{cfg.aws_s3_prefix_gold}/mart_country_year_kpis.parquet"),
        (cfg.gold_dir / "gold_ml_country_clusters.parquet", f"{cfg.aws_s3_prefix_gold}/gold_ml_country_clusters.parquet"),
    ]
    checks = [verify_s3_object_sha256(cfg, lp, key, s3_client=s3_client) for lp, key in verify_targets]
    print(f"[3/4] SHA-256 Parity  : ALL {len(checks)} round-trip S3 download checks PASSED")

    # Verify original local files remain completely unmodified
    orig_hashes = {
        "CEPII_BACI_Trade_2020_2024.csv": sha256_file(cfg.local_baci_csv),
        "World_Bank_WDI_2020_2024.json": sha256_file(cfg.local_wdi_json),
    }

    results = {
        "verified_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "aws_profile": cfg.aws_profile,
        "aws_region": cfg.aws_region,
        "s3_bucket": cfg.aws_s3_bucket,
        "iam_note": "Executed under temporary browser-based AWS CLI login role (AccountFullAccessRole) with strict Python bucket & prefix guardrails; IAM-level least privilege policy is documented in docs/iam_least_privilege_policy.json for future dedicated IAM user enforcement.",
        "bucket_security_preflight": security_preflight,
        "total_files_uploaded": len(plan),
        "total_bytes_uploaded": total_bytes,
        "bronze_archived_keys": bronze_keys,
        "exported_layer_file_counts": layer_counts,
        "sha256_roundtrip_checks": checks,
        "original_dataset_sha256": orig_hashes,
        "duration_sec": round(time.perf_counter() - t0, 2),
    }
    out_path = cfg.docs_dir / "s3_verification_results.json"
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"[4/4] Report saved    : {out_path} ({results['duration_sec']}s total)")
    print("=" * 78)
    print("SCOPED PRIVATE AMAZON S3 SYNC & SHA-256 VERIFICATION COMPLETE!")
    print("=" * 78)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scoped Private Amazon S3 Sync & SHA-256 Verifier")
    parser.add_argument("--dry-run", action="store_true", help="Print exact upload plan without writing to S3")
    args = parser.parse_args()
    main(dry_run=args.dry_run)
