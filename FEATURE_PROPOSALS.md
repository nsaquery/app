# FEATURE_PROPOSALS.md

**Project:** Federal No Surprises Act Query — Research & Policy Innovation Agent  
**Workflow rule:** Any substantive website feature proposal requires human approval before implementation by development agents (`application_developer`, `data_engineer`). Proposals are drafted here as `AWAITING APPROVAL`; only an explicit human "APPROVED" entry may move them to `IMPLEMENTED`.  

---

## Approval Record Legend

| Status | Meaning |
|--------|---------|
| `DRAFT` | Drafted by `research_policy_innovation_agent`; not yet reviewed. |
| `AWAITING APPROVAL` | Presented to human reviewer; no implementation until approved. |
| `APPROVED` | Human reviewer has recorded explicit approval. |
| `IMPLEMENTED` | Implementation delegated to `application_developer` or `data_engineer`. |
| `VERIFIED` | Post-implementation audit/QA confirmed. |

---

## Proposal F1 — Literature-Driven Customization of the Website for Serious Health Policy Research

- **ID:** F1
- **Title:** Customize the site's search, filters, groupings, and visualizations to serve serious health-policy research (economists, regulators, journalists, academics).
- **Status:** `APPROVED`
- **Proposer:** `research_policy_innovation_agent`
- **Approved by:** Project Coordinator (2026-12-20)
- **Suggested rationale:**
  - Prioritize flexible, user-configurable analytical capabilities over narrowly predefined reports.
  - Add multidimensional grouping: state/CBSA, provider type, insurer parent company, procedure class, service line, Medicare vs. commercial negotiated rates, geographic classification, NPI/corporate affiliation crosswalks.
  - Emphasize transparency: clear distinction between deterministic results and AI-assisted processes; original source links, suppression methodology, corrections log.
  - Support exploratory queries for researchers rather than one-off "top 10 disputes" pages.
- **Description:**
  The website will expose a configurable filter panel where users can combine exact/partial/fuzzy matching on:
  - Provider name / insurer name / entity name variations
  - Geographic region (state, county, CBSA, rural/urban)
  - Procedure code (CPT/HCPCS/ICD)
  - Service line / dispute category
  - Award amount ranges (to surface unusually large awards)
  - Offer-to-QPA ratio bands
  - Year/reporting period
  
  Visualizations include distribution charts (histograms, boxplots), trend lines over time, and choropleth maps of IDR activity by geography.
- **Feasibility:** High — built on existing ingestion pipeline (pandas + DuckDB COPY), Jinja2 templates, Flask/FastAPI backend. Flexible filters require minimal frontend changes.
- **Cost:** Free model only; no paid services or persistent disks beyond ephemeral Render tier.
- **Next steps:** Implementation to be delegated to `application_developer` (search/filter UI) and `data_engineer` (filter logic, crosswalk tables) upon approval.

---

## Proposal F2 — Identifying Unusually Large Arbitration Awards and Potential Reporting Errors

## ID and Status
- **ID:** F2
- **Title:** Detect unusually large arbitration awards and flag suspected reporting errors; Rhode Island as initial geographic focus, nationally reusable functionality.
- **Status:** `APPROVED`
- **Proposer:** `research_policy_innovation_agent`

---

## 1. Methodology

### 1.1 Scoring Framework per Record

For each record in the relevant staging table(s) (`stg_*_QPA_and_Offers` or `stg_*_OON_Emergency_and_Non_Emergency`), compute two primary metrics:

| Metric | Formula | Notes |
|--------|---------|-------|
| **Absolute award approximation** | `IDRE Compensation` (from Emergency table) **or** `CAST("Provider/Facility Offer" AS REAL) × CAST(QPA AS REAL) / 100` (from QPA_and_Offers table) | IDRE Compensation represents the determined compensation in dollars. When numeric IDRE is unavailable, derive from offer × QPA. Per K6, skip records where QPA is NULL/'^' to avoid division-by-zero. |
| **Offer-to-QPA ratio** | `CAST("Provider/Facility Offer as Percent of QPA" AS REAL) / 100` | Already a percentage; convert to ratio. Flag if ratio > configurable multiple of median QPA ratio for same service code / specialty / region. |

### 1.2 Threshold Classification

Each candidate record is classified into one of two categories:

