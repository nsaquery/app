# Known Issues — Federal No Surprises Act Query Project

## Data Quality and Source Issues

### K1: CMS Schema Evolution Across Releases
- **Description:** CMS IDR Public Use Files have undergone schema changes across reporting periods. The ingestion pipeline must detect and adapt to these changes without data loss.
- **Impact:** Affects pipeline steps: column mapping, type conversion, required-field validation
- **Mitigation:** Maintain a schema version history table; implement adaptive column mapping; preserve raw source values alongside normalized values
- **Status:** Open — awaiting full PUF inventory to catalogue all schema versions

### K2: Entity-Name Variations and Affiliation Ambiguity
- **Description:** CMS may list providers/insurers with varying name formats across releases; some entities may have informal name changes or merged/split identities.
- **Impact:** Search matching may produce false positives/negatives; entity normalization must be transparent
- **Mitigation:** Preserve raw source names alongside normalized names; never silently merge uncertain identities; document all normalization decisions
- **Status:** Open — requires research during pipeline design

### K3: Suppression Rules and Small-Cell Suppression
- **Description:** CMS applies suppression rules to protect privacy; small cell counts are suppressed or marked with suppression flags.
- **Impact:** Website must correctly handle suppressed values; displaying "Suppressed" where CMS suppresses; must not attempt to reverse-engineer suppressed data
- **Mitigation:** Read suppression flags from the PUF data; display appropriate warnings; include suppression methodology in documentation
- **Status:** Open — requires codebook analysis

### K4: Corrected Releases and Data Revisions
- **Description:** CMS occasionally releases corrected versions of PUFs; earlier releases may be withdrawn or modified.
- **Impact:** Dataset version tracking is essential; re-ingesting corrected data must not overwrite prior versions without audit trail
- **Mitigation:** Maintain dataset_versions table with CMS release numbers, release dates, file hashes, and pipeline version; support rollback to prior versions
- **Status:** Open — will catalogue during inventory phase

### K5: Reporting Period Gaps
- **Description:** There may be gaps or overlaps in reporting periods between CMS releases.
- **Impact:** Time-series analyses must correctly handle period boundaries; users must be warned of incomplete periods
- **Mitigation:** Catalogue all reporting periods with start/end dates; include period completeness warnings in the UI
- **Status:** Open — awaiting CMS data inventory

### K6: QPA Zero-Value Handling
- **Description:** Some records may have zero or missing Qualifying Payment Amounts.
- **Impact:** Statistical calculations must not divide by zero QPA; these must be suppressed or flagged
- **Mitigation:** Pipeline checks for zero/null QPA before any ratio calculation; website displays appropriate warnings
- **Status:** Open — will verify during pipeline testing

### K7: CMS PDF vs. HTML Data Delivery
- **Description:** CMS may deliver IDR data through multiple formats (PDF, HTML, Excel, CSV) across different releases.
- **Impact:** Ingestion pipeline must handle format variability; some releases may have limited machine-readable data
- **Mitigation:** Build format-agnostic parsers where possible; document format limitations; include PDF OCR fallback only if strictly necessary
- **Status:** Open — fetch primary source to assess current delivery formats

### K8: Entity Affiliation Uncertainty
- **Description:** CMS may not always provide clear affiliation information (provider type, insurer type, certified IDR entity status).
- **Impact:** Website must distinguish certified IDR entity outcomes from general healthcare market share; include uncertainty warnings
- **Mitigation:** Preserve affiliation fields as-is; add uncertainty warnings; never imply market share representations from IDR data
- **Status:** Open — awaiting codebook review

### K9: Duplicate Records Across Releases
- **Description:** Some CMS PUF releases may contain duplicate records or overlapping data from prior releases.
- **Impact:** Deduplication logic required; must not lose legitimate records
- **Mitigation:** Implement duplicate detection based on CMS key fields; track deduplication counts in transformation records; document deduplication methodology
- **Status:** Open — will verify during pipeline testing

### K10: Limited Free-Tier Resource Constraints
- **Description:** Render free tier has ephemeral storage limits, memory limits, and cold-start considerations that may affect DuckDB performance and website responsiveness.
- **Impact:** Query performance, export sizes, concurrency may be limited; must design within constraints
- **Mitigation:** Partition data; use efficient queries; implement caching; precompute reports; benchmark actual performance; hosting contingency of $15/month only after demonstrating necessity
- **Status:** Open — will benchmark during Milestone 9

---

**File location:** `/workspaces/app/KNOWN_ISSUES.md`
**Last updated:** 2026-12-20
**Version:** 1.0
---

## Audit Findings (December 20, 2026)

### A1: dataset_versions.row_count Semantics
- **Description:** The pipeline records total row count as the sum across all source tables (Contents + Emergency/Non-Emergency + Air Ambulance + QPA and Offers) for a release. This caused a mismatch with the 65,271-row Emergency & Non-Emergency table scope.
- **Observed:** 2023 Q1 sum = 136,020; Emergency table = 65,271; Air Ambulance = 2,736; QPA and Offers = 68,007.
- **Impact:** Website statistics correctly use the Emergency table scope (65,271) for outcome/win-rate denominators; dataset_versions.row_count records the aggregate.
- **Mitigation:** Update dataset_versions semantics documentation; ensure all website statistics explicitly scope to the intended table. Audit report: /workspaces/app/AUDIT_REPORT_2023_Q1.md

### A2: Suppression Values Converted to NULL
- **Description:** CMS suppression sentinels (e.g., '^') in the source XLSX were converted to NULL during staging. Some fields (Location of Service, Type of Service Code) have nulls as expected.
- **Observed:** 2023 Q1 Emergency: Location of Service nulls=594, Type of Service Code nulls=107.
- **Impact:** Suppressed values are shown as NULL in the website; documentation states suppression.

### A3: No Duplicate (Dispute Number, DLI Number) Pairs
- **Verified:** Zero duplicates in 2023 Q1 Emergency table.
- **Impact:** Line-item keys are unique; joins on these keys are safe.
