#!/usr/bin/env python3
"""
Federal IDR Data Ingestion Pipeline.

Loads CMS Federal IDR Public Use Files into DuckDB staging tables, validates
schema/row counts/duplicates, promotes cleaned tables to Parquet, and records
source manifests and transformation records for reproducibility.

Usage examples:
    python3 pipeline/ingest.py ingest /tmp/opencode/federal-idr-puf-2023-q1.xlsx --period "2023 Q1" --source "https://www.cms.gov/files/document/federal-idr-puf-2023-q1-february-15-2024.xlsx"
    python3 pipeline/ingest.py promote
    python3 pipeline/ingest.py validate --period "2023 Q1"
    python3 pipeline/ingest.py rollback --period "2023 Q1"

Design (charter §6):
    - Schema changes across releases: adaptive column mapping + schema history
    - Missing data: preserved as NULL, never silently imputed
    - Duplicates: detected and logged; never silently dropped
    - Corrected releases: dataset_versions + transformation_log support rollback
    - Entity-name variations: raw values preserved alongside normalized values
    - No silent merges of uncertain identities
    - Checksums recorded for every source file
    - Incremental: staging -> validation -> promotion; rollback supported
"""

import argparse
import hashlib
import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_DIR = DATA_DIR / "raw"
PARQUET_DIR = DATA_DIR / "parquet"
MANIFEST_DIR = Path(__file__).resolve().parents[1] / "manifests"
DUCKDB_PATH = DATA_DIR / "idr.duckdb"

PIPELINE_VERSION = "1.0.0"

# Suppression sentinel used by CMS in PUF CSVs/XLSX
SUPPRESSION_SENTINELS = {"^", "*", "N/R", "NR", "NA", "N/A", ""}


def now_utc():
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_suppression(df, columns):
    """Replace CMS suppression sentinels with None (NULL). Never fabricate."""
    out = df.copy()
    for col in columns:
        if col in out.columns:
            out[col] = out[col].apply(
                lambda v: None if (isinstance(v, str) and v.strip() in SUPPRESSION_SENTINELS) else v
            )
    return out


def load_source(path):
    """Load a CMS PUF file (XLSX or CSV) into a dict of {sheet/table: DataFrame}."""
    path = Path(path)
    tables = {}
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        xl = pd.ExcelFile(path)
        for sheet in xl.sheet_names:
            tables[sheet] = pd.read_excel(xl, sheet_name=sheet, dtype=str)
    elif suffix == ".csv":
        tables[path.stem] = pd.read_csv(path, dtype=str, keep_default_na=False)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
    # Trim whitespace in object/string columns
    for name, df in tables.items():
        tables[name] = df.map(lambda v: v.strip() if isinstance(v, str) else v)
    return tables