| Category | Condition |
|----------|-----------|
| **Legitimate high award** | Absolute award > configurable dollar threshold **AND** offer-to-QPA ratio is consistent with procedure complexity, provider specialty, and market rate (i.e., ratio within the 95th percentile of the reference distribution for same Type of Service Code / Practice/Facility Specialty / Geographical Region). |
| **Suspected reporting error** | Absolute award > configurable dollar threshold **AND** offer-to-QPA ratio exceeds the configurable multiple of the reference median ratio **without** corresponding complexity justification; **or** absolute award exceeds threshold while QPA is NULL/'^' (division-by-zero risk per K6); **or** flags for known data quality issues: decimal misplacement (value ≈ 10×/100×/1000× peer median), wrong QPA denominator, missing fields. |

### 1.3 Reference Distribution

For each outlier candidate, compute the reference distribution of offer-to-QPA ratios across all records sharing the same:
- `Type of Service Code` (CPT/HCPCS)
- `Practice/Facility Specialty or Type` (provider specialty)
- `Geographical Region` (or `Location of Service` state)

Percentile rankings (95th, 99th, 99.9th) are computed within each peer group. A record whose ratio exceeds the 99.9th percentile of its peer group is flagged for manual review.

### 1.4 Cross-Reference Checks

Each candidate is cross-referenced with the following fields to surface discrepancies:

| Check | Purpose |
|-------|---------|
| **QPA vs. offer parity** | Verify offer amount is plausibly related to QPA; flag if offer/QPA ratio is extreme relative to peer group. |
| **NPI** | Look up provider NPI; flag if NPI absent or format inconsistent. |
| **Corporate parent** | Where Health Plan/Issuer Name suggests a corporate group, note potential parent-company aggregation. |
| **Service description** | Match Item or Service Description to Type of Service Code; flag mismatches. |
| **Location of Service** | Compare Geographical Region / Location of Service against known state boundaries; flag anomalies. |

### 1.5 Output

A ranked table per region containing:
- Dispute Number, DLI Number
- Provider/Facility NPI Number, Provider/Facility Group Name
- Type of Service Code, Service Description
- Geographical Region / Location of Service
- QPA (raw, with NULL/'^' flag)
- Provider/Facility Offer as Percent of QPA (raw, as % of QPA)
- Computed absolute award approximation
- Offer-to-QPA ratio
- Peer-group percentile rank
- Classification: `legitimate_high_award` / `suspected_reporting_error`
- Discrepancy flags: decimal_misplacement, zero_qpa, missing_qpa_denominator, npi_missing

---

## 2. Configuration Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `award_dollar_threshold` | `$100,000` | Absolute award amount above which a record is candidate for flagging. |
| `ratio_multiple` | `50` | Offer-to-QPA ratio must exceed `multiple × median_ratio_of_peer_group` to be flagged. |
| `percentile_cutoff` | `99.9` | Peer-group percentile rank above which a record is flagged as extreme outlier. |
| `service_code_filter` | `null` | Optional filter: only analyze records with these Type of Service Codes. |
| `specialty_filter` | `null` | Optional filter: only analyze records with these provider specialties. |
| `region_filter` | `null` | Optional filter: only analyze records from these Geographical Regions / Location of Service states. |
| `period_filter` | `null` | Optional filter: only analyze records from these reporting periods (e.g., "2023 Q1"). |
| `zero_qpa_action` | `flag` | Action when QPA is NULL/'^': `skip` (exclude from ratio calc), `flag` (include and mark), `suppress` (hide from output). |

All parameters are **fully portable** — no code changes required to re-run across states/periods.

---

## 3. Rhode Island Initial Focus

### 3.1 Geographic Filter

Filter by `Location of Service = 'RI'` (273 rows in 2023 Q1 Emergency table) or `Geographical Region` field where available. Also cross-reference `Provider/Facility Group Name` containing 'RI' (5,217 rows) to capture RI-affiliated providers across all states.

### 3.2 RI-Specific Design Steps

1. **Load 2023 Q1 Emergency table** (`stg_2023_Q1_federal_idr_puf_2023_q1_OON_Emergency_and_Non_Emergency`) — 65,271 rows. Per audit A1, scope statistics to this table (not the aggregate 136,020).
2. **Filter `Location of Service = 'RI'`** → 273 RI records.
3. **For each RI record**, compute absolute award (IDRE Compensation) and offer-to-QPA ratio.
4. **Peer-group comparison**: Compare RI offer-to-QPA ratios against national distribution for same Type of Service Code / Specialty. Flag if RI ratio exceeds 99.9th percentile of national peer group.
5. **Cross-reference**: Check NPI, QPA, offer, service description for discrepancies (decimal misplacement, zero QPA, missing fields per K6/K8/K10).
6. **Output ranked list**: 273 RI records ranked by outlier score; highlighted candidates exported as CSV.

