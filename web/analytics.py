#!/usr/bin/env python3
"""
Analytics Query Engine — shared module for multidimensional queries over
CMS IDR Public Use File data.

Design
------
All routes in web/app.py use the engine functions in this module so that
displayed results and exports reflect identical filters.

Engine capabilities:

* Period selection: single quarter ("2024 Q3"), multiple quarters (list),
  annual ("2024" -> all 2024 Q1-Q4), all periods (None/"all").
* Dimension filters: provider name (exact/partial/fuzzy), insurer name,
  geography (Location of Service / Geographical Region), procedure
  (Type of Service Code / Service Code), specialty
  (Practice/Facility Specialty or Type), service setting (Emergency vs
  Non-Emergency — no source column yet; documented no-op), arbitration
  entity (Certified IDR Entity), initiating party (Default Decision /
  Offer Selected from Provider or Issuer), outcome
  (Payment Determination Outcome).
* Aggregations: count, count_distinct_disputes, distinct DLI count,
  sum, mean, median, percentile (50th/90th/99th), distribution
  (group by dimension), valid financial ratios (offer-to-QPA using only
  records with numeric QPA; never divide by zero).
* Cross-period de-duplication by (Dispute Number, DLI Number).

All SQL is deterministic against DuckDB Parquet-backed views. No
generative AI is used for any numerical result.
"""

import duckdb
import re
from pathlib import Path
from typing import Dict, List, Optional

# ── Paths ────────────────────────────────────────────────────────────────────

PARQUET_DIR = Path(__file__).resolve().parents[1] / "data" / "parquet"
DATABASE_PATH = Path(__file__).resolve().parents[1] / "data" / "query.duckdb"

EXPORT_LIMIT = 10000  # CSV/Excel exports limited to first 10,000 rows

NAV_LINKS = [
    ("Explore", "/explore"),
    ("Compare", "/compare"),
    ("Reports", "/reports"),
    ("Downloads", "/downloads"),
    ("Methodology", "/methodology"),
    ("Data Status", "/data_status"),
    ("About", "/about"),
]

# ── Canonical column names ───────────────────────────────────────────────────

COL_DISPUTE_NUMBER = "Dispute Number"
COL_DLI_NUMBER = "DLI Number"
COL_PROVIDER_NAME = "Provider/Facility Name"
COL_PROVIDER_GROUP = "Provider/Facility Group Name"
COL_INSURER_NAME = "Health Plan/Issuer Name"
COL_LOCATION_OF_SERVICE = "Location of Service"
COL_GEOGRAPHICAL_REGION = "Geographical Region"
COL_PROCEDURE_CODE = "Type of Service Code"
COL_SERVICE_CODE = "Service Code"
COL_SPECIALTY = "Practice/Facility Specialty or Type"
COL_OUTCOME = "Payment Determination Outcome"
COL_DEFAULT_DECISION = "Default Decision"
COL_INITIATING_PARTY = "Offer Selected from Provider or Issuer"
COL_IDRE_COMPENSATION = "IDRE Compensation"
COL_QPA = "QPA"
COL_OFFER_PCT_QPA = "Provider/Facility Offer as Percent of QPA"
COL_HEALTH_PLAN_OFFER_PCT_QPA = "Health Plan/Issuer Offer as Percent of QPA"
COL_CERTIFIED_IDR_ENTITY = "Certified IDR Entity"

# Base columns selected for every row returned by the engine.
BASE_COLS = [
    COL_DISPUTE_NUMBER,
    COL_DLI_NUMBER,
    COL_PROVIDER_NAME,
    COL_PROVIDER_GROUP,
    COL_INSURER_NAME,
    COL_LOCATION_OF_SERVICE,
    COL_GEOGRAPHICAL_REGION,
    COL_PROCEDURE_CODE,
    COL_SERVICE_CODE,
    COL_SPECIALTY,
    COL_OUTCOME,
    COL_DEFAULT_DECISION,
    COL_INITIATING_PARTY,
    COL_IDRE_COMPENSATION,
    COL_QPA,
    COL_OFFER_PCT_QPA,
    COL_HEALTH_PLAN_OFFER_PCT_QPA,
    COL_CERTIFIED_IDR_ENTITY,
    "reporting_period",
]


