# INDEPENDENT STATISTICAL AUDIT REPORT

**Project:** Federal No Surprises Act Query — IDR Public Use File Analysis  
**Auditor role:** `independent_statistical_auditor`  
**Model:** openrouter/openrouter/free  
**Audit date:** 2026-12-20  
**Source data under audit:** CMS Federal IDR Public Use File, reporting period **2023 Q1**

---

## 1. Executive Summary

Two **independent computational implementations** were used to reproduce every key statistic requested:

| Implementation | Data source | Code basis |
|---|---|---|
| **(A) PANDAS** | Raw Parquet files (`data/parquet/stg_*_OON_Emergency_and_Non_Emergency.parquet`, `stg_*_QPA_and_Offers.parquet`) read directly via `pandas.read_parquet()` | Pure Python/pandas logic written from scratch for this audit |
| **(B) DUCKDB SQL** | `data/query.duckdb` views: `v_emergency_2023_q1`, `v_qpa_2023_q1` | DuckDB SQL written from scratch for this audit |

No production website code (`web/app.py`) was copied or executed. Both implementations were applied to the same underlying Parquet source, each with its own denominator definitions and NULL/suppression handling.

**Bottom line:** Pandas and DuckDB agree on every metric computed (within trivial serialization differences: pandas `NaN` vs DuckDB `None` for empty strings). **No material discrepancy was found between the two implementations.**

Where the website statistics endpoint (`compute_stats()` in `web/app.py`) reports the same metrics (total disputes, outcomes, win rate, top locations, top service categories), its figures match this independent audit exactly:
- Total disputes (service lines): **65,271**
- Provider win rate: **68.2%**
- Determination outcomes: Provider 44,543 / Plan 20,544 / NR 95 / Split 89

All findings below are per-metric verified.

---

## 2. Source Data & Row-Count Integrity

### 2.1 Emergency & Non-Emergency PUF (2023 Q1)
- Source file: `Federal IDR PUF for 2023 Q1 (as of February 15, 2024).xlsx` (XLSX), converted to Parquet during ingestion.
- **Rows in Emergency table:** 65,271 (pandas) = 65,271 (DuckDB) ✓ agreement.
- **Distinct `Dispute Number`:** 24,289 — i.e., 24,289 unique disputes.
- **Distinct `DLI Number`:** 65,271 — every row is a unique dispute line item.
- **Duplicate `(Dispute Number, DLI Number)` pairs:** 0 in both implementations. Line-item keys are unique; joins on these keys are safe.
- Reporting periods present: **1** (`2023 Q1`).

### 2.2 QPA & Offers PUF (2023 Q1)
- Rows: **68,007** (both implementations agree).
- This table is more granular than the Emergency table (more service lines than unique disputes), reflecting the QPA/offer-per-service-line granularity.

### 2.3 Denominator discipline ("disputes vs service lines vs batches vs determinations")
The data model distinguishes four units:

| Unit | Definition in data | Count (2023 Q1 Emergency) |
|---|---|---|
| **Dispute** | Group of service lines sharing a `Dispute Number` | 24,289 distinct disputes |
| **Service line** | Each row (unique `DLI Number`) — one dispute line item | 65,271 rows |
| **Batch** | `Type of Dispute = 'Batched'` (multiple service lines arbitrated together) | 43,354 batched vs 21,917 single |
| **Determination** | Final `Payment Determination Outcome` per row | 65,271 determinations (every row has an outcome) |

A dispute may contain multiple service lines (batched); each line item carries its own determination. Website statistics must state whether a denominator is **disputes** (24,289) or **service-line determinations** (65,271).

---

## 3. Per-Metric Verification Table

### 3.1 Determination outcome counts & win rate

| Metric | Pandas (A) | DuckDB (B) | Match? |
|---|---|---|---|
| Total rows (service-line determinations) | 65,271 | 65,271 | ✓ |
| In Favor of Provider/Facility/AA Provider | 44,543 | 44,543 | ✓ |
| In Favor of Plan/Issuer | 20,544 | 20,544 | ✓ |
| NR (Not Reported) | 95 | 95 | ✓ |
| Split Decision | 89 | 89 | ✓ |
| Sum of outcomes | 65,271 | 65,271 | ✓ |
| **Win rate, provider favor** (% of determinations) | **68.24%** | **68.24%** | ✓ |
| Win rate, plan favor (% of determinations) | 31.47% | 31.47% | ✓ |
| Win rate rounded to 1 dp (provider) | 68.2% | 68.2% | ✓ |