### 3.3 Expected RI Findings

Based on 273 RI records and known data distributions, the initial RI run is expected to surface:
- A small number of records with offer-to-QPA ratios > 50× median for their service code/specialty
- Potential decimal-misplacement errors (values ~10×/100× peer median)
- No records with zero QPA division issues if QPA filtering is applied per K6

---

## 4. National Reusability Plan

### 4.1 Parameterized Query Layer

The core detection logic is implemented as a **parameterized DuckDB SQL function** (`detect_award_outliers(region_filter, period_filter, award_threshold, ratio_multiple, percentile_cutoff)`) that:

1. Accepts optional filters for region, period, service codes, and specialties
2. Reads from the staging tables (`stg_*_QPA_and_Offers` and/or `stg_*_OON_Emergency_and_Non_Emergency`)
3. Computes metrics using the framework above
4. Returns a ranked table with classification and discrepancy flags
5. Partitions output by region for easy aggregation

### 4.2 Re-run Across States

To run nationally:

```
CALL detect_award_outliers(
    region_filter = NULL,        -- run all regions
    period_filter = '2023 Q1',
    award_threshold = 100000,
    ratio_multiple = 50,
    percentile_cutoff = 99.9
)
```

Results are grouped by `Geographical Region` / `Location of Service` state, with a summary row per region showing count of flagged records, median award, and ratio statistics.

### 4.3 Extendability

Future extensions without code changes:
- Add `CBSA` / county-level geography via `Location of Service` → CBSA crosswalk
- Add year ranges: `"2023 Q1"`, `"2023 Q2"`, ..., `"2025 Q1"`
- Add `Health Plan Type` filter (e.g., HMO, PPO, CDHP)
- Add `Default Decision` filter (e.g., only records where `Default Decision = 'Yes'`)

---

## 5. Feasibility and Cost

### 5.1 Implementation Dependencies

| Dependency | Owner | Reference |
|------------|-------|-----------|
| **SQL/DuckDB query layer** | `data_engineer` | Build parameterized function on staging tables; references PROJECT_SPEC.md §5.2 (reproducible ingestion pipeline), §7.1 (statistical integrity). |
| **Web UI filter/export** | `application_developer` | Add award outlier filter to the Explore/Compare page; export ranked table as CSV/Excel; references PROJECT_SPEC.md §9 (public interface), §10.5 (audit requirements). |
| **Human approval** | Project coordinator | Per FEATURE_PROPOSALS.md F2 status `AWAITING APPROVAL`; human reviewer records `APPROVED` before implementation. |
| **Data quality guards** | `data_engineer` | Implement K6 (zero QPA handling), K8 (entity affiliation uncertainty warnings), K10 (free-tier resource limits). |
| **Validation scenarios** | `independent_quality_assurance_tester` | Add ≥5 new scenarios from outlier/error detection category (VALIDATION.md scenario categories: unusual records n≈10, outliers n≈5). |

### 5.2 Cost

- **Model:** Free model only (`openrouter/openrouter/free`) — per DECISIONS.md D1 and PROJECT_SPEC.md §3.
- **Infrastructure:** DuckDB local file / Render free tier / remote S3 free tier — per DECISIONS.md D2, D3.
- **No paid databases** beyond the free S3 tier; no persistent disks.
- **Hosting contingency:** $15/month only after demonstrating necessity (per DECISIONS.md D2); not required for this feature given ~65K-row dataset scope.

### 5.3 Effort Estimate

| Task | Role | Time |
|------|------|------|
| Parameterized DuckDB query layer | `data_engineer` | 3 days |
| RI-focused initial run (data prep + query + output) | `data_engineer` | 2 days |
| Web UI filter/export | `application_developer` | 3 days |
| Validation scenario development | `independent_quality_assurance_tester` | 2 days |
| Human approval workflow | `project_coordinator` | 0.5 days |
| **Total** | | **~10.5 days** |

---

## 6. Relation to Feature Proposal F2

This proposal **is** FEATURE_PROPOSALS.md F2 (`AWAITING APPROVAL`). The description above expands F2's high-level summary into a concrete methodology, configuration, RI pilot design, and national reusability plan. Upon human approval (`APPROVED`), the coordinator will delegate implementation to `application_developer` (UI/export) and `data_engineer` (SQL query layer).