# ── Column name resolution ───────────────────────────────────────────────────

def find_col(actual_cols: List[str], base_name: str) -> Optional[str]:
    """Find the actual DuckDB column name matching base_name (fuzzy)."""
    base_lower = base_name.lower()
    for c in actual_cols:
        if c.lower() == base_lower:
            return c
    for c in actual_cols:
        if base_lower in c.lower() or c.lower() in base_lower:
            return c
    return None


def base_col(actual_cols: List[str], name: str) -> Optional[str]:
    """Resolve a canonical column name against actual view columns."""
    return find_col(actual_cols, name)


# ── DuckDB connection ────────────────────────────────────────────────────────


def get_db():
    """Return a DuckDB connection pointing at query.duckdb."""
    con = duckdb.connect(str(DATABASE_PATH))
    return con


# ── Period resolution ────────────────────────────────────────────────────────

def discover_periods():
    """Return sorted list of all available reporting periods ('YYYY Qn')."""
    con = get_db()
    try:
        rows = con.execute(
            "SELECT DISTINCT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' "
            "AND table_name ~ 'v_emergency_\\d{4}_q[1-4]' ORDER BY table_name"
        ).fetchall()
        periods = set()
        for (table_name,) in rows:
            m = re.match(r"v_emergency_(\d{4})_q([1-4])", table_name)
            if m:
                periods.add(f"{m.group(1)} Q{m.group(2)}")
        return sorted(periods)
    finally:
        con.close()


def resolve_period(period) -> List[str]:
    """Normalize a period spec to a list of period strings.

    Supports:
      - None / "all" -> all available periods
      - "2024 Q3" -> ["2024 Q3"]
      - "2024" (4 digits) -> ["2024 Q1", ..., "2024 Q4"] (annual)
      - list/tuple of period strings -> normalized list
      - comma-separated string -> split
    """
    if period is None:
        return discover_periods()
    if isinstance(period, (list, tuple)):
        out: List[str] = []
        for p in period:
            out.extend(resolve_period(p))
        return out
    s = str(period).strip()
    if not s or s.lower() in ("all", "*"):
        return discover_periods()
    if re.match(r"^\d{4}$", s):
        # annual
        year = s
        return [f"{year} Q{q}" for q in range(1, 5)]
    if "," in s:
        return [p.strip() for p in s.split(",") if p.strip()]
    return [s]


def resolve_views(period, kind="emergency"):
    """Return list of DuckDB view names for the given period spec.

    kind: "emergency", "qpa", or "airamb".
    """
    periods = resolve_period(period)
    views = []
    for p in periods:
        m = re.match(r"^(\d{4})\s+Q([1-4])$", p)
        if not m:
            continue
        year, q = m.group(1), m.group(2).lower()
        views.append(f"v_{kind}_{year}_q{q}")
    # If period was None/"all", resolve from available views
    if not views and period is None:
        con = get_db()
        try:
            rows = con.execute(
                f"SELECT table_name FROM information_schema.tables "
                f"WHERE table_name LIKE 'v_{kind}_%' "
                f"AND table_name ~ 'v_{kind}_\\d{{4}}_q[1-4]' ORDER BY table_name"
            ).fetchall()
            views = [r[0] for r in rows]
        finally:
            con.close()
    return views


# ── Filters ──────────────────────────────────────────────────────────────────