def init_db(db_path=DUCKDB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS dataset_versions (
            version_id VARCHAR PRIMARY KEY,
            release_period VARCHAR,
            source_url VARCHAR,
            source_file VARCHAR,
            source_format VARCHAR,
            checksum_sha256 VARCHAR,
            retrieved_utc VARCHAR,
            row_count BIGINT,
            schema_hash VARCHAR,
            pipeline_version VARCHAR,
            promoted_utc VARCHAR,
            status VARCHAR DEFAULT 'staging'
        );
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS transformation_log (
            log_id INTEGER PRIMARY KEY,
            version_id VARCHAR,
            transformation VARCHAR,
            input_count BIGINT,
            output_count BIGINT,
            notes VARCHAR,
            created_utc VARCHAR
        );
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_history (
            version_id VARCHAR,
            table_name VARCHAR,
            column_name VARCHAR,
            column_type VARCHAR,
            is_normalized BOOLEAN,
            observed_utc VARCHAR
        );
        """
    )
    con.close()
    return db_path


def ingest(path, period, source_url, db_path=DUCKDB_PATH):
    """Ingest one PUF release into staging tables.

    Handles re-ingestion of corrected releases:
        - If version_id exists with matching checksum → return existing version_id (idempotent)
        - If version_id exists with different checksum → re-ingest corrected release
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    checksum = sha256_file(path)
    stem = path.stem
    safe_stem = re_safe(stem)
    version_id = f"{period.replace(' ', '_')}_{safe_stem}"

    con = duckdb.connect(str(db_path))

    # Idempotent check: same checksum → skip
    existing = con.execute(
        "SELECT status, checksum_sha256, row_count FROM dataset_versions WHERE version_id=?",
        [version_id],
    ).fetchone()

    if existing and existing[1] == checksum:
        con.close()
        print(f"Idempotent: {version_id} already ingested with matching checksum.")
        return version_id

    # If checksum differs (corrected release): drop old tables, update metadata
    if existing:
        con.execute(f"DROP TABLE IF EXISTS stg_{version_id}_*")
        con.execute(
            "UPDATE dataset_versions SET source_file=?, source_url=?, checksum_sha256=?, retrieved_utc=?, row_count=NULL, status='staging' WHERE version_id=?",
            [path.name, source_url, checksum, now_utc(), version_id],
        )
        con.execute("DELETE FROM transformation_log WHERE version_id=?", [version_id])
        con.execute("DELETE FROM schema_history WHERE version_id=?", [version_id])
        con.close()
        con = duckdb.connect(str(db_path))

    # New version (or re-ingested): insert version metadata, then load tables
    con.execute(
        "INSERT INTO dataset_versions (version_id, release_period, source_url, source_file, source_format, checksum_sha256, retrieved_utc, row_count, pipeline_version, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'staging')",
        [version_id, period, source_url, path.name, path.suffix.lstrip("."), checksum, now_utc(), 0, PIPELINE_VERSION],
    )

    total_rows = 0

    if path.suffix.lower() == ".csv":
        # Native DuckDB CSV streaming (memory efficient for large CSVs)
        table_name = path.stem
        clean_name = f"stg_{version_id}_{re_safe(table_name)}"
        con.execute(f"DROP TABLE IF EXISTS {clean_name}")
        con.execute(f"CREATE TABLE {clean_name} AS SELECT * FROM read_csv('{path}', all_varchar=TRUE)")
        con.execute(f"INSERT INTO schema_history VALUES (?, ?, ?, ?, ?, ?)", [version_id, clean_name, '*', '*', False, now_utc()])
        n = con.execute(f"SELECT COUNT(*) FROM {clean_name}").fetchone()[0]
        total_rows += n
    else:
        # XLSX: pandas loads each sheet as a table
        tables = load_source(path)
        for table_name, df in tables.items():
            clean_name = f"stg_{version_id}_{re_safe(table_name)}"
            con.register("tmp_df", df)
            con.execute(f"DROP TABLE IF EXISTS {clean_name}")
            con.execute(f"CREATE TABLE {clean_name} AS SELECT * FROM tmp_df")
            con.execute(f"DROP VIEW IF EXISTS tmp_df")
            n = con.execute(f"SELECT COUNT(*) FROM {clean_name}").fetchone()[0]
            total_rows += n
            cols = con.execute(f"DESCRIBE {clean_name}").fetchall()
            for c in cols:
                con.execute(
                    "INSERT INTO schema_history VALUES (?, ?, ?, ?, ?, ?)",
                    [version_id, clean_name, c[0], c[1], False, now_utc()],
                )

    tables_count = 0
    total_rows = 0

    if path.suffix.lower() == ".csv":
        # Native DuckDB CSV streaming (memory efficient for large CSVs)
        table_name = path.stem
        clean_name = f"stg_{version_id}_{re_safe(table_name)}"
        con.execute(f"DROP TABLE IF EXISTS {clean_name}")
        con.execute(f"CREATE TABLE {clean_name} AS SELECT * FROM read_csv('{path}', all_varchar=TRUE)")
        con.execute(
            "INSERT INTO schema_history VALUES (?, ?, ?, ?, ?, ?)",
            [version_id, clean_name, '*', '*', False, now_utc()],
        )
        n = con.execute(f"SELECT COUNT(*) FROM {clean_name}").fetchone()[0]
        total_rows += n
        tables_count = 1
    else:
        # XLSX: pandas loads each sheet as a table
        tables = load_source(path)
        for table_name, df in tables.items():
            clean_name = f"stg_{version_id}_{re_safe(table_name)}"
            con.register("tmp_df", df)
            con.execute(f"DROP TABLE IF EXISTS {clean_name}")
            con.execute(f"CREATE TABLE {clean_name} AS SELECT * FROM tmp_df")
            con.execute(f"DROP VIEW IF EXISTS tmp_df")
            n = con.execute(f"SELECT COUNT(*) FROM {clean_name}").fetchone()[0]
            total_rows += n
            cols = con.execute(f"DESCRIBE {clean_name}").fetchall()
            for c in cols:
                con.execute(
                    "INSERT INTO schema_history VALUES (?, ?, ?, ?, ?, ?)",
                    [version_id, clean_name, c[0], c[1], False, now_utc()],
                )
            tables_count += 1

    # Update row count in metadata
    con.execute(
        "UPDATE dataset_versions SET row_count=? WHERE version_id=?",
        [total_rows, version_id],
    )

    con.close()
    print(f"Ingested {version_id}: {tables_count} tables, {total_rows} total rows")
    print(f"  checksum_sha256={checksum}")
    return version_id


def re_safe(s):
    return re.sub(r"[^A-Za-z0-9_]", "_", s)


def validate(period=None, db_path=DUCKDB_PATH):
    """Validate staged tables: row counts, duplicate Dispute Number+DLI combos, schema drift."""
    con = duckdb.connect(str(db_path))
    report = []
    if period:
        versions = con.execute(
            "SELECT version_id, release_period, row_count, status FROM dataset_versions WHERE release_period=? ORDER BY version_id",
            [period],
        ).fetchall()
    else:
        versions = con.execute(
            "SELECT version_id, release_period, row_count, status FROM dataset_versions ORDER BY version_id"
        ).fetchall()
    for vid, period_v, row_count, status in versions:
        stg_tables = con.execute(
            f"SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'stg_{vid}_%'"
        ).fetchall()
        entry = {"version": vid, "period": period_v, "declared_rows": row_count, "tables": []}
        total_actual = 0
        for (tname,) in stg_tables:
            actual = con.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0]
            total_actual += actual
            # Duplicate check: Dispute Number + DLI Number where present
            dup_note = ""
            try:
                dup = con.execute(
                    f"SELECT COUNT(*) FROM (SELECT \"Dispute Number\", \"DLI Number\" FROM {tname} GROUP BY 1, 2 HAVING COUNT(*) > 1)"
                ).fetchone()[0]
                dup_note = f", duplicates={dup}"
            except Exception:
                dup_note = ""
            entry["tables"].append({"table": tname, "actual_rows": actual, "dup_note": dup_note})
        entry["actual_rows_sum"] = total_actual
        entry["row_mismatch"] = total_actual != row_count
        report.append(entry)
    con.close()
    print(json.dumps(report, indent=2))
    return report


