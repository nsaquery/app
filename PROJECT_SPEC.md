# Federal No Surprises Act Query — Project Specification

**Purpose:** This document establishes the persistent project specifications, agent configurations, and project records that allow new sessions, agents, and models to resume work without relying on conversation history. It is the single source of truth for project scope, architecture, data engineering, statistical integrity, research integrity, security, and deployment requirements.

---

## 1. Core Mission

Build a free, publicly accessible website enabling researchers, policymakers, attorneys, journalists, and other users to explore federal Independent Dispute Resolution (IDR) data under the No Surprises Act. The site queries CMS public use files, provides transparent entity normalization and verified affiliation information, and offers filters, comparisons, statistics, and exports.

**Primary source:** https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports

---

## 2. Persistent Organizational Structure

Nine specialized agents coordinate the development workflow:

| Agent | Role |
|-------|------|
| `project_coordinator` | Coordinates workflow and delegates tasks to subagents |
| `data_engineer` | Data modeling, transformation, and storage design |
| `application_developer` | Feature implementation, services, and integration |
| `independent_statistical_auditor` | Verifies data analysis and statistical claims |
| `independent_quality_assurance_tester` | Testing, QA, and validation |
| `healthcare_researcher` | Healthcare domain expertise and medical data context |
| `security_infrastructure_specialist` | Security, deployment, and infrastructure review |
| `research_integrity_disclosure_specialist` | Research ethics, transparency, and disclosures |
| `research_policy_innovation_agent` | Research and policy innovation: literature review, research questions, feature proposals, gap analysis, dataset/crosswalk assessment, and feasibility evaluation |

### Agent Model Configuration (OpenRouter Free Models Router)

All agents default to `openrouter/openrouter/free`. Individual agent model overrides are configured in `.opencode/agents/<name>.md` frontmatter. Escalation to stronger models may be necessary for complex tasks but must be explicitly documented.

### Persistent Records (maintained in repository root)

- **AGENTS.md** — Agent definitions and responsibilities (see section 3)
- **PROJECT_SPEC.md** — This document
- **ROADMAP.md** — Milestone roadmap and execution sequence
- **PROGRESS.md** — Current progress tracking, last updated timestamps, checkpoint status
- **DECISIONS.md** — Material decisions and their rationale
- **VALIDATION.md** — Statistical integrity, QA test scenarios, validation framework
- **KNOWN_ISSUES.md** — Known limitations, data quality issues, open questions
- **RESEARCH_LITERATURE.md** — Catalogued review of published research, government reports, working papers, investigative journalism, and competing analytical platforms (maintained by `research_policy_innovation_agent`)
- **RESEARCH_QUESTIONS.md** — Curated, prioritized research questions with rationale and suggested methods (maintained by `research_policy_innovation_agent`)
- **FEATURE_PROPOSALS.md** — Feature proposals with status, rationale, feasibility, cost, and human approval record (maintained by `research_policy_innovation_agent`)
- **RESEARCH_GAPS.md** — Identified analytical gaps, missing datasets/crosswalks, and replication/extension opportunities (maintained by `research_policy_innovation_agent`)

### Feature Approval Workflow (Human Approval Required)

Substantive website features (new reports, filters, statistics, visualizations, dataset integrations, or grouping capabilities) require recorded human approval before implementation: `research_policy_innovation_agent` drafts proposals in FEATURE_PROPOSALS.md (`AWAITING APPROVAL`); after explicit human approval (`APPROVED`) is recorded, the coordinator may delegate implementation to development agents. Flexible, user-configurable analytical capabilities are prioritized over narrowly predefined reports. Statistical anomalies are never presented as evidence of misconduct; suspected reporting errors are labeled as suspected errors only.

---

## 3. AGENTS.md — Agent Definitions (Existing)

Contains the nine-agent table from the workflow specification. Each agent has a corresponding `.md` file in `.opencode/agents/` with frontmatter specifying `description`, `mode`, and `model`. Agent bodies contain the role-specific instructions.

---

## 4. Technical Architecture Roadmap

### 4.1 ROADMAP.md — Milestone Roadmap

See ROADMAP.md for the milestone breakdown.

### 4.2 Technical Architecture (documented here)

The project will use:

