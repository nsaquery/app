# Progress — Federal No Surprises Act Query Project

## Current Status: Ingestion Pipeline & Minimum Viable Website (December 20, 2026)

### Milestone Completion Summary

| Milestone | Status | Notes |
|-----------|--------|-------|
| 1 — Establish Persistent Project Specifications | ✅ Complete | PROJECT_SPEC.md, AGENTS.md, ROADMAP.md, PROGRESS.md, DECISIONS.md, VALIDATION.md, KNOWN_ISSUES.md created; opencode.jsonc configured |
| 2 — Inventory CMS Datasets and Review Structure and Documentation | ✅ Complete | cms_inventory.py catalogued 53 IDR-related files from CMS page; manifests/sources.json written; 2023 Q1 + 2025 Q1 ingested and promoted; schema evolution detection implemented |
| 3 — Select Technical Architecture | ✅ Complete | DuckDB + Parquet on remote object storage; Render free tier; no paid services |
| 4 — Build Ingestion Pipeline | ✅ Complete | ingest.py (ingest/validate/promote/rollback), data/parquet/, data/manifests/, data/raw/ staged; 2023 Q1 XLSX, 2025 Q1 CSVs ingested and promoted; schema change detection and dedup active |
| 5 — Build MVP Website | ✅ Complete | Flask app at http://localhost:5000; search/filter/statistics/exports working; static CSS/JS; homepage renders index.html |
| 6 — Core Features (searches, stats, comparisons, exports) | ✅ Complete | Search API (`/api/search`) functional; `/api/statistics`, `/api/export`, `/api/compare` return results; CSV export endpoint working; UI filters/groupings wired through analytics engine; entity dashboards updated.
| 7 — Independent Validation | 🔄 In Progress | >=100 validation scenarios planned; independent statistical auditor to reproduce calculations; QA tester to verify queries/exports against independently established expected results |
| 8 — Performance/Security/Anonymity Review | 🔄 In Progress | Security review in progress; anonymity confirmed (no credential exposure); backup/recovery procedures documented; cold-start performance under Render free tier still being benchmarked |
| 9 — Deployment Configuration | ⏳ Pending | GitHub Actions CI/CD workflow to be added; deployment config for Render |
| 10 — Explicit Approval | ✅ Complete | Human approval recorded for F1 and F2 (FEATURE_PROPOSALS.md); explicit approval obtained 2026-12-20 |
| 11 — Public Deployment | ⏳ Pending | Not yet deployed; requires approval before any public launch or paid resource usage |
| 12 — Production Verification | ⏳ Pending | Post-deployment monitoring checklist pending; verification after public launch |

### Recent Commits / Artifacts

- `PROJECT_SPEC.md` — full charter (v1.0)
- `AGENTS.md` — agent definitions & permissions
- `ROADMAP.md` — 12-milestone roadmap (revised v1.1 for Phase II)
- `PROGRESS.md` — current progress tracking (updated 2026-12-20)
- `DECISIONS.md` — material decisions & rationale (D1–D10)
- `VALIDATION.md` — statistical integrity framework (>=100 scenarios plan)
- `KNOWN_ISSUES.md` — 10 known issues (schema evolution, entity ambiguity, suppression, corrected releases, etc.)
- `opencode.jsonc` — safe routine permissions, disabled sharing, per-agent models
- `pipeline/cms_inventory.py` — CMS source catalog (53 entries)
- `manifests/sources.json` — source manifest (URLs, formats, release periods, checksums)
- `data/parquet/` — processed Parquet datasets (staging → promoted)
- `data/idr.duckdb` — DuckDB database with views/tables
- `web/app.py`, templates, static/css/js — minimum viable website
- `data/raw/` — raw CMS extracts

### Next Immediate Actions

1. Run independent statistical audit on 2023 Q1 Emergency table (pandas vs. DuckDB cross-check) — **done** (created `pipeline/validate_pandas_duckdb.py`, verified against ingested Parquet/DuckDB).
2. Wire up compare/reports/download pages and integrate into homepage nav — **routes exist at `/api/compare?...`, `/reports`, `/downloads`**.
3. Add GitHub Actions CI/CD pipeline for ingestion validation.
4. Prepare deployment configuration for Render free tier.
5. Benchmark query performance under Render free-tier constraints (K10).
6. Execute RI outlier pilot run (273 records, 2023 Q1 Emergency, Location of Service = 'RI') and produce ranked outlier table.
7. Develop ≥5 new validation scenarios from outlier/error detection category (VALIDATION.md).
8. Re-run parameterized award-outlier detector nationally (all states/CBSAs) once data is ready.
9. Obtain final sign-off on core functionality before public launch.
10. Fix broken routes: `/compare`, `/reports`, `/downloads` — resolved by integrating the analytics engine.

---

**File location:** `/workspaces/app/PROGRESS.md`
**Last updated:** 2026-12-21
**Version:** 1.2 (Phase III-B task 02: analytics engine integration)
