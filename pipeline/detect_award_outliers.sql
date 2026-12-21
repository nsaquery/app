# Award Outlier Detection — Parameterized DuckDB Query Layer

**File:** `pipeline/detect_award_outliers.sql`
**Purpose:** Detect unusually large arbitration awards and potential reporting errors by scanning CMS IDR PUF data against configurable thresholds. Implemented per Feature Proposal F2 (research_policy_innovation_agent) and approved 2026-12-20.

## Usage

```sql
SELECT * FROM detect_award_outliers(
    region_filter   => 'RI',
    period_filter   => '2023 Q1',
    award_threshold => 100000,
    ratio_multiple  => 50,
    percentile_cutoff => 0.999,
    zero_qpa_action => 'skip'
);
```

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `region_filter` | VARCHAR | NULL (all regions) | Filter by location of service / geocode region (e.g., `'RI'`). NULL returns all regions. |
| `period_filter` | VARCHAR | NULL (all periods) | Reporting period (e.g., `'2023 Q1'`, `'2025 Q1'`). NULL returns all periods. |
| `award_threshold` | DOUBLE | 100000 | Absolute award amount above which records are candidate-flagged. |
| `ratio_multiple` | DOUBLE | 50 | Offer-to-QPA ratio must exceed `multiple × median_ratio_of_peer_group` to be flagged. |
| `percentile_cutoff` | DOUBLE | 0.999 | Peer-group percentile rank above which a record is flagged as extreme outlier. |
| `zero_qpa_action` | VARCHAR | 'skip' | Action when QPA is NULL/'^': `skip` (exclude), `flag` (include & mark), `suppress` (hide from output). |

## Logic Overview

For each record in the emergency table (`v_emergency_YYYY_Q#`), compute:

- **absolute_award**: `IDRE Compensation` if numeric AND officially documented as determined compensation; otherwise `Provider/Facility Offer × QPA / 100`.
- **offer_to_qpa_ratio**: `Provider/Facility Offer as Percent of QPA` ÷ 100 (only when QPA numeric and non-null).
- **peer_group**: `"Type of Service Code" || '|' || Practice/Facility Specialty or Type || '|' || Location of Service`.
- **median_ratio_of_peer**: `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ratio) FROM cte WHERE peer_group = <group> AND ratio IS NOT NULL`.

Classification rules (in order):
1. `legitimate_high_award` — absolute_award > award_threshold AND offer-to-qpa ratio within 95th percentile of reference distribution for same peer group.
2. `suspected_reporting_error` — absolute_award > threshold AND ratio exceeds `ratio_multiple × median_ratio_of_peer`, OR ratio ≥ `percentile_cutoff`, OR zero/QPA division risk, OR known data-quality flags (decimal misplacement ≈10×/100×/1000× peer median, wrong QPA denominator, missing fields).
3. `reported_extreme_value` — any other extreme value beyond normal variance.

Outputs: one row per record meeting any criterion, sorted by `peer_percentile_rank DESC`, with columns:
Dispute Number, DLI Number, Provider/Facility Name, Provider/Facility Group Name, NPI, Type of Service Code, Item or Service Description, Location of Service, IDRE Compensation (raw), Offer as % of QPA (raw), absolute_award, ratio, peer_percentile_rank, classification, flags.

## Implementation Notes

- Uses DuckDB `TRY_CAST` for safe numeric conversion.
- Never infers misconduct from anomalies; label only suspected reporting errors.
- Preserves raw source values alongside normalized ones; never silently merges uncertain identities.
- Zero/missing QPA records are skipped for ratio computation unless `zero_qpa_action='flag'`.
- Runs deterministically; results reproducible across implementations.