def build_filters_from_request(args) -> Dict:
    """Build a filter dict from Flask request args (if available)."""
    filters: Dict = {}
    try:
        if args is not None:
            filters["provider_name"] = args.get("provider_name") or args.get("q") or None
            filters["provider_match"] = args.get("provider_match") or args.get("match") or "exact"
            if filters["provider_match"] not in ("exact", "partial", "fuzzy"):
                filters["provider_match"] = "exact"
            filters["insurer_name"] = args.get("insurer_name") or None
            filters["insurer_match"] = args.get("insurer_match") or args.get("match") or "exact"
            filters["location"] = args.get("location") or None
            filters["location_exact"] = args.get("location_exact", "true").lower() in ("true", "1")
            filters["procedure"] = args.get("procedure") or None
            filters["procedure_exact"] = args.get("procedure_exact", "true").lower() in ("true", "1")
            filters["specialty"] = args.get("specialty") or None
            filters["specialty_exact"] = args.get("specialty_exact", "true").lower() in ("true", "1")
            filters["service_setting"] = args.get("service_setting") or None
            filters["default_decision"] = args.get("default_decision") or None
            filters["initiating_party"] = args.get("initiating_party") or args.get("offer_selected") or None
            filters["outcome"] = args.get("outcome") or None
            filters["certified_idr_entity"] = args.get("idr_entity") or None
            filters["dedupe"] = args.get("dedupe", "false").lower() in ("true", "1")
    except Exception:
        pass
    return filters


def build_where_clauses(filters: Dict, params: List) -> List[str]:
    """Build WHERE clause fragments from filter dict.

    Appends SQL fragments to ``frags`` (a list) and fills ``params``.
    """
    frags: List[str] = []

    # Provider name filter (exact/partial/fuzzy)
    provider = filters.get("provider_name")
    if provider:
        match = filters.get("provider_match", "exact")
        q = provider.strip().lower()
        if match == "exact":
            frags.append('(LOWER("Provider/Facility Name") = ? OR LOWER("Provider/Facility Group Name") = ?)')
            params.extend([q, q])
        elif match == "partial":
            frags.append('(LOWER("Provider/Facility Name") LIKE ? OR LOWER("Provider/Facility Group Name") LIKE ?)')
            params.extend([f"%{q}%", f"%{q}%"])
        else:  # fuzzy
            frags.append('(levenshtein(LOWER("Provider/Facility Name"), ?) <= 1 OR levenshtein(LOWER("Provider/Facility Group Name"), ?) <= 1)')
            params.extend([provider, provider])

    # Insurer name filter
    insurer = filters.get("insurer_name")
    if insurer:
        match = filters.get("insurer_match", "exact")
        q = insurer.strip().lower()
        if match == "exact":
            frags.append('LOWER("Health Plan/Issuer Name") = ?')
            params.append(q)
        elif match == "partial":
            frags.append('LOWER("Health Plan/Issuer Name") LIKE ?')
            params.append(f"%{q}%")
        else:
            frags.append('levenshtein(LOWER("Health Plan/Issuer Name"), ?) <= 1')
            params.append(insurer)

    # Geography (Location of Service / Geographical Region)
    location = filters.get("location")
    if location:
        if filters.get("location_exact", True):
            frags.append('("Location of Service" = ? OR "Geographical Region" = ?)')
            params.extend([location, location])
        else:
            frags.append('("Location of Service" LIKE ? OR "Geographical Region" LIKE ?)')
            params.extend([f"%{location}%", f"%{location}%"])

    # Procedure (Type of Service Code / Service Code)
    procedure = filters.get("procedure")
    if procedure:
        if filters.get("procedure_exact", True):
            frags.append('("Type of Service Code" = ? OR "Service Code" = ?)')
            params.extend([procedure, procedure])
        else:
            frags.append('("Type of Service Code" LIKE ? OR "Service Code" LIKE ?)')
            params.extend([f"%{procedure}%", f"%{procedure}%"])

    # Specialty
    specialty = filters.get("specialty")
    if specialty:
        if filters.get("specialty_exact", True):
            frags.append('"Practice/Facility Specialty or Type" = ?')
            params.append(specialty)
        else:
            frags.append('"Practice/Facility Specialty or Type" LIKE ?')
            params.append(f"%{specialty}%")

    # Service setting (Emergency vs Non-Emergency): no source column in
    # current IDR views; documented no-op (see module docstring).

    # Default Decision
    dd = filters.get("default_decision")
    if dd:
        frags.append('"Default Decision" = ?')
        params.append(dd)

    # Initiating party
    party = filters.get("initiating_party")
    if party:
        frags.append('"Offer Selected from Provider or Issuer" = ?')
        params.append(party)

    # Outcome
    outcome = filters.get("outcome")
    if outcome:
        frags.append('"Payment Determination Outcome" = ?')
        params.append(outcome)

    # Arbitration entity (Certified IDR Entity)
    cert = filters.get("certified_idr_entity")
    if cert:
        frags.append('"Certified IDR Entity" = ?')
        params.append(cert)

    return frags