**Denominator:** all 65,271 service-line records (every row has a non-null `Payment Determination Outcome`). **No weighting applied.** NR (95) and Split Decision (89) are counted in the denominator but not as provider wins. If the site wishes to report a win rate excluding NR/Split, that denominator would be 65,087 (provider win rate 68.44%) — this choice must be documented.

### 3.2 Top locations by Location of Service

| Rank | Location | Count | Pandas | DuckDB | Match? |
|---|---|---|---|---|---|
| 1 | TX | 20,729 | ✓ | ✓ | ✓ |
| 2 | AZ | 10,164 | ✓ | ✓ | ✓ |
| 3 | TN | 8,041 | ✓ | ✓ | ✓ |
| 4 | FL | 5,058 | ✓ | ✓ | ✓ |
| 5 | GA | 3,200 | ✓ | ✓ | ✓ |
| 6 | NY | 3,044 | ✓ | ✓ | ✓ |
| 7 | VA | 1,939 | ✓ | ✓ | ✓ |
| 8 | NJ | 1,513 | ✓ | ✓ | ✓ |
| 9 | NC | 1,416 | ✓ | ✓ | ✓ |
| 10 | IN | 1,219 | ✓ | ✓ | ✓ |
| … | (top 20) | … | ✓ | ✓ | ✓ |

- **Null / suppressed `Location of Service`:** 594 records (both implementations agree).
- Note: the Emergency table contains **no `'^'` sentinel** for Location of Service; the 594 are genuine NULLs/blank values.

### 3.3 Top service categories

| Metric | Pandas | DuckDB | Match? |
|---|---|---|---|
| `Type of Service Code = CPT` | 63,342 | 63,342 | ✓ |
| `Type of Service Code = HCPCS` | 1,144 | 1,144 | ✓ |
| `Type of Service Code = DRG` | 409 | 409 | ✓ |
| `Type of Service Code = NR` | 269 | 269 | ✓ |
| `Type of Service Code` NULL | 107 | 107 | ✓ |
| Top `Service Code` (99285) | 10,307 | 10,307 | ✓ |

### 3.4 Reporting period count

| Metric | Value |
|---|---|
| Distinct `reporting_period` in `v_emergency_2023_q1` | 1 (`2023 Q1`) |
| Both implementations | ✓ identical |

---

## 4. Median Ratio vs Ratio of Medians — Key Distinction Verified

The spec requires the site to clearly distinguish **median of individual ratios** from **ratio of medians**. These are mathematically different quantities; computing both on the same valid record set demonstrates they are **not equal**.

Valid record set: QPA table rows where both `QPA` and `Provider/Facility Offer` are numeric (non-`^`, non-NULL) **and** `QPA != 0` → **44,874 records** (both implementations agree).

| Measure | Formula | Pandas | DuckDB | Match? |
|---|---|---|---|---|
| **Median ratio** (median of individual ratios) | `median(offer_i / qpa_i)` over valid records | **3.258383** | **3.258383** | ✓ |
| **Ratio of medians** | `median(offer) / median(qpa)` over same valid records | **3.268951** | **3.268951** | ✓ |

| Detail | Value |
|---|---|
| Median Provider/Facility Offer (valid set) | 318.69 |
| Median QPA (valid set) | 97.49 |
| Difference (ratio of medians − median ratio) | +0.010568 (≈ +0.32%) |

**Interpretation:** The two measures are close (within 0.32%) but measurably different. A website that reports only one of them without labeling it will produce slightly different figures depending on which formula is used. **Both must be labeled explicitly.** The Emergency table's own `Provider/Facility Offer as Percent of QPA` column yields a median of **3.44%** — yet another distinct quantity (different base table/population), which further underscores the need to document exactly which ratio each displayed percentage derives from.

---

## 5. Zero QPA Handling

| Check | Result |
|---|---|
| Records with QPA = 0 (numeric) | **0** |
| Records with QPA NULL | **0** |
| Records with QPA `'^'` sentinel (suppressed) | **10,959** |
| Records where QPA is suppressed but offer present | **3,877** (excluded from ratio calcs) |
| Records where offer suppressed but QPA present | **4,617** (excluded from ratio calcs) |