- **Data storage:** DuckDB with Parquet on remote object storage (AWS S3 compatible, free tier), or local file-based DuckDB during development
- **Ingestion pipeline:** Python scripts using requests + lxml/BeautifulSoup for CMS PDF/HTML parsing; data transformation via pandas; storage via DuckDB `COPY` to Parquet
- **Application framework:** Python Flask or FastAPI with a Jinja2 template frontend
- **Frontend:** Vanilla JS / HTML / CSS — mobile-friendly, accessible, neutral styling
- **Back-end queries:** Parameterized SQL against DuckDB; no ORM to keep it lightweight
- **Exports:** CSV and Excel via `pandas.DataFrame.to_csv()` / `to_excel()` with reproducibility metadata
- **Hosting:** Render free tier (static site or Python app); DuckDB file on Render ephemeral storage or remote S3
- **CI/CD:** GitHub Actions for pipeline runs, validation, and deployment checks
- **No paid services, no persistent disks, no paid databases** beyond the $10 prepaid model budget (reserved for future approved use)

---

## 5. Data Engineering — Initial Inventory Plan

### 5.1 CMS IDR Dataset Inventory

The primary data source is the CMS No Surprises Act Independent Dispute Resolution reports page:

https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports

The ingestion pipeline will inventory:

- All available historical CMS Public Use Files (PUFs)
- Associated documentation (codebooks, errata, errata summaries)
- Reporting periods and release dates
- Schema versions and changes across releases
- Entity name variations and affiliation mapping files
- Suppression rules and suppression flags
- Download URLs and checksums (MD5/SHA256)

### 5.2 Reproducible Ingestion Pipeline Requirements

- **Schema changes:** Pipeline must detect and adapt to schema evolution across releases
- **Missing data:** Preserve missing/NULL values; do not silently impute
- **Duplicate records:** Track and report; deduplicate only where CMS explicitly does
- **Corrected releases:** Support re-ingesting corrected data; maintain dataset version lineage
- **Entity-name variations:** Preserve raw source names alongside normalized names; never silently merge uncertain identities
- **Source manifests:** For each PUF, record: download URL, retrieval date, checksum, schema version, CMS release number, any errata notes
- **Transformation records:** Log each data transformation step (filtering, normalization, dedup) with inputs and outputs counts
- **Dataset versions:** Maintain a `dataset_versions` table tracking CMS release number, release date, file hash, and pipeline version
- **Incremental updates:** Staging table → validation → promotion to production; rollback to prior version if needed
- **Avoid committing large datasets to GitHub** — use .gitignore patterns for Parquet/large data files; only commit manifests, schemas, and transformation records
- **GitHub Actions** for scheduled ingestion, validation, and pipeline runs

---

## 6. Statistical Integrity — Core Principles

All numerical website results must be produced by deterministic, reproducible calculations rather than generative AI.

### 6.1 Key Distinctions

- **Disputes vs. service lines vs. batches vs. determinations:** A dispute may have multiple service lines; a service line may span multiple batches; determinations are the final outcomes
- **Median ratio vs. ratio of medians:** The site will clearly distinguish these; median ratio = median of individual ratios; ratio of medians = median ratio divided by median ratio of comparator
- **Zero QPA handling:** Never calculate ratios using zero QPAs; suppress or flag such cases
- **Selected offers vs. verified actual payments:** Distinguish between initial offer and determined/actual payment
- **IDR data is NOT representative** of all out-of-network healthcare services

### 6.2 Required Documentation

- Denominators, weighting, exclusions, missing values, suppressed information
- Source links, reporting periods, dataset versions, update dates
- Methodologies and calculation definitions
- Exclusions and known limitations
- Warnings about small samples, uncertain affiliations, missing information, outliers, incomplete reporting periods

---

## 7. Research Integrity and Disclosure

### 7.1 AI Assistance Disclosure

The website was developed with AI assistance. Deterministic statistical results are clearly distinguished from AI-assisted entity matching, research, or interpretation.

### 7.2 Transparency Requirements

- Original source links, reporting periods, dataset versions, update dates
- Methodologies, calculation definitions, exclusions, known limitations
- Corrections log with timestamps and change descriptions
- Anonymous public contact mechanism (no requirement for user accounts)
- Statement that the website is independent of government and intended for informational and research purposes only, not legal, medical, financial, or reimbursement advice

### 7.3 Small-Sample and Uncertainty Warnings

