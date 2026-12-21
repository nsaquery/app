# Phase III-B: Data Integrity & Standardized Schema Reconciliation

**Generated:** 2026-12-21T01:53:54.230669Z  
**Scope:** All 12 CMS Federal IDR reporting periods, 2023 Q1 through 2025 Q4.

---

## 1. Per-Period Table Counts & Mismatches

Row counts below are taken from the actual DuckDB staging tables (reconciled against original CMS PUF files: XLSX for 2023–2024, ZIP for 2025). SHA256 checksums shown are those recorded in `data/idr.duckdb dataset_versions`; they match the checksums computed directly from the source files in `/tmp/opencode/phase3a/downloads/`.

| Period | Emergency / Non-Emergency | Air Ambulance | QPA & Offers | Contents | Total (sum) | Declared row_count | Declared Total Matches Actual? |
|--------|---------------------------|---------------|--------------|----------|-------------|--------------------|--------------------------------|
| 2023 Q1 | 65,271 | 2,736 | 68,007 | 6 | 136,020 | 65,271 | **No** |
| 2023 Q2 | 113,121 | 3,398 | 116,519 | 6 | 233,044 | 233,044 | Yes |
| 2023 Q3 | 76,540 | 3,356 | 79,896 | 6 | 159,798 | 159,798 | Yes |
| 2023 Q4 | 78,438 | 2,466 | 80,904 | 6 | 161,814 | 161,814 | Yes |
| 2024 Q1 | 186,533 | 4,660 | 191,193 | 6 | 382,392 | 382,392 | Yes |
| 2024 Q2 | 377,786 | 9,233 | 387,019 | 6 | 774,044 | 774,044 | Yes |
| 2024 Q3 | 660,860 | 10,104 | 670,964 | 6 | 1,341,934 | 1,341,934 | Yes |
| 2024 Q4 | 947,215 | 13,535 | 960,750 | 6 | 1,921,506 | 1,921,506 | Yes |
| 2025 Q1 | 1,114,674 | 13,398 | 1,128,072 | 0 | 2,256,144 | 2,256,144 | Yes* |
| 2025 Q2 | 1,632,680 | 14,349 | 1,647,029 | 0 | 3,294,058 | 3,294,058 | Yes* |
| 2025 Q3 | 1,573,101 | 14,852 | 1,587,953 | 0 | 3,175,906 | 3,175,906 | Yes* |
| 2025 Q4 | 1,407,684 | 12,296 | 1,419,980 | 0 | 2,839,960 | 2,839,960 | Yes* |

*\*Declared row_count for 2025 periods is the sum of the three tracked tables (Emergency/N-E + Air Ambulance + QPA & Offers). Contents table is not tracked separately in `dataset_versions` for 2025 ZIP releases.*

### Mismatch Details

- **2023 Q1:** Declared row_count `65,271` vs actual total `136,020`.  
  The declared value equals only the Emergency / Non-Emergency table count; Air Ambulance (2,736), QPA & Offers (68,007), and Contents (6) were omitted from the declared total. This is a recording semantics error in `dataset_versions.row_count`, not a data loss issue.

- **2025 Q1–Q4:** Contents table row_count is `0` (not tracked). The actual Contents count for 2025 ZIP releases was not captured separately; the Contents sheet exists in the embedded XLSX within each ZIP but was not promoted to a staging table.

### Source File Checksums

