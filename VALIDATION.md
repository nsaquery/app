# Validation — Federal No Surprises Act Query Project

## Statistical Integrity Framework

### Core Principles

1. **All numerical results must be deterministic and reproducible** — no generative AI for statistical operations
2. **Careful distinction of units** — disputes vs. service lines vs. batches vs. determinations; median ratio vs. ratio of medians; selected offers vs. verified actual payments
3. **Document denominators, weighting, exclusions, missing values, and suppressed information**
4. **Do not present IDR data as representative of all out-of-network healthcare services**
5. **Zero QPA handling** — never calculate ratios using zero QPAs

### Independent Statistical Auditor Workflow

The independent statistical auditor will:

1. Obtain original source data (CMS Public Use Files)
2. Independently reproduce all calculations using a different computational implementation (e.g., Python + pandas vs. DuckDB SQL)
3. Report any discrepancies or unsupported claims
4. Verify that all denominators are correctly specified
5. Confirm that no ratios use zero QPAs
6. Confirm that suppression rules are correctly applied
7. Distinguish median ratios from ratios of medians in all outputs

### Independent Quality Assurance Tester Workflow

The independent QA tester will:

1. Test actual website queries and exports against independently established expected results
2. Develop >=100 distinct end-to-end validation scenarios
3. Cover the following scenario categories:
   - **Ordinary searches** (n≈20): Provider name search, insurer name search, basic filter combinations
   - **Combined filters** (n≈30): Geography + procedure category; period + party; arbitration entity + outcome
   - **Missing data** (n≈15): Suppressed values, null QPAs, empty reporting periods
   - **Unusual records** (n≈10): Outlier payment offers, extreme QPAs, zero-dispute periods
   - **Corrected releases** (n≈5): Re-ingesting a corrected CMS release and verifying version tracking
   - **Outliers** (n≈5): Extreme values that test suppression or filtering boundaries
   - **Pagination** (n≈8): Result set pagination across multiple pages; verify no data loss or duplication
   - **Sorting** (n≈8): Sort by different fields; verify sort order matches declared methodology
   - **Exports** (n≈14): CSV export reproducibility; Excel export with metadata; verify exported data matches displayed results
4. Record and report any bugs, quality issues, or bias without bias
5. Block publication of materially inaccurate results

### Validation Scenario Taxonomy (>=100 total)

| Category | Focus | Scenario Count |
|----------|-------|----------------|
| Ordinary searches | Basic provider/insurer searches | 20 |
| Combined filters | Multi-field filter combinations | 30 |
| Missing data | Suppressed/null handling | 15 |
| Unusual records | Outliers and edge cases | 10 |
| Corrected releases | Re-ingestion and version tracking | 5 |
| Outliers | Extreme value testing | 5 |
| Pagination | Multi-page result navigation | 8 |
| Sorting | Multi-field sort order verification | 8 |
| Exports | CSV and Excel reproducibility | 14 |
| **Total** | | **>=100** |

### Regression Testing

- After any material change to the pipeline, website, or calculations, re-run the full validation suite
- Any failure blocks publication of affected results
- Maintain a CHANGES document tracking what changed and which scenarios were re-run

### Expected Results Documentation

For each calculation on the website, the following must be documented:

- **Denominator specification** — what population the number is computed from
- **Weighting** — if applicable, how weights are used
- **Exclusions** — what records are excluded and why
- **Missing value treatment** — how nulls/missing data are handled
- **Suppression rules** — what small-cell suppression is applied
- **Calculation definition** — precise formula
- **Dataset version** — which CMS PUF release
- **Reporting period** — which period the data covers

---

**File location:** `/workspaces/app/VALIDATION.md`
**Last updated:** 2026-12-20
**Version:** 1.0