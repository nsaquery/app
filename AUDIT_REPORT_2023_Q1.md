# Independent Statistical Audit Report

**Dataset:** 2023 Q1 Federal IDR Emergency & Non-Emergency PUF
**Source Parquet:** `/workspaces/app/data/parquet/stg_2023_Q1_federal_idr_puf_2023_q1_OON_Emergency_and_Non_Emergency.parquet`
**Pipeline DuckDB Table:** `stg_2023_Q1_federal_idr_puf_2023_q1_OON_Emergency_and_Non_Emergency`
**Audit Date:** 2026-12-20
**Auditor:** independent_statistical_auditor

---

## 1. Independent Pandas Reproduction

Implementation: Python 3 with `pandas.read_parquet()` reading the promoted Parquet file directly (computational implementation distinct from DuckDB SQL).

### a. Total row count

```
Total row count: 65,271
```

### b. Count by Payment Determination Outcome

| Outcome | Count |
|---|---|
| In Favor of Provider/Facility/AA Provider | 44,543 |
| In Favor of Plan/Issuer | 20,544 |
| NR | 95 |
| Split Decision | 89 |
| **Sum** | **65,271** |

### c. Top 5 states by Location of Service count

| Rank | Location | Count |
|---|---|---|
| 1 | TX | 20,729 |
| 2 | AZ | 10,164 |
| 3 | TN | 8,041 |
| 4 | FL | 5,058 |
| 5 | GA | 3,200 |

### d. Top 5 service type codes by count

| Rank | Type of Service Code | Count |
|---|---|---|
| 1 | CPT | 63,342 |
| 2 | HCPCS | 1,144 |
| 3 | DRG | 409 |
| 4 | NR | 269 |
| 5 | (null) | 107 |

### Duplicate check (Dispute Number + DLI Number)

- Rows involved in duplicates: **0**
- Unique duplicate (Dispute Number, DLI Number) pairs: **0**
- **No duplicates found.**

Null counts per key column: Dispute Number=0, DLI Number=0, Payment Determination Outcome=0, Location of Service=594, Type of Service Code=107.

---

## 2. DuckDB Pipeline Validation Reproduction

Implementation: DuckDB SQL queries directly against `data/idr.duckdb`.

| Metric | DuckDB Result | Pandas Result | Match? |
|---|---|---|---|
| Total row count | 65,271 | 65,271 | YES |
| In Favor of Plan/Issuer | 20,544 | 20,544 | YES |
| In Favor of Provider/Facility/AA Provider | 44,543 | 44,543 | YES |
| NR | 95 | 95 | YES |
| Split Decision | 89 | 89 | YES |
| Top location TX | 20,729 | 20,729 | YES |
| Top location AZ | 10,164 | 10,164 | YES |
| Top location TN | 8,041 | 8,041 | YES |
| Duplicates (Dispute Number + DLI Number) | 0 | 0 | YES |

Parquet vs DuckDB row-by-row comparison: **identical** (same columns, same values, same row count).

---

## 3. Comparison with Pipeline Claimed Validate Output

The pipeline previously reported (per task description):

```
total 136,020 rows
outcomes: In Favor of Plan/Issuer: 20,544; In Favor of Provider/Facility/AA Provider: 44,543
top locations TX: 20,729; AZ: 10,164; TN: 8,041
```

| Metric | Pipeline Claimed | Independent (pandas) | Independent (DuckDB) | Match? |
|---|---|---|---|---|
| Total row count | 136,020 | 65,271 | 65,271 | **NO** |
| In Favor of Plan/Issuer | 20,544 | 20,544 | 20,544 | YES |
| In Favor of Provider/Facility/AA Provider | 44,543 | 44,543 | 44,543 | YES |
| Top location TX | 20,729 | 20,729 | 20,729 | YES |
| Top location AZ | 10,164 | 10,164 | 10,164 | YES |
| Top location TN | 8,041 | 8,041 | 8,041 | YES |

**Outcome counts and location counts match exactly.** Only the total row count differs.

---

## 4. Discrepancies Identified

### Discrepancy 1: Total row count — pipeline reports 136,020 vs. actual 65,271

**Description:** The pipeline's `dataset_versions` table records `row_count = 136,020` for the 2023 Q1 version, but the actual Emergency & Non-Emergency staging table contains only 65,271 rows. Both independent implementations (pandas and DuckDB) reproduce 65,271.

**Root cause:** The source XLSX file (`federal-idr-puf-2023-q1.xlsx`) contains **four sheets**, and the pipeline's `ingest()` function sums the row counts across **all sheets** as the version's `row_count`:

| Sheet (table) | Row count |
|---|---|
| Contents | 6 |
| OON Air Ambulance | 2,736 |
| OON Emergency and Non-Emergency | 65,271 |
| QPA and Offers | 68,007 |
| **Sum** | **136,020** |

Verification: 6 + 2,736 + 65,271 + 68,007 = **136,020** — exactly the reported total.

