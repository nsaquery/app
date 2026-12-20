# RESEARCH_QUESTIONS.md

**Project:** Federal No Surprises Act Query — Research & Policy Innovation Agent  
**Purpose:** Curated, prioritized research questions with rationale and suggested methods.  
**Last updated:** 2026-12-20  

---

## Prioritized Research Questions

### RQ1 — Unusually Large Arbitration Awards vs. Suspected Reporting Errors (Priority: HIGH)

**Question:** What distinguishes a legitimately large arbitration award from a suspected data reporting error, and can we identify unusual awards in the CMS IDR data for Rhode Island and nationally?  

**Rationale:** Some disputes have very high offer-to-QPA ratios or absolute award amounts. Unusually high values may be legitimate (complex surgeries, high-cost procedures) or may be caused by mis-keyed values, decimal misplacement, unit errors, wrong QPA denominators, or misaligned field mappings in CMS public use files.  

**Suggested methods:**  
1. Compute absolute award amounts and offer-to-QPA ratios by dispute, service line, provider, and geographic region.  
2. Flag records exceeding thresholds (e.g., awards > $100,000 or offer-to-QPA ratio > 50x).  
3. Use percentile rankings (99th, 99.9th) within service code, provider specialty, and place of service to identify outliers within comparable peer groups.  
4. Cross-reference with QPA, offer, service description, provider/facility type, and location.  
5. Check for decimal misplacement (values 10x/100x/1000x typical peer median).  
6. Compare award against QPA to identify implausible ratios.  
7. **Do not infer misconduct from statistical anomalies.** Label suspected errors as "suspected data errors" only.  

**Rhode Island initial focus:**  
- Use Location of Service = "RI" or state="RI" filter, or Geographical Region field.  
- Compare RI awards against national distribution for same service codes.  
- Identify if RI has unusually high concentration of outliers.  

**Nationally reusable functionality:**  
- All threshold logic parameterized (state, service code, period, provider, award size, ratio).  
- Not hard-coded to RI; any state/region/county/CBSA can be selected.  

---

### RQ2 — Win Rate & Outcome Patterns by Provider/Insurer (Priority: HIGH)

**Question:** How do IDR outcomes (issuer win vs. provider win) vary by provider type, insurer, service code, and geography?  

**Rationale:** Researchers, regulators, and journalists need to see whether certain provider types (e.g., large corporate groups) systematically win more disputes or receive higher awards.  

**Suggested methods:**  
1. Aggregate outcomes (win rate, median award, median ratio) by provider/facility group name, provider NPI, insurer parent company, and service code.  
2. Control for place of service and specialty to avoid confounding.  
3. Compare against CMS-reported national benchmarks.  

---

### RQ3 — Entity Normalization & Affiliation Mapping Accuracy (Priority: HIGH)

**Question:** How accurately can provider entity names be matched across CMS PUF releases and against external registries (NPPES/NPI)?  

**Rationale:** Entity-name variations and corporate affiliations are critical for longitudinal analysis (see KNOWN_ISSUES K2/K8).  

**Suggested methods:**  
1. Match provider/facility names to NPPES NPI registry using exact, partial, and fuzzy matching.  
2. Preserve raw source names alongside normalized versions.  
3. Flag uncertain matches and never silently merge identities.  
4. Validate accuracy against a human-labeled gold standard set.  

---

### RQ4 — Geographic Analysis of IDR Activity (Priority: MEDIUM-HIGH)

**Question:** How is IDR activity concentrated geographically (state, county, CBSA, rural/urban), and how does it relate to provider supply and market concentration?  

**Rationale:** Investigative journalism and policy research frequently focus on geographic hotspots (e.g., specific states or hospital markets).  

**Suggested methods:**  
1. Join Location of Service to state/county/CBSA crosswalks.  
2. Compute disputes per capita using Census population denominators.  
3. Visualize concentration with choropleth maps and heatmaps.  
4. Clearly caveat: IDR activity is not equivalent to out-of-network market share.  

---

### RQ5 — Procedure-Level Analysis (Priority: MEDIUM-HIGH)

**Question:** Which procedures (CPT/HCPCS codes) generate the most disputes and highest awards, and how do offers differ from QPA by procedure?  

**Suggested methods:**  
1. Group by Type of Service Code, Service Code, Item or Service Description.  
2. Calculate median offer, QPA, award, and offer-to-QPA ratio by procedure.  
3. Compare against Medicare reimbursement rates for the same CPT codes.  

---

### RQ6 — QPA vs. Offers: Are offers systematically anchored to QPA? (Priority: MEDIUM)

**Question:** Are provider and insurer offers systematically anchored around QPA, and does anchoring differ by provider type, specialty, or geography?  

**Suggested methods:**  
1. Compute provider offer as % of QPA and insurer offer as % of QPA distributions.  
2. Compare across provider specialty, facility size, health plan type.  
3. Examine whether "QPA as % of median QPA" varies systematically.  

---

### RQ7 — Temporal Trends in IDR Activity (Priority: MEDIUM)

**Question:** How has IDR filing volume, outcomes, and award size changed over reporting periods?  

**Suggested methods:**  
1. Aggregate by reporting period (quarter/year).  
2. Watch for corrected releases and period gaps (K4/K5).  
3. Use time-series charts with clear period-boundary caveats.  

---

### RQ8 — Certified IDR Entity Performance (Priority: MEDIUM)

**Question:** Do certified IDR entities differ in outcome distributions, award sizes, or processing times?  

**Suggested methods:**  
1. Group by IDR entity certification status and IDRE Compensation.  
2. Compare "Length of Time to Make Determination" distributions.  
3. Flag small-sample issues (suppression).  

---

### RQ9 — Commercial Rates vs. Medicare Reimbursement (Priority: LOW-MEDIUM)

**Question:** How do IDR awards compare to Medicare reimbursement rates and commercial negotiated rates for the same procedures?  

**Suggested methods:**  
1. Join to CMS PFS/OPPS reimbursement data by CPT code.  
2. Join to Transparency in Coverage (TiC) negotiated rate data where available.  
3. Compute award-to-Medicare and award-to-commercial ratios.  

---

### RQ10 — Suppression & Data Quality Impact on Analyses (Priority: MEDIUM)

**Question:** How do CMS suppression rules and data quality issues (schema evolution, duplicates, zero QPAs) affect reported statistics?  

**Suggested methods:**  
1. Quantify suppressed/null records per release.  
2. Simulate the effect of suppression on median statistics.  
3. Document sensitivity of results to missing data handling.  

---

## Methodological Notes

- All calculations must be deterministic and reproducible (Section 6.1).  
- Denominators, exclusions, missing values, and suppression rules must be documented.  
- Flexible, user-configurable grouping/filtering is preferred over hard-coded reports.  
- No inference of misconduct from statistical anomalies.  