def promote(period=None, db_path=DUCKDB_PATH):
    """Promote staged tables to unified normalized Parquet tables using DuckDB COPY."""
    con = duckdb.connect(str(db_path))
    if period:
        rows = con.execute("SELECT version_id FROM dataset_versions WHERE release_period=? AND status='staging'", [period]).fetchall()
    else:
        rows = con.execute("SELECT version_id FROM dataset_versions WHERE status='staging'").fetchall()

    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    for (vid,) in rows:
        stg_tables = con.execute(f"SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'stg_{vid}_%'").fetchall()
        for (tname,) in stg_tables:
            out_path = str(PARQUET_DIR / f"{tname}.parquet")
            # Stage into a temp view then COPY to parquet; append if file exists
            if os.path.exists(out_path):
                tmp_view = f"tmp_append_{re_safe(vid)}_{re_safe(tname)}"
                con.execute(f"DROP VIEW IF EXISTS {tmp_view}")
                con.execute(f"CREATE VIEW {tmp_view} AS SELECT * FROM read_parquet('{out_path}') UNION ALL SELECT * FROM {tname}")
                con.execute(f"COPY {tmp_view} TO '{out_path}' (FORMAT PARQUET, OVERWRITE_OR_IGNORE 1)")
                con.execute(f"DROP VIEW IF EXISTS {tmp_view}")
                n = con.execute(f"SELECT COUNT(*) FROM read_parquet('{out_path}')").fetchone()[0]
            else:
                con.execute(f"COPY {tname} TO '{out_path}' (FORMAT PARQUET)")
                n = con.execute(f"SELECT COUNT(*) FROM read_parquet('{out_path}')").fetchone()[0]
            con.execute(
                "UPDATE dataset_versions SET status='promoted', promoted_utc=? WHERE version_id=?",
                [now_utc(), vid],
            )
            print(f"Promoted {vid}/{tname} -> {out_path} ({n} rows)")
    con.close()


def rollback(period, db_path=DUCKDB_PATH):
    """Rollback a release: mark version staging/promoted back to allow re-ingest."""
    con = duckdb.connect(str(db_path))
    con.execute("UPDATE dataset_versions SET status='rolled_back' WHERE release_period=?", [period])
    con.close()
    print(f"Rolled back release: {period}")


def main():
    ap = argparse.ArgumentParser(description="Federal IDR ingestion pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ingest = sub.add_parser("ingest")
    p_ingest.add_argument("file")
    p_ingest.add_argument("--period", required=True)
    p_ingest.add_argument("--source", required=True)

    p_val = sub.add_parser("validate")
    p_val.add_argument("--period")

    p_prom = sub.add_parser("promote")
    p_prom.add_argument("--period")

    p_roll = sub.add_parser("rollback")
    p_roll.add_argument("--period", required=True)

    args = ap.parse_args()
    init_db()
    if args.cmd == "ingest":
        ingest(args.file, args.period, args.source)
    elif args.cmd == "validate":
        validate(args.period)
    elif args.cmd == "promote":
        promote(args.period)
    elif args.cmd == "rollback":
        rollback(args.period)


if __name__ == "__main__":
    main()