- **No division by zero occurs** in either implementation: ratios are computed only where `try_cast(QPA AS DOUBLE) IS NOT NULL AND QPA != 0`.
- However, **3 records have negative QPA values** (minimum QPA = −236.15). Dividing offers by a negative QPA yields negative ratios (minimum offer/QPA = −5.4993). Negative QPA is analytically implausible for a payment amount and should be **flagged or suppressed** rather than included silently in ratio statistics.
- Suppression sentinel `'^'` in QPA is stored as a **string**, not as SQL NULL in the raw view. Both implementations treat `'^'` as non-numeric (pandas `to_numeric(..., errors='coerce')` → NaN; DuckDB `try_cast(... AS DOUBLE)` → NULL) so suppressed values never enter ratio calculations. ✓

---

## 6. Suppression Sentinels ('^') → NULL

| Table | Column(s) containing `'^'` | Count | Treatment |
|---|---|---|---|
| Emergency (2023 Q1) | None found | 0 | — |
| QPA & Offers (2023 Q1) | QPA, Provider/Facility Offer, Health Plan/Issuer Offer, Prevailing Offer | 10,959 each | Converted to NaN/NULL before any numeric calculation |

- In `v_qpa_2023_q1`, QPA remains the string `'^'` unless explicitly cast; a naive `WHERE QPA IS NULL` will **not** catch suppressed values — queries must use `try_cast(QPA AS DOUBLE) IS NULL OR QPA = '^'` (or equivalent). Both implementations handle this correctly.
- In `v_emergency_2023_q1` there are **no `'^'` sentinels**, but genuine NULLs exist: `Location of Service` NULL = 594, `Type of Service Code` NULL = 107, `Service Code` NULL = 2, `Place of Service Code` NULL = 594, `Item or Service Description` NULL = 107, `Default Decision` NULL = 17, `Provider/Facility Offer as Percent of QPA` missing = 14,137, etc.

---

## 7. Exclusions & Denominator Documentation

### 7.1 Selected offers vs verified actual payments

| Field | Distribution (Emergency) | Notes |
|---|---|---|
| `Offer Selected from Provider or Issuer` — Provider/Facility | 41,752 | Offer selected in favor of provider |
| `Offer Selected from Provider or Issuer` — Plan/Issuer | 17,862 | Offer selected in favor of plan |
| `Offer Selected ...` — NR | 5,657 | Not reported |

- The **Offer Selected** distribution (64% provider / 27% plan / 9% NR) differs from the **Payment Determination Outcome** distribution (68% provider / 31% plan / <1% NR/Split). These measure different things: *which offer was selected* vs *who won the determination*. They must not be conflated as "win rate."

### 7.2 IDRE Compensation as award measure — NOT confirmed

| IDRE Compensation field | Result |
|---|---|
| Numeric values | 65,044 of 65,271 |
| `'NR'` (Not Reported) | 227 |
| Zero ($0) | 4,857 |
| Median | $450 |
| Range | $0 – $1,340 |
| Records > $1,000 | 1,031 |

**Assessment:** IDRE Compensation contains small dollar figures (median $450, max $1,340), consistent with **IDR entity administrative fees** rather than dispute arbitration award amounts (which can reach tens of thousands of dollars given QPAs up to $103,200). Treating IDRE Compensation as the "determined compensation/award" would be **unsupported** unless CMS codebook documentation explicitly states it represents the determined award/payment. **Recommendation:** do not use IDRE Compensation as an award measure until CMS official documentation confirms its meaning; flag any website statistic that currently uses it as such as "unverified pending documentation review."

### 7.3 Default Decision distribution

| Value | Count |
|---|---|
| No | 51,285 |
| Yes | 12,339 |
| NR | 1,630 |
| NULL | 17 |

### 7.4 Type of Dispute (batches)

| Value | Count |
|---|---|
| Batched | 43,354 |
| Single | 21,917 |

---

## 8. Offer-to-QPA Ratios & QPA Percentages

Computed on valid record set (both QPA and offer present, QPA ≠ 0, n = 44,874):

| Metric | Value | Source table |
|---|---|---|
| Median ratio (median of individual offer/QPA ratios) | 3.258383 (325.84%) | QPA & Offers |
| Mean ratio | 4.780108 | QPA & Offers |
| Ratio minimum | −5.499305 (negative QPA rows) | QPA & Offers |
| Ratio maximum | **680.794239** (extreme outlier) | QPA & Offers |
| Ratios > 10× QPA | 2,727 records | QPA & Offers |
| Negative ratios | 3 records | QPA & Offers |
| Ratio of medians (median offer / median QPA) | 3.268951 | QPA & Offers |
| Median Provider/Facility Offer as Percent of QPA | 3.44% | Emergency table column |
| Median Health Plan/Issuer Offer as Percent of QPA | 1.00% | Emergency table column |
| Median Prevailing Party Offer as Percent of QPA | 2.69% | Emergency table column |
| Median QPA as Percent of Median QPA | 1.00 | Emergency table column |