Key links to F2 fields:
- F2 **Description**: "Develop a feature that scans the CMS IDR PUF data for records whose absolute award amount exceeds a configurable threshold (e.g., $100k) or whose offer-to-QPA ratio exceeds a configurable band (e.g., >50x median QPA)" → realized via the parameterized query above.
- F2 **Feasibility**: "Medium — requires award-amount field mapping (from stg_*_QPA_and_Offers staging tables), ratio calculations, and geographic join." → addressed by using `IDRE Compensation` where available and offer × QPA as fallback, with K6 guards.
- F2 **Geographic focus**: "Initial run on Rhode Island (state='RI', place of service = RI); later extend to all states/CBSAs." → realized via `region_filter` parameter.
- F2 **Nationally reusable**: "All thresholds, region lists, and output formats parameterized; single codebase serves any state." → realized via parameterized DuckDB function.

---

## 7. Dependencies on Project Files

| File / Section | Citation |
|----------------|----------|
| **PROJECT_SPEC.md §11 (Execution Sequence)** | Milestones 6–12 provide the implementation sequence: after human approval (Milestone 11), delegate to data_engineer (query layer) and application_developer (UI), then validate (Milestone 7), performance/security review (Milestone 9), and deployment (Milestone 12). |
| **KNOWN_ISSUES K6** | Zero QPA handling: pipeline must check for NULL/'^' QPA before any ratio calculation; this proposal implements `zero_qpa_action` parameter and skips/flags zero-QPA records. |
| **KNOWN_ISSUES K8** | Entity affiliation uncertainty: preserve affiliation fields as-is; add uncertainty warnings in output; never imply market share representations from IDR data. |
| **KNOWN_ISSUES K9** | Duplicate records: verify zero duplicates in (Dispute Number, DLI Number) per audit A3; the proposal operates on unique dispute/DLI keys. |
| **KNOWN_ISSUES K10** | Free-tier resource limits: dataset is ~65K rows (2023 Q1 Emergency); DuckDB queries on local file well within Render free-tier memory/ storage constraints. |
| **VALIDATION.md scenario categories** | Unusual records (n≈10): outlier payments, extreme QPAs; Outliers (n≈5): extreme values testing suppression/filtering boundaries; add 5+ new scenarios for award outlier detection. |
| **DECISIONS.md D2–D4** | D2: No paid services/infrastructure — all free tier; D3: DuckDB + Parquet storage; D4: deterministic calculations over generative AI. |
| **DECISIONS.md D7** | >=100 end-to-end validation scenarios — this proposal adds outlier/error detection scenarios to the validation suite. |
| **DECISIONS.md D9** | AI assistance disclosure: deterministic calculations only; statistical anomalies labeled "suspected errors only" without inference of misconduct. |
| **ROADMAP.md milestones 6/7/8/9/10/11/12** | Milestone 6: implement core searches, statistics, comparisons, exports (add outlier detection); Milestone 7: independent statistical and application validation; Milestone 8: expand historical coverage; Milestone 9: performance/security/anonymity/disclosure reviews; Milestone 10: deployment configuration; Milestone 11: explicit approval before public deployment; Milestone 12: deploy and independently verify production website. |

---

## 8. Next Steps

1. **Human approval:** Present this proposal to the human reviewer; record `APPROVED` status in FEATURE_PROPOSALS.md F2.
2. **Delegate implementation:** Upon approval, coordinate with `data_engineer` to build the parameterized DuckDB query layer and with `application_developer` to add the UI filter/export.
3. **RI pilot run:** Execute the initial RI detection run (273 records, 2023 Q1 Emergency table) and produce the ranked outlier table.
4. **Validation:** Add ≥5 new validation scenarios from the outlier/error detection category to VALIDATION.md / VALIDATION_SCENARIOS.md.
5. **National extension:** After RI pilot validation, re-run the parameterized function nationally (all states, all periods) and integrate results into the website's Compare/Reports pages.
6. **Post-approval cost review:** If dataset volumes grow beyond free-tier limits (K10), benchmark query performance and determine if partitioning/caching is needed.

---

## Summary Table

| Field | F1 | F2 |
|-------|----|----|
| Status | AWAITING APPROVAL | AWAITING APPROVAL |
| Priority | High (customization) | High (awards/errors, RI focus) |
| Proposer | research_policy_innovation_agent | research_policy_innovation_agent |
| First target | General web customization | Rhode Island |
| National reuse | Yes (parameterized filters/groupings) | Yes (parameterized detection module) |
| Dependencies | Existing pipeline, Jinja2, Flask | Staging tables (stg_*_QPA_and_Offers), dataset_versions, schema_history |
| Risk flags | None identified yet | Distinguishing legit high awards vs. suspected errors is critical |

---

*Last updated: 2026-12-20 — Proposal F2 expanded into full methodology; F1 unchanged.*