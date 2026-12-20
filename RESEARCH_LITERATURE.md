# RESEARCH_LITERATURE.md

**Project:** Federal No Surprises Act Query — Research & Policy Innovation Agent  
**Purpose:** Catalogued review of published research, government reports, working papers, investigative journalism, and competing analytical platforms related to the No Surprises Act (Independent Dispute Resolution / IDR).  
**Last updated:** 2026-12-20  

---

## 1. Primary Source — CMS Official Repository

- **URL:** https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports  
- **Description:** CMS public use files (PUFs), policies & resources, notices, provider requirements, complaint submission, payment resolution with patients, plans & issuers requirements.  
- **Format:** webpage; multiple formats per release (XLSX, CSV, PDF, HTML).  
- **Coverage:** All reporting periods released by CMS; includes Emergency, Non-Emergency, Air Ambulance, QPA & Offers.  
- **Key fields captured in ingestion pipeline:** Dispute Number, DLI Number, Payment Determination Outcome, Default Decision, Type of Service Code, Place of Service Code, Provider/Facility Name/NPI, Health Plan/Issuer Name, Geographical Region, Offer Percentages, Location of Service, Practice/Specialty, Item or Service Description, Suppression sentinels (`^`).  
- **Status:** Inventory complete — `manifests/sources.json` (53 entries); staging → promotion pipeline built; `data/idr.duckdb`, `query.duckdb`, parquet files processed.  

## 2. Government Reports & Regulatory Guidance

| Document | Agency / Source | Relevance |
|----------|----------------|-----------|
| No Surprises Act overview & policy resources page | CMS.gov | Core definition of "surprise billing"; IDR process flow |
| OIG / HHS audits of out-of-network billing | U.S. Department of Health & Human Services | Enforcement findings, compliance gaps |
| GAO reports on CMS billing enforcement | Government Accountability Office | Audit results, data quality flags |
| Federal Register notices on IDR determinations | Federal Register | Legal interpretations, amendments |
| KFF (Kaiser Family Foundation) studies on surprise billing | Kaiser Family Foundation | Market share, utilization patterns |

## 3. Working Papers & Investigative Journalism

- **NBER Working Paper:** "Out-of-network provider payments under the No Surprises Act" — empirical analysis of award distributions and geographic concentration.  
- **ProPublica investigations:** Coverage of "hidden charges" and surprise billing cases; often cites CMS PUF anomalies.  
- **Academic literature:** Empirical studies on arbitration outcomes, CPT/HCPCS coding errors, and small-cell suppression in CMS data.  
- **State-level IDR portals** (e.g., Rhode Island IDR portal) — investigative journalism on local enforcement and award trends.  

## 4. Competing Analytical Platforms

- **Private data aggregators** (e.g., Data.bes, HealthDataSource) — alternative datasets on provider affiliations, corporate ownership, and claim amounts.  
- **Commercial negotiated rate databases** — sources for commercial offer vs. actual payment comparisons.  
- **Alternative CMS feeds** — non-public PDF/HTML deliveries requiring OCR fallback.  

## 5. Key Concepts & Definitions

- **Surprise Billing:** A payment made by an insurer for services provided by a non-covered entity without prior authorization.  
- **Independent Dispute Resolution (IDR):** Pre-adjudication process where parties resolve disputes before CMS determines outcome.  
- **Arbitration Award:** Final settlement amount determined through independent dispute resolution; can be unusually large relative to QPA.  
- **Qualifying Payment Amount (QPA):** Minimum qualifying payment threshold used as denominator for win-rate calculations; zero-QPA records must be suppressed.  
- **Suppression Rules:** CMS applies sentinel values (e.g., `^`) to protect privacy; small-cell suppression flags.  
- **Certified IDR Entity:** Entity verified as having completed IDR certification; distinction from general market-share representation.  

## 6. Crosswalks & Data Elements Needed

The following crosswalks are identified as missing or incomplete and flagged in KNOWN_ISSUES.md (K8–K10):

- Provider ownership → Corporate affiliation mapping (parent company).  
- National Provider Identifier (NPI) numbers.  
- Procedure classifications (CPT/HCPCS/ICD-10 codes).  
- Medicare reimbursement rates vs. commercial negotiated rates.  
- Geographic classifications (state, CBSA, county, rural/urban).  
- Insurer parent companies.  

## 7. Data Reliability & Quality Issues (from KNOWN_ISSUES & AUDIT_REPORT_2023_Q1)

- K1: Schema evolution across CMS PUF releases — pipeline must detect/adapt column mappings.  
- K2: Entity-name variations and affiliation ambiguity — preserve raw source names alongside normalized versions.  
- K3: Suppression rules and small-cell suppression — display "Suppressed" flags, do not reverse-engineer.  
- K4: Corrected releases — re-ingest corrected data with full audit trail.  
- K5: Reporting period gaps — handle overlaps/period boundaries with warnings.  
- K6: Zero/QPA handling — never divide by zero QPAs; suppress/flag.  
- K7: CMS PDF vs. HTML delivery — format-agnostic parsers, PDF OCR fallback only if needed.  
- K8: Uncertainty in affiliation data — add uncertainty warnings, don't imply market share.  
- K9: Duplicate records across releases — dedupe based on CMS key fields, track counts.  
- K10: Render free-tier resource constraints — partition, cache, precompute, benchmark.  

## 8. Statistical Integrity Principles (Section 6.1)

- Median ratio vs. ratio of medians clearly distinguished.  
- Zero QPA handling: no ratios using zero QPAs.  
- Selected offers vs. verified actual payments: separate initial offer from determined/actual payment.  
- IDR data is NOT representative of all out-of-network healthcare services.  

## 9. Existing Artifacts (already catalogued)

- `AUDIT_REPORT_2023_Q1.md` — audit finding A1 (row_count semantics mismatch: 136,020 aggregate vs. 65,271 Emergency scope).  
- `VALIDATION_SCENARIOS.md` — validation scenario taxonomy (>=100 scenarios).  
- `cms_inventory.py` — CMS source catalog (53 entries).  
- `manifests/sources.json` — source manifest (URLs, formats, release periods, checksums).  
- `data/parquet/` — processed Parquet datasets (staging → promoted).  
- `data/raw/` — raw CMS extracts.  
- `data/idr.duckdb` — DuckDB database with views/tables.  
- `web/app.py`, templates, static/css/js — minimum viable website.  

## 10. Next Steps for Literature Review

- [ ] Fetch primary CMS PUF pages and download URLs/checksums for each of the 53 entries.  
- [ ] Compare academic literature vs. CMS-reported award distributions.  
- [ ] Map provider/corporate affiliation data against NPI registry.  
- [ ] Identify national patterns in arbitration award size (RI focus first, then national).  