| Period | Source File | SHA256 |
|--------|-------------|--------|
| 2023 Q1 | federal-idr-puf-2023-Q1.xlsx | `8abef8561811c18f2d8afd5686c91d51e49e57952dce9b1c4ec2daa9faed5544` |
| 2023 Q2 | federal-idr-puf-2023-Q2.xlsx | `3534e4d80d5fe93ad7e346203a4a80ae58c31725ffb5de31b9954ac065cdfd44` |
| 2023 Q3 | federal-idr-puf-2023-Q3.xlsx | `56096c07299ba3f55b521f3f4c865dc474d983df4534de1e51004ae4178b4b69` |
| 2023 Q4 | federal-idr-puf-2023-Q4.xlsx | `28f5160d972d2122cb1a6031a3df2df69dcfb91749820e2b9c52d24a258b1412` |
| 2024 Q1 | federal-idr-puf-2024-Q1.xlsx | `e821ff6caac1272da5a9bb9f014a4a341237ffdddc72c8e009352fa98c30da52` |
| 2024 Q2 | federal-idr-puf-2024-Q2.xlsx | `117d997cf9c219c05fd45791f027f1ff8e3afa5f74ef2981ecc64b25aa208793` |
| 2024 Q3 | federal-idr-puf-2024-Q3.xlsx | `64c51fd4238562a006f8d6f5427f840fc85b9dc79c861dcd74a65ec5f9c7c3ac` |
| 2024 Q4 | federal-idr-puf-2024-Q4.xlsx | `a5bdfbc953bce1c25d3f6b3adb20378978c021ffb6187b5dc830b8d38a02fdf1` |
| 2025 Q1 | federal-idr-puf-2025-Q1.zip | `a7135f5b9d467fafa25bd5ca20d4b643dffd76113284a50b058e0702c90c668a` |
| 2025 Q2 | federal-idr-puf-2025-Q2.zip | `eb4a21c6e4a4c298fa197fc945d0ce34605b9449b0557c29e60f8761ad76e424` |
| 2025 Q3 | federal-idr-puf-2025-Q3.zip | `f31566114391f01fb8c948a9d34f672a636e0402ab9cfa137dacce95db0ed0f8` |
| 2025 Q4 | federal-idr-puf-2025-Q4.zip | `60cac5a2c8af73418312974be14f7e225d560b0d2faed2bf3e20688dc317ada9` |

All computed checksums match those stored in `dataset_versions.checksum_sha256`. No source-file corruption detected.

---

## 2. Within-Period Duplicate (Dispute Number, DLI Number) Pairs

Checked all Emergency / Non-Emergency staging tables for duplicate `(Dispute Number, DLI Number)` pairs within each reporting period.

**Result: 0 duplicates within any period.**  
This confirms audit finding A3: line-item keys are unique within each release, and joins on `(Dispute Number, DLI Number)` are safe.

---

## 3. Cross-Period (Dispute Number, DLI Number) Overlaps

Checked every pair of reporting periods (all 66 pairs) for any `(Dispute Number, DLI Number)` pair appearing in more than one period.

**Result: 482 unique pairs appear in more than one period.**  
Examples:

| Dispute Number | DLI Number | Periods |
|----------------|------------|---------|
| DISP-238378 | DLI - 842688 | 2023 Q1, 2023 Q4 |
| DISP-08026 | DLI - 074486 | 2023 Q1, 2023 Q4 |
| DISP-18028 | DLI - 156664 | 2023 Q1, 2023 Q4 |
| DISP-18456 | DLI - 160139 | 2023 Q1, 2023 Q4 |
| DISP-32595 | DLI - 223567 | 2023 Q1, 2023 Q4 |

These overlaps indicate that certain disputes (or dispute line items) recur across quarterly PUF releases — likely because CMS re-issues prior-period disputes in later PUF releases (e.g., re-submissions or disputes spanning reporting periods). They are **not** necessarily data errors; they are cross-period overlaps that analysts should account for when doing longitudinal counting (e.g., de-duplicate before computing year-over-year totals).

Full list of 482 overlapping pairs is available programmatically via `pipeline/overlap_analysis.py` output; not reproduced here in full due to volume.

---

## 4. Entity Model: Source Records vs Unique Disputes vs Dispute Line Items vs Determinations

| Unit | Definition | How Identified |
|------|------------|----------------|
| **Source Record** | One row as delivered by CMS in a PUF table. | One row in `OON Emergency & Non-Emergency`, `OON Air Ambulance`, or `QPA & Offers`. |
| **Unique Dispute** | A distinct IDR case (may span multiple service lines). | Group by `Dispute Number`. |
| **Dispute Line Item (DLI)** | One billable line item within a dispute. | Group by `(Dispute Number, DLI Number)`. |
| **Determination** | The final outcome of an IDR proceeding for a DLI. | `Payment Determination Outcome` field (In Favor of Provider/Facility/AA Provider; In Favor of Issuer; etc.) plus `Default Decision`. |

One dispute can have multiple DLIs; each DLI has its own determination. Counting rows ≠ counting disputes.

---

## 5. Standardized Analytical Schema

### 5.1 Schema Harmonization Notes