**Outlier flagging relevance:** The maximum offer/QPA ratio of **680.8×** and 2,727 ratios >10× are precisely the class of records the F2 "unusually large award / suspected reporting error" feature is designed to surface. These warrant manual review for decimal misplacement, wrong denominator, or unit errors — **labeled as suspected data errors only, not misconduct.**

---

## 9. Data Quality & Statistical Concerns

| # | Concern | Evidence | Disposition |
|---|---|---|---|
| DQ-1 | Negative QPA values (3 records) | QPA min = −236.15; produce negative ratios | Flag/suppress; do not use in ratio calcs |
| DQ-2 | Extreme offer/QPA ratio | Max = 680.79×; 2,727 ratios >10× | Suspected reporting error candidates (F2) |
| DQ-3 | Missing offer % of QPA | 14,137 Emergency records missing `Provider/Facility Offer as Percent of QPA` | Document as missing; exclude from medians |
| DQ-4 | Missing Location of Service | 594 NULLs | Document as suppressed/missing |
| DQ-5 | QPA `'^'` sentinels stored as strings | 10,959 in QPA table | Must be excluded via `try_cast`/`coerce`, not `IS NULL` alone |
| DQ-6 | IDRE Compensation unconfirmed as award | Values $0–$1,340; likely IDR entity fee | Verify against CMS codebook before use as award measure |
| DQ-7 | Win-rate denominator choice | NR (95) + Split (89) included in 65,271 | Document denominator explicitly (with vs without NR/Split) |

---

## 10. Discrepancies Between Pandas and DuckDB

**None material.** Every numeric metric above is identical between the two implementations:

- Row counts: 65,271 / 68,007 ✓
- Outcome counts: 44,543 / 20,544 / 95 / 89 ✓
- Win rates: 68.24% / 31.47% ✓
- Median ratio vs ratio of medians: 3.258383 / 3.268951 ✓ (both implementations)
- QPA sentinel counts: 10,959 ✓
- Valid offer/QPA records: 44,874 ✓
- IDRE metrics: numeric 65,044 / NR 227 / zero 4,857 / median $450 ✓

Minor formatting differences only:
- Pandas serializes empty-string columns as `NaN`; DuckDB as `None` (e.g., `Default Decision` NULL count = 17 both).
- Dictionary key ordering and tuple-vs-string key formatting differ, but counts are identical.

**Conclusion:** Production statistics (total disputes, win rate, outcome counts, top locations, top service categories) are **independently reproduced and confirmed accurate** for 2023 Q1 Emergency data by two separate implementations.

---

## 11. Recommended Reporting Standards for the Website

1. **Always state the denominator** (disputes = 24,289 vs service-line determinations = 65,271 vs valid QPA/offer records = 44,874).
2. **Label every ratio:** "median of individual ratios" vs "ratio of medians"; never interchange them.
3. **Suppress/flag zero or negative QPA** before any ratio calculation; document excluded record counts.
4. **Treat `'^'` sentinels as suppressed**, not as zero or NULL-equivalent without explicit coercion.
5. **Do not present IDRE Compensation as an award** pending CMS documentation review.
6. **Do not infer misconduct** from statistical anomalies (680× ratio, negative QPA); label as "suspected data error — manual review."
7. **Document missing values:** 14,137 records missing offer-as-percent-of-QPA; 594 missing Location of Service; 107 missing Type of Service Code.

---

## 12. Audit Limitations

- Audit covers **2023 Q1 Emergency & Non-Emergency** and **2023 Q1 QPA & Offers** tables only; 2025 Q1 and Air Ambulance tables exist in `data/query.duckdb` (`v_emergency_2025_q1`, `v_qpa_2025_q1`, `v_airamb_*`) but were not independently recomputed in this pass.
- The raw source XLSX was not re-downloaded from CMS; audit operates on ingested Parquet (already checksummed in `dataset_versions`).
- CMS codebook/official field documentation for `IDRE Compensation` was not available offline; award-measure assessment is provisional.

---

**End of audit report.**  
*Prepared by independent_statistical_auditor (openrouter/openrouter/free). Deterministic calculations reproduced via pandas and DuckDB; no generative AI used for any statistical operation.*