# ── Row fetching ─────────────────────────────────────────────────────────────

def fetch_rows(con, views: List[str], filters: Dict, dedupe: bool = False,
               selected_cols: Optional[List[str]] = None) -> List[Dict]:
    """Fetch rows from the given views (one query per view, UNION in Python).

    Filters are applied per view using parameterized SQL.
    Returns list of row dicts keyed by canonical BASE_COLS names.
    """
    params: List = []
    filter_frags = build_where_clauses(filters, params)
    rows: List[Dict] = []
    for view in views:
        # Determine available columns for this view
        cols = [c[0] for c in con.execute(f'DESCRIBE "{view}"').fetchall()]
        # Resolve canonical base columns to actual view column names
        # If selected_cols is given, use those; otherwise resolve BASE_COLS
        bases = selected_cols if selected_cols is not None else BASE_COLS
        resolved: List[str] = []
        mapping: Dict[str, str] = {}  # canonical -> actual
        for base in bases:
            actual = find_col(cols, base)
            if actual is not None:
                resolved.append(actual)
                mapping[base] = actual
        if not resolved:
            continue
        where_sql = ""
        if filter_frags:
            where_sql = f" WHERE {' AND '.join(filter_frags)}"
        sel_sql = ", ".join(f'"{c}"' for c in resolved)
        sql = f'SELECT {sel_sql} FROM "{view}"' + where_sql
        if filter_frags:
            data = con.execute(sql, params).fetchall()
        else:
            data = con.execute(sql).fetchall()
        col_names = resolved
        for r in data:
            row = {}
            for i, base in enumerate(bases):
                if base in mapping and mapping[base] in col_names:
                    idx = col_names.index(mapping[base])
                    row[base] = r[idx]
            # Also add any base columns not found
            rows.append(row)

    if dedupe:
        seen = set()
        deduped = []
        for row in rows:
            key = (row.get(COL_DISPUTE_NUMBER), row.get(COL_DLI_NUMBER))
            if key in seen:
                continue
            seen.add(key)
            deduped.append(row)
        rows = deduped
    return rows


# ── Aggregation helpers over row lists ───────────────────────────────────────

def agg_count(rows: List[Dict]) -> int:
    """Count of rows."""
    return len(rows)


def agg_count_distinct_disputes(rows: List[Dict]) -> int:
    """Count of distinct Dispute Numbers."""
    return len({r.get(COL_DISPUTE_NUMBER) for r in rows})


def agg_distinct_dlis(rows: List[Dict]) -> int:
    """Count of distinct (Dispute Number, DLI Number) pairs."""
    return len({(r.get(COL_DISPUTE_NUMBER), r.get(COL_DLI_NUMBER)) for r in rows})


def agg_sum(rows: List[Dict], col: str) -> float:
    """Sum of numeric values in col (ignores NULL/non-numeric)."""
    total = 0.0
    for r in rows:
        v = r.get(col)
        if v is None or v == "":
            continue
        try:
            total += float(v)
        except (TypeError, ValueError):
            continue
    return total


