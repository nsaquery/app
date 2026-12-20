# Decisions — Federal No Surprises Act Query Project

## Material Decisions and Rationale

### D1: Free Model Router as Primary LLM
- **Decision:** Use OpenRouter's `openrouter/openrouter/free` as the default model for all agents
- **Rationale:** Project budget reserves the $10 prepaid model budget for future approved use only; free models satisfy all required capabilities (coding, analysis, writing) without cost
- **Date:** 2026-12-20
- **Overrides:** Individual agents may be escalated to stronger models when necessary, with explicit documentation

### D2: No Paid Services, No Persistent Disks, No Paid Databases
- **Decision:** All infrastructure runs on free tiers (Render free hosting, DuckDB local file storage, remote object storage free tier)
- **Rationale:** Project charter explicitly prohibits paid services without explicit approval; hosting contingency of $15/month only after demonstrating necessity
- **Date:** 2026-12-20
- **Approval required:** Any hosting contingency or paid resource usage requires explicit project coordinator approval

### D3: DuckDB + Parquet as Data Storage
- **Decision:** Use DuckDB with Parquet files for data storage and querying
- **Rationale:** Lightweight, SQL-capable, columnar Parquet format efficient for the expected data volumes (CMS IDR PUFs are typically millions of rows, not hundreds of millions); Persistent free-tier compatible; supports partitioning, efficient queries, and precomputed reports
- **Date:** 2026-12-20
- **Alternative:** If DuckDB proves unsuitable, evaluate SQLite with spatial extensions or pure Parquet reading via pandas

### D4: Deterministic Calculations Over Generative AI for Statistics
- **Decision:** All numerical results must be produced by deterministic, reproducible calculations; generative AI may not be used for statistical operations
- **Rationale:** Charter section 7 explicitly requires "deterministic, reproducible calculations rather than generative artificial intelligence"; independent statistical auditor must reproduce calculations using a different computational implementation
- **Date:** 2026-12-20

### D5: Preserve Raw Source Values Alongside Normalized Values
- **Decision:** Never silently merge uncertain entity identities; preserve original CMS entity names alongside any normalized/standardized versions
- **Rationale:** Charter section 6 explicitly: "Preserve raw source values alongside normalized values. Never silently merge uncertain entity identities." This is a core data engineering principle
- **Date:** 2026-12-20

### D6: Website Independent of Owner's Computer
- **Decision:** The deployed website must operate independently of the owner's computer and development agents
- **Rationale:** Charter section 8: "The deployed website must operate independently of the owner's computer and development agents." Render free tier hosting ensures this
- **Date:** 2026-12-20

### D7: >=100 End-to-End Validation Scenarios
- **Decision:** Develop at least 100 distinct validation scenarios covering ordinary searches, combined filters, missing data, unusual records, corrected releases, outliers, pagination, sorting, and exports
- **Rationale:** Charter section 7: "Develop at least 100 distinct end-to-end validation scenarios"; regression testing required after material changes; block publication of materially inaccurate results
- **Date:** 2026-12-20

### D8: Neutral, Accessible, Mobile-Friendly Public Interface
- **Decision:** Professional, neutral design; accessible (WCAG contrast minimums); mobile-first responsive layout; no advertising; no mandatory user accounts; no unnecessary visitor tracking
- **Rationale:** Charter section 9; ensures the site serves its intended audience broadly without commercial or tracking overhead
- **Date:** 2026-12-20

### D9: AI Assistance Disclosure and Research Integrity
- **Decision:** Disclose AI assistance clearly; distinguish deterministic results from AI-assisted entity matching/research/interpretation; provide original source links, methodologies, known limitations; corrections log; anonymous public contact; statement of independence from government
- **Rationale:** Charter sections 9 and 10; transparency and research integrity requirements
- **Date:** 2026-12-20

### D10: Owner Anonymity Protection
- **Decision:** Protect the owner's public anonymity to the maximum lawful and practical extent; audit all outputs for accidental disclosure; maintain separation from employer systems
- **Rationale:** Charter section 11; legal and ethical requirement for the project
- **Date:** 2026-12-20

---

**File location:** `/workspaces/app/DECISIONS.md`
**Last updated:** 2026-12-20
**Version:** 1.0