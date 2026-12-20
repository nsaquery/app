# RESEARCH_GAPS.md

**Project:** Federal No Surprises Act Query — Research & Policy Innovation Agent  
**Purpose:** Identified analytical gaps, missing datasets/crosswalks, and replication/extension opportunities.  
**Last updated:** 2026-12-20  

---

## 1. Missing Dataset Crosswalks (High Priority)

These datasets are referenced in the project spec (Section 5) and Known Issues (K8–K10) as needing identification or integration, but are currently absent from the pipeline:

- **Provider ownership → Corporate affiliation mapping** — CMS PUFs list Health Plan/Issuer Name and Provider/Facility Group Name, but do not directly link to corporate parent company structure. A crosswalk mapping provider NPIs to corporate affiliates is needed for longitudinal entity analysis.
- **National Provider Identifier (NPI) registry integration** — No current crosswalk between provider names in CMS PUFs and NPPES NPI registry. This would enable authoritative entity resolution across releases and support RQ3 (entity normalization accuracy).
- **Procedure classification crosswalk (CPT/HCPCS → ICD-10)** — Procedure codes appear as Type of Service Code and Service Code, but mapping to ICD-10 procedure codes is missing, limiting comparisons with utilization and reimbursement data.
- **Medicare reimbursement rates** — No integration with CMS Physician Fee Schedule (PFS) or OPPS data to compare IDR awards against Medicare rates for the same CPT codes (RQ9).
- **Commercial negotiated rates** — No data source integrated for commercial negotiated rates vs. QPA vs. award comparisons (RQ9).
- **Insurer parent companies** — Insurer names listed in PUFs; no mapping to corporate parent identifiers for consolidation of multi-brand plans.

---

## 2. Analytical Gaps (High Priority)

These are gaps in the current website's analytical capabilities:

- **No award-outlier detection or flagging** — The website has no mechanism to distinguish legitimate high awards from suspected data errors; currently only descriptive statistics (median award, win rates) are shown.
- **No flexible multidimensional grouping** — Grouping is currently limited to provider name / insurer name / state; researchers cannot easily re-group by procedure, specialty, geography granularity, or reporting period without code changes.
- **No Rhode Island (or state-level) comparison tool** — Users cannot isolate and compare IDR activity by state; comparison pages only exist at the national level.
- **No offer-to-QPA ratio visualization** — Offers as percentage of QPA are available in the data but not visualized or analyzed in the UI.
- **No publication/peer-review transparency annotations** — Dataset version and release notes are stored but not surfaced alongside calculated statistics on the public-facing website.
- **No small-sample / uncertainty warnings in UI** — Users can drill into small-dispute periods without seeing appropriate warnings about sample size and suppression.

---

## 3. Replication / Extension Opportunities (Medium-High Priority)

These are published research datasets or codebases that could be extended/replicated using the project's ingestion pipeline:

- **NBER Working Paper on IDR outcomes** — Empirical analysis of award distributions; replication would require matching CMS PUF schema columns to the paper's variable definitions. The pipeline already handles schema evolution (K1) but would need documentation of variable mappings.
- **KFF / Kaiser Family Foundation surprise-billing research** — Large-scale analysis of surprise-billing incidence; the project's PUF inventory (53 entries) could be extended to include future KFF-published PUF analyses.
- **GAO audit datasets** — The 2023-2024 GAO audit on CMS billing enforcement could be extended with current CMS PUF data to examine whether error rates have changed.
- **ProPublica "Hidden Charges" investigation data** — The project's open-data approach mirrors ProPublica's methodology; extending the pipeline to capture PDF-sourced data where HTML/CSS/XLSX is unavailable could broaden coverage.
- **Rhode Island IDR portal** — State-level IDR data (if available as public dataset) could be cross-referenced with CMS PUF data for RQ1 (award outlier detection). RI already has a benchmark for geographically focused analysis.

---

## 4. Infrastructure & Feasibility Gaps (Medium Priority)

- **Data volume / free-tier constraints** — Render free tier may struggle with 1.1M+ rows (2025 Q1 dataset); partitioning, efficient queries, and caching are required (K10).
- **Cold starts on free tier** — DuckDB queries after a cold start may be slow; precomputed materialized views or summary tables needed for researcher-facing reports.
- **No CI pipeline for feature regression** — No GitHub Actions workflow yet validates that new filters/groupings do not silently change statistical results.
- **Version tracking for crosswalk tables** — Missing: a table tracking which external crosswalk (NPI registry, Medicare PFS) version accompanies each dataset version. Important for reproducibility.

---

## 5. Research & Reporting Ethics Gaps (High Priority)

- **No formal "suspected error" labeling** — The project spec requires that statistical anomalies be presented as "suspected errors only" without inference of misconduct. The current codebase may not enforce this labeling in UI exports or statistics.
- **No correction log visible to end users** — While a corrections log is maintained internally, it's not surfaced alongside calculated results on the public website (per research integrity D9 in DECISIONS.md).
- **Small-sample and uncertainty warnings not integrated** — KNOWN_ISSUES K1–K10 exist in docs but are not currently surfaced in website UI when users query small or unusual datasets.

---

## 6. Summary of Gaps vs. Proposed Features

| Gap | Proposed Feature(s) | Status |
|-----|--------------------|--------|
| Missing provider/corporate affiliation crosswalk | F1 (configurable filters) | AWAITING APPROVAL |
| Missing NPI integration | New crosswalk to be built | Research question RQ3 |
| No outlier/error detection in arbitration awards | F2 (award anomaly detector, RI focus) | AWAITING APPROVAL |
| No flexible multidimensional grouping | F1 (configurable filter panel) | AWAITING APPROVAL |
| No state-level comparisons | F1 (multiregional filters) | AWAITING APPROVAL |
| Offer-to-QPA ratio analysis | Implicit in F2, explicit in F1 | Partially available in data |
| Suppression/uncertainty warnings in UI | Not yet prioritized | Pending |
| CI validation for feature regression | Not yet in pipeline | Pending |