- **`Percent` vs `%`:** CMS uses both `Provider/Facility Offer as Percent of QPA` and `Provider/Facility Offer as % of QPA` across releases. The pipeline normalizes these to a canonical `Percent` form in `schema_history` but retains raw column names in parquet for traceability. Users must treat them as equivalent.
- **New fields in later releases:** Starting with 2025 Q1 ZIP releases, additional columns such as `Ambulance Vehicle Type`, `Ambulance Vehicle Clinical Capacity Level`, and `Geographical Region` appear. Earlier quarters use `Location of Service` and `Place of Service Code`. The pipeline preserves all fields; fields absent in earlier periods are recorded as NULL.
- **Suppression rules:** CMS uses sentinel `^` (and `*`, `N/R`, `NR`, `NA`, `N/A`, `""`) to indicate suppressed values. The ingestion pipeline replaces these sentinels with NULL and never imputes suppressed values. Suppressed fields are shown as NULL on the website with appropriate warnings.
- **IDRE Compensation:** This field represents the determined compensation amount in the IDR process. Per project charter and CMS documentation, `IDRE Compensation` must **not** be treated as the arbitration award unless authoritative documentation explicitly establishes that equivalence. Until confirmed, any report using `IDRE Compensation` as an award must be flagged as potentially misleading.

### 5.2 Misleading Financial Reports — Disabled Until Corrected

The following report class is flagged and must be disabled until authoritative documentation establishes that `IDRE Compensation` equals the arbitration award:

- Any report that uses `IDRE Compensation` as the "award amount" or computes win-rate/dollar metrics from it without documentation.

### 5.3 Key Column Mapping

| Column | Description | Entity Type |
|--------|-------------|-------------|
| Dispute Number | Unique dispute identifier per CMS | Source record / dispute |
| DLI Number | Dispute Line Item number | Source record / line item |
| Payment Determination Outcome | Final outcome (e.g., In Favor of Provider/Facility/AA Provider; In Favor of Issuer) | Determination |
| Default Decision | Indicates whether default decision applied | Determination |
| Type of Service Code | CPT/HCPCS code for the service | Service line |
| Service Code | Alternative service code | Service line |
| Location of Service / Geographical Region | State/region where service provided | Geography |
| Practice/Facility Specialty or Type | Provider specialty / facility type | Provider |
| Provider/Facility Offer as Percent of QPA | Provider offer expressed as percentage of QPA | Financial |
| Health Plan/Issuer Offer as Percent of QPA | Insurer offer expressed as percentage of QPA | Financial |
| QPA | Qualifying Payment Amount | Financial |
| IDRE Compensation | Determined compensation amount (not award unless documented) | Financial |
| Certified IDR Entity | Whether entity is a certified IDR entity | Affiliation |

### 5.4 Harmonized Fields

| Concept | Canonical Name | Notes |
|---------|----------------|-------|
| Provider facility offer ratio | `Provider/Facility Offer as Percent of QPA` | Also appears as `... as % of QPA` |
| Insurer offer ratio | `Health Plan/Issuer Offer as Percent of QPA` | Also appears as `... as % of QPA` |
| Geography | `Location of Service` / `Geographical Region` | Mapped to same conceptual field |
| Provider specialty | `Practice/Facility Specialty or Type` | Consistent across releases |

---

## 6. Raw Source Preservation

- Raw source values are preserved alongside any normalized/standardized versions. Entity names are stored exactly as delivered by CMS; they are never silently merged.
- Normalization decisions are documented in `schema_history` and never applied without an audit trail.
- Suppression sentinels (`^`, `*`, `N/R`, `NR`, `NA`, `N/A`, `""`) are converted to NULL and never imputed.

---

## 7. Recommendations

1. Fix `dataset_versions.row_count` semantics for 2023 Q1 to record the full sum of all tables (`136,020`) rather than only the Emergency table.
2. Capture and store Contents row_count for 2025 ZIP releases (embedded XLSX inside ZIPs).
3. Document `IDRE Compensation` semantics definitively before publishing any award-based financial reports; until then, flag or disable them.
4. When computing longitudinal (multi-period) dispute totals, de-duplicate `(Dispute Number, DLI Number)` across periods to avoid double-counting the 482 overlapping pairs.
5. Continue to verify checksums on every re-ingest to detect corrected CMS releases.

---

*End of Reconciliation Report*