Warnings about:
- Small sample sizes
- Uncertain affiliations
- Missing information
- Outliers
- Incomplete reporting periods

---

## 8. Infrastructure and Operating Costs

### 8.1 Existing Infrastructure

- Private GitHub repository: `nsaquery/app`
- Render workspace
- GitHub Actions for CI/CD

### 8.2 Hosting Plan

- **Begin with Render's free hosting tier**
- No provision of paid services, paid trials, persistent disks, or paid databases
- **Hosting contingency of up to $15/month** may be considered only after demonstrating necessity and obtaining explicit approval
- Evaluate DuckDB, Parquet, remote object storage, GitHub Actions, and lightweight application frameworks based on actual data volumes

### 8.3 Resource Constraints

- Ephemeral storage on Render (limits apply)
- Cold starts on free tier
- Memory limits (typically 512MB–1GB on free tier)
- Concurrency limits
- Query performance considerations for DuckDB on small datasets
- Partitioning, efficient queries, precomputed reports, and caching as appropriate

### 8.4 Security Infrastructure

- Least-privilege access
- Secure credential handling (never committed to Git)
- Parameterized read-only queries against the data
- Rate limits and resource limits
- Minimal visitor logging (no unnecessary tracking)
- Authenticated administrative functions only

---

## 9. Public Interface

### 9.1 Navigation

Home | Explore | Compare | Reports | Downloads | Methodology | Data Status | About

### 9.2 Interface Requirements

- Professional, neutral, accessible, and mobile-friendly design
- Useful visualizations with clear explanations
- Intuitive filtering (exact, partial, fuzzy name matching)
- Clear distinctions between deterministic results and AI-assisted processes
- No advertising, unnecessary visitor tracking, mandatory user accounts, or AI dependency for ordinary queries

---

## 10. Anonymity and Security

### 10.1 Owner Anonymity

- Protect the owner's public anonymity to the maximum lawful and practical extent
- Do not publicly disclose identity, employer, location, personal contact information, or professional affiliations
- Audit Git author information, deployment metadata, application files, error messages, documentation, and public contact mechanisms for accidental disclosure

### 10.2 Access Controls

- Least-privilege access for all administrative functions
- Secure credential handling — no credentials in environment variables publicly exposed
- Parameterized read-only queries against data
- Rate limits and resource limits for API endpoints
- Minimal visitor logging (no IP retention beyond analytics scope)

### 10.3 Separation from Employer Systems

- Maintain strict separation from employer systems, accounts, and nonpublic materials

### 10.4 Backup and Recovery

- Maintain backup, recovery, migration, rollback, and emergency shutdown procedures

### 10.5 Audit Requirements

- Regular audits of all the above for accidental disclosure
- Maintain separation from employer systems

---

## 11. Execution Sequence

The project proceeds through these milestones (from the charter):

1. Establish persistent project specifications, agent configurations, and safe routine permissions
2. Inventory CMS datasets and review their structure and documentation
3. Select and document an appropriate technical architecture
4. Build the ingestion pipeline
5. Build a functioning minimum viable website
6. Implement core searches, statistics, comparisons, and exports
7. Conduct independent statistical and application validation
8. Expand historical coverage and research reports
9. Conduct performance, security, anonymity, and disclosure reviews
10. Prepare deployment configuration and operational documentation
11. Obtain explicit approval before public deployment or paid resource usage
12. Following approval, deploy and independently verify the production website

---

## 12. Immediate Next Steps

- [ ] Save PROJECT_SPEC.md as persistent record (in progress)
- [ ] Configure opencode.jsonc with safe routine permissions
- [ ] Inventory CMS IDR datasets (fetch primary source, catalog available PUFs)
- [ ] Initialize ROADMAP.md, PROGRESS.md, DECISIONS.md, VALIDATION.md, KNOWN_ISSUES.md
- [ ] Begin building the ingestion pipeline
- [ ] Build minimum viable website with search and filter functionality
- [ ] Design and implement >=100 end-to-end validation scenarios
- [ ] Conduct independent statistical audit and QA testing
- [ ] Review security, anonymity, and disclosure requirements
- [ ] Prepare deployment configuration
- [ ] Obtain explicit approval before public deployment

---

**Document Revision:** 1.0 — Initial charter save
**Date:** 2026-12-20
**Session:** Persistent project setup — no conversation history dependency