The pipeline conflates the **source-file-level row count** (all sheets combined) with the **table-level row count** for the Emergency & Non-Emergency table specifically. All calculated statistics (outcomes, locations, service codes) are computed exclusively against the 65,271-row Emergency & Non-Emergency table, so those figures are internally correct — but the declared total of 136,020 is misleading for audit purposes because it mixes structurally different tables (e.g., QPA and Offers has different columns and does not contain Dispute Number / DLI Number / Payment Determination Outcome).

**Impact:** 52.0% inflation of the reported total row count relative to the actual Emergency & Non-Emergency dataset.

### Discrepancy 2: Validation scope ambiguity

The pipeline's `validate()` function iterates over all staging tables for a version and sums their `actual_rows`, comparing against the declared `row_count`. This check passes at the version level (136,020 = sum of all four sheets), but the website statistics API queries individual tables (e.g., the Emergency table with 65,271 rows) while potentially displaying a total sourced from `dataset_versions.row_count` (136,020). This creates a mismatch between displayed totals and table-scoped statistics.

---

## 5. Duplicate Verification

Both pandas and DuckDB independently confirm: **zero rows** share a duplicate (Dispute Number, DLI Number) pair. No data integrity issues regarding primary-key duplication exist in this dataset.

---

## 6. Null / Missing Value Handling

| Column | Null count | Notes |
|---|---|---|
| Dispute Number | 0 | Fully populated |
| DLI Number | 0 | Fully populated |
| Payment Determination Outcome | 0 | Fully populated |
| Location of Service | 594 | Suppression sentinels (NR/N/A/etc.) converted to NULL during ETL |
| Type of Service Code | 107 | Same suppression handling |

No nulls appear in any of the columns used for grouping/counting in the reported statistics except `Type of Service Code` (107 nulls appear as `nan`/`None` in the top-5 service code ranking).

---

## 7. Code Snippets

### Pandas implementation (`/tmp/opencode/audit.py`, pandas section)

```python
import pandas as pd

df = pd.read_parquet(
    '/workspaces/app/data/parquet/stg_2023_Q1_federal_idr_puf_2023_q1_OON_Emergency_and_Non_Emergency.parquet'
)

# Total row count
total_rows = len(df)

# Count by Payment Determination Outcome
outcome_counts = df['Payment Determination Outcome'].value_counts(dropna=False)

# Top 5 states by Location of Service
loc_counts = df['Location of Service'].value_counts(dropna=False)

# Top 5 service type codes
svc_counts = df['Type of Service Code'].value_counts(dropna=False)

# Duplicate check
dup_mask = df.duplicated(subset=['Dispute Number', 'DLI Number'], keep=False)
num_duplicates = int(dup_mask.sum())
```

### DuckDB implementation (`/tmp/opencode/audit.py`, DuckDB section)

```python
import duckdb

con = duckdb.connect('/workspaces/app/data/idr.duckdb', read_only=True)
table = 'stg_2023_Q1_federal_idr_puf_2023_q1_OON_Emergency_and_Non_Emergency'

# Total row count
total = con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]

# Outcomes
outcomes = con.execute(f'''
    SELECT "Payment Determination Outcome", COUNT(*) as cnt
    FROM {table} GROUP BY "Payment Determination Outcome"
    ORDER BY cnt DESC
''').fetchall()

# Duplicates
dups = con.execute(f'''
    SELECT COUNT(*) FROM (
        SELECT "Dispute Number", "DLI Number" FROM {table}
        GROUP BY 1, 2 HAVING COUNT(*) > 1
    )
''').fetchone()[0]
```

### Root-cause verification (XLSX sheet breakdown)

```python
tables = {
    'stg_..._Contents': 6,
    'stg_..._OON_Air_Ambulance': 2736,
    'stg_..._OON_Emergency_and_Non_Emergency': 65271,
    'stg_..._QPA_and_Offers': 68007,
}
# Sum == 136,020 exactly matches dataset_versions.row_count
```

---

## 8. Conclusion

- **Pandas and DuckDB implementations agree exactly** on all statistics for the 2023 Q1 Emergency & Non-Emergency table: 65,271 rows, outcome counts (44,543 Provider / 20,544 Plan/Issuer / 95 NR / 89 Split Decision), top locations (TX 20,729 / AZ 10,164 / TN 8,041), and top service codes (CPT 63,342 / HCPCS 1,144 / DRG 409).
- **No discrepancies between the two independent implementations.** Both reproduce identical results.
- **One discrepancy vs. the pipeline's claimed validate output:** the pipeline reports a total of 136,020 rows, but the actual Emergency & Non-Emergency table contains 65,271 rows. The 136,020 figure is the sum of all four XLSX source sheets (Contents + Air Ambulance + Emergency & Non-Emergency + QPA and Offers), not the row count of the Emergency & Non-Emergency table used for the reported statistics.
- **No duplicates** found on Dispute Number + DLI Number in either implementation.
- **Recommendation:** Update `dataset_versions.row_count` semantics to reflect per-table counts rather than cross-sheet sums, or explicitly document that `row_count` is a source-file aggregate. Ensure website statistics API does not mix the aggregate version total with table-scoped percentages or rankings.