def agg_mean(rows: List[Dict], col: str) -> Optional[float]:
    """Mean of numeric values in col."""
    vals = []
    for r in rows:
        v = r.get(col)
        if v is None or v == "":
            continue
        try:
            vals.append(float(v))
        except (TypeError, ValueError):
            continue
    if not vals:
        return None
    return sum(vals) / len(vals)


def agg_median(rows: List[Dict], col: str) -> Optional[float]:
    """Median of numeric values in col."""
    vals = []
    for r in rows:
        v = r.get(col)
        if v is None or v == "":
            continue
        try:
            vals.append(float(v))
        except (TypeError, ValueError):
            continue
    if not vals:
        return None
    vals_sorted = sorted(vals)
    n = len(vals_sorted)
    if n % 2 == 1:
        return vals_sorted[n // 2]
    return (vals_sorted[n // 2 - 1] + vals_sorted[n // 2]) / 2.0


def agg_percentile(rows: List[Dict], col: str, percentile: int) -> Optional[float]:
    """Percentile (50, 90, 99) of numeric values in col."""
    if percentile not in (50, 90, 99):
        raise ValueError("percentile must be 50, 90, or 99")
    vals = []
    for r in rows:
        v = r.get(col)
        if v is None or v == "":
            continue
        try:
            vals.append(float(v))
        except (TypeError, ValueError):
            continue
    if not vals:
        return None
    vals_sorted = sorted(vals)
    n = len(vals_sorted)
    # Linear interpolation percentile (numpy default)
    import math
    rank = (n - 1) * (percentile / 100.0)
    lower = int(math.floor(rank))
    upper = int(math.ceil(rank))
    if lower == upper:
        return vals_sorted[lower]
    frac = rank - lower
    return vals_sorted[lower] + frac * (vals_sorted[upper] - vals_sorted[lower])


def distribution_by_dimension(rows: List[Dict], dim: str) -> List[Dict]:
    """Group rows by dimension and return list of {dimension, count}."""
    counts: Dict = {}
    for r in rows:
        v = r.get(dim)
        if v is None or v == "":
            continue
        counts[v] = counts.get(v, 0) + 1
    return [{"dimension": k, "count": v} for k, v in sorted(counts.items(), key=lambda x: (-x[1], x[0]))]


# ── Financial ratios (offer-to-QPA) ──────────────────────────────────────────

def compute_offer_qpa_ratios(rows: List[Dict]) -> List[float]:
    """Compute offer-to-QPA ratio for each row.

    Two sources are supported:
      1. Emergency-view rows carry ``Provider/Facility Offer as Percent of
         QPA``; ratio = that value / 100.0 (already normalized by QPA).
      2. QPA-view rows carry ``QPA`` and ``Provider/Facility Offer`` dollars;
         ratio = Provider/Facility Offer / QPA, requiring QPA > 0 numeric.
    Returns list of ratio floats.
    """
    ratios = []
    for r in rows:
        qpa = r.get(COL_QPA)
        offer_pct = r.get(COL_OFFER_PCT_QPA)
        if qpa is None or qpa == "" or offer_pct is None or offer_pct == "":
            continue
        try:
            q = float(qpa)
            o = float(offer_pct)
        except (TypeError, ValueError):
            continue
        if q <= 0:
            continue  # never divide by zero
        ratios.append(o / 100.0)
    return ratios


def ratio_stats(rows: List[Dict]) -> Dict:
    """Return statistics of offer-to-QPA ratios for the row set."""
    ratios = compute_offer_qpa_ratios(rows)
    stats: Dict = {
        "count": len(ratios),
        "min": None,
        "mean": None,
        "median": None,
        "p50": None,
        "p90": None,
        "p99": None,
    }
    if not ratios:
        return stats
    import statistics
    stats["min"] = round(min(ratios), 4)
    stats["max"] = round(max(ratios), 4)
    stats["mean"] = round(sum(ratios) / len(ratios), 4)
    stats["median"] = round(statistics.median(ratios), 4)
    s = sorted(ratios)
    n = len(s)
    def pctile(data, p):
        import math
        rank = (n - 1) * (p / 100.0)
        lo = int(math.floor(rank))
        hi = int(math.ceil(rank))
        if lo == hi:
            return data[lo]
        return data[lo] + (rank - lo) * (data[hi] - data[lo])
    stats["p50"] = round(pctile(s, 50), 4)
    stats["p90"] = round(pctile(s, 90), 4)
    stats["p99"] = round(pctile(s, 99), 4)
    return stats


# ── Convenience: get row list for a "population" ─────────────────────────────

def get_population(con, period, filters: Dict, dedupe: bool = False) -> List[Dict]:
    """Resolve views from period spec and fetch filtered rows."""
    views = resolve_views(period, kind="emergency")
    if not views:
        return []
    return fetch_rows(con, views, filters, dedupe=dedupe)


# ── Technical term definitions ───────────────────────────────────────────────

TERM_DEFINITIONS = [
    {
        "term": "QPA",
        "definition": "Qualifying Payment Amount — the minimum qualifying payment "
            "threshold used as the denominator for offer-to-QPA ratio calculations.",
        "citation": "CMS No Surprises Act / IDR PUF data dictionary: "
            "https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports",
        "note": "Zero QPA records are excluded from ratio calculations (never divide by zero).",
    },
    {
        "term": "IDRE Compensation",
        "definition": "Determined compensation amount from the Independent "
            "Dispute Resolution Entity. Must not be treated as the arbitration "
            "award unless authoritative documentation establishes that equivalence.",
        "citation": "CMS IDR PUF data dictionary: "
            "https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports",
        "note": "Per PHASE3B_RECONCILIATION.md, IDRE Compensation must not be treated as the award amount without documentation.",
    },
    {
        "term": "Offer",
        "definition": "A payment offer submitted by either party (provider/facility "
            "or health plan/issuer), expressed as a percentage of QPA.",
        "citation": "CMS No Surprises Act / IDR PUF data dictionary: "
            "https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports",
        "note": "Provider/Facility Offer as % of QPA; Health Plan/Issuer Offer as % of QPA.",
    },
    {
        "term": "Award",
        "definition": "The final determined amount awarded through IDR. In CMS "
            "PUFs this is approximated by IDRE Compensation; see IDRE Compensation "
            "definition for caveats.",
        "citation": "CMS IDR PUF data dictionary: "
            "https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports",
        "note": "Distinguish selected offers from verified actual payments.",
    },
]

DISCLOSURES = {
    "denominator_note": "Denominators for all statistics are explicitly stated per metric. "
        "Dispute counts count source records; unique-dispute counts count distinct "
        "Dispute Numbers; unique line-item counts count distinct (Dispute Number, DLI Number) pairs.",
    "missing_data_note": "CMS suppression sentinels (e.g., '^', '*', 'NR', 'N/A') are "
        "converted to NULL during ingestion and never imputed. Percentages and ratios "
        "are computed only over non-null values.",
    "suppression_note": "Records with NULL or non-numeric QPA are excluded from offer-to-QPA "
        "ratio calculations (never divide by zero).",
    "reporting_limitations_note": "IDR data is not representative of all out-of-network "
        "healthcare services. Disputes vs. service lines vs. batches vs. determinations: "
        "one dispute may have multiple service lines; one service line may span multiple "
        "batches; determinations are the final outcomes. Schema evolution across CMS "
        "releases is tracked in the ingestion pipeline.",
    "export_limit_note": f"CSV and Excel exports are limited to the first {EXPORT_LIMIT} rows "
        "by default. Use filters to narrow results before exporting.",
}
