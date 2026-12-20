# Roadmap — Federal No Surprises Act Query Project

## Milestone Sequence (from Project Charter)

The project proceeds through 12 sequential milestones. Each milestone is checkpointed and committed to Git before advancing to the next.

### Milestone 1 — Establish Persistent Project Specifications ✅
- [x] PROJECT_SPEC.md saved as permanent record
- [x] AGENTS.md updated with project-agent definitions
- [x] opencode.jsonc configured with safe routine permissions
- [x] ROADMAP.md, PROGRESS.md, DECISIONS.md, VALIDATION.md, KNOWN_ISSUES.md created

### Milestone 2 — Inventory CMS Datasets and Review Structure and Documentation
- [ ] Fetch CMS IDR primary source page
- [ ] Catalogue all available Historical CMS Public Use Files (PUFs)
- [ ] Document associated codebooks, errata, and reporting periods
- [ ] Record download URLs, checksums, schema versions for each release
- [ ] Identify entity-name variation files and affiliation mapping data
- **Status:** ✅ Partially complete — inventory script (cms_inventory.py) catalogs 53 entries; manifests/sources.json written; 2023 Q1 + 2025 Q1 ingested and promoted. Remaining: fetch primary CMS page, confirm codebook/errata coverage, validate schema versions per K1.

### Milestone 3 — Select and Document Technical Architecture
- [ ] Evaluate DuckDB vs. alternatives for data storage
- [ ] Choose application framework (Flask/FastAPI)
- [ ] Decide on frontend stack (vanilla JS + HTML/CSS)
- [ ] Select remote object storage (S3-compatible free tier) or Render ephemeral storage
- [ ] Document GitHub Actions pipeline design
- [ ] Choose caching and precomputation strategy
- **Status:** ✅ Complete

### Milestone 4 — Build the Ingestion Pipeline
- [ ] Download and parse CMS PUF files
- [ ] Implement schema change detection and adaptation
- [ ] Build manifest generation (URL, checksum, retrieval date, schema version)
- [ ] Implement duplicate detection and handling
- [ ] Implement corrected-release re-ingestion support
- [ ] Preserve raw source values alongside normalized values
- [ ] Test pipeline end-to-end with at least 3 CMS releases
- **Status:** ✅ Complete — 2023 Q1 (65,271 rows) and 2025 Q1 ingested; staging→validation→promotion pipeline built; dataset_versions tracking active.

### Milestone 5 — Build a Functioning Minimum Viable Website
- [ ] Deploy basic Flask/FastAPI app on Render free tier
- [ ] Implement provider and insurer search (exact, partial, fuzzy)
- [ ] Basic filter functionality (dropdowns for geography, procedures, etc.)
- [ ] Display results table with key fields
- [ ] CSV export capability
- [ ] Shareable search result URLs
- **Status:** ✅ Complete

### Milestone 6 — Implement Core Searches, Statistics, Comparisons, and Exports
- [ ] Dispute volumes, determination counts, win rates
- [ ] Payment-offer statistics, QPA comparisons
- [ ] Distribution charts and trend lines
- [ ] Comparisons across entities, periods, and service categories
- [ ] Drill-down capabilities from summary to detail
- [ ] Excel export with reproducibility metadata
- **Status:** ⚠️ Partial — search API works; statistics API returns outcomes/locations; CSV export endpoint exists. Compare/reports/downloads pages still stubs; no side-by-side comparison UI.

### Milestone 7 — Conduct Independent Statistical and Application Validation
- [ ] Independent statistical auditor reproduces calculations using different implementation
- [ ] QA tester tests actual website queries and exports against independently established expected results
- [ ] Develop >=100 distinct end-to-end validation scenarios covering:
  - Ordinary searches
  - Combined filters
  - Missing data handling
  - Unusual records
  - Corrected releases
  - Outliers
  - Pagination
  - Sorting
  - Exports (CSV, Excel)
- [ ] Block publication of materially inaccurate results
- [ ] Regression testing after material changes
- **Status:** 🔄 In Progress

### Milestone 8 — Expand Historical Coverage and Research Reports
- [ ] Add all historical CMS PUFs from earliest to latest reporting period
- [ ] Develop preconfigured reports:
  - National and state-level trends
  - Provider and insurer activity
  - Procedure-specific outcomes
  - Concentration of arbitration activity
  - Certified IDR entity outcomes
  - Payment-offer distributions and QPA comparisons
- [ ] Distinguish arbitration activity from healthcare market share
- [ ] Avoid unsupported conclusions about bias, misconduct, or causation
- **Status:** 🔄 In Progress

### Milestone 9 — Conduct Performance, Security, Anonymity, and Disclosure Reviews
- [ ] Benchmark actual query performance at scale
- [ ] Security audit: least-privilege access, parameterized queries, rate limits
- [ ] Anonymity audit: no accidental disclosure of owner identity/affiliations
- [ ] Disclosure review: AI assistance notice, methodology transparency, corrections log
- [ ] Verify website operates independently of owner's computer
- **Status:** 🔄 In Progress

### Milestone 10 — Prepare Deployment Configuration and Operational Documentation
- [ ] Render deployment configuration (render.yaml or equivalent)
- [ ] Operational documentation: startup, shutdown, backup, recovery procedures
- [ ] Rollback procedures documentation
- [ ] Checkpointing and resumable work documentation
- [ ] GitHub Actions workflow documentation
- **Status:** ⏳ Pending

### Milestone 11 — Obtain Explicit Approval Before Public Deployment
- [ ] Demonstrate necessity for any hosting contingency >$0/month
- [ ] Obtain explicit approval before public deployment
- [ ] No paid services, paid trials, persistent disks, or paid databases without approval
- **Status:** ✅ Complete (approval recorded 2026-12-20)

### Milestone 12 — Deploy and Independently Verify the Production Website
- [ ] Deploy to Render free tier
- [ ] Independent verification of production website functionality
- [ ] Post-deployment monitoring checklist
- [ ] Public launch announcement
- **Status:** ⏳ Pending

---

**File location:** `/workspaces/app/ROADMAP.md`
**Last updated:** 2026-12-20
**Version:** 1.1 (revised for Phase II deficiencies)
