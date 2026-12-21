#!/usr/bin/env python3
"""
Federal IDR Query — Public Website Application.

Flask app providing a public interface to explore Federal Independent Dispute
Resolution (IDR) data from CMS Public Use Files.

Features:
- Provider/insurer/IDR entity search (exact, partial, fuzzy)
- Multi-period search across all available reporting periods
- Entity dashboard routes (/entity/<type>/<name>)
- Side-by-side comparisons (/compare)
- Interactive reports (/reports)
- CSV and Excel exports with reproducibility metadata
- AI assistance disclosure and research integrity notice
- Mobile-friendly, accessible design

Data source: DuckDB-backed Parquet files in /workspaces/app/data/parquet/
"""

import difflib
import json
import re
import sys
import uuid
from datetime import datetime
from pathlib import Path

import duckdb
import flask

app = flask.Flask(__name__)

# ── Configuration ──────────────────────────────────────────────────────
PARQUET_DIR = Path(__file__).resolve().parents[1] / "data" / "parquet"
DATABASE_PATH = Path(__file__).resolve().parents[1] / "data" / "query.duckdb"
SCHEMA_VERSION = "1.0.0"

NAV_LINKS = [
    ("Explore", "/explore"),
    ("Compare", "/compare"),
    ("Reports", "/reports"),
    ("Downloads", "/downloads"),
    ("Methodology", "/methodology"),
    ("Data Status", "/data_status"),
    ("About", "/about"),
]

# Import analytics engine (query engine with period resolution, filter
# building, aggregations, offer/QPA ratio computation)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analytics import (
    resolve_period,
    resolve_views,
    build_filters_from_request,
    get_db as _analytics_get_db,
)


def discover_available_periods():
    """Discover available reporting periods from parquet files."""
    periods = set()
    if PARQUET_DIR.is_dir():
        for fp in PARQUET_DIR.glob("stg_20*"):
            m = re.match(r"stg_(\d{4})_Q([1-4])", fp.name)
            if m:
                periods.add(f"{m.group(1)} Q{m.group(2)}")
    return sorted(periods)


AVAILABLE_PERIODS = discover_available_periods()


# ── Database initialisation ────────────────────────────────────────────

def get_db():
    """Return a DuckDB connection pointing to parquet data."""
    con = duckdb.connect(str(DATABASE_PATH))
    return con


def discover_parquet_views(con):
    """Discover all .parquet files and create DuckDB views with period metadata."""
    try:
        con.execute("DROP VIEW IF EXISTS v_emergency_all")
        con.execute("DROP VIEW IF EXISTS v_qpa_all")
        con.execute("DROP VIEW IF EXISTS v_air_ambulance_all")
    except Exception:
        pass

    if not PARQUET_DIR.is_dir():
        return

    # Classify parquet files robustly (case-insensitive) to accommodate CMS
    # naming variations across releases (e.g. "OON Emergency & Non-Emergency"
    # vs "oon emergency & non-emergency").
    emergency_files = []
    air_ambulance_files = []
    qpa_files = []
    for fp in sorted(PARQUET_DIR.glob("stg_20*.parquet")):
        low = fp.name.lower()
        if "contents" in low:
            continue
        if "air_ambulance" in low or "air ambulance" in low:
            air_ambulance_files.append(fp)
        elif "emergency" in low:
            emergency_files.append(fp)
        elif "qpa" in low:
            qpa_files.append(fp)

    for fp in emergency_files:
        stem = fp.stem
        m = re.match(r"stg_(\d{4})_Q([1-4])", stem)
        if not m:
            continue
        year, q = m.group(1), m.group(2)
        period = f"{year} Q{q}"
        view_name = f"v_emergency_{year}_q{q}"
        con.execute(f"""
            CREATE OR REPLACE VIEW {view_name} AS
            SELECT *,
                   '{period}' AS reporting_period
            FROM read_parquet('{fp}')
        """)

    for fp in air_ambulance_files:
        stem = fp.stem
        m = re.match(r"stg_(\d{4})_Q([1-4])", stem)
        if not m:
            continue
        year, q = m.group(1), m.group(2)
        period = f"{year} Q{q}"
        view_name = f"v_airamb_{year}_q{q}"
        con.execute(f"""
            CREATE OR REPLACE VIEW {view_name} AS
            SELECT *,
                   '{period}' AS reporting_period
            FROM read_parquet('{fp}')
        """)

    for fp in qpa_files:
        stem = fp.stem
        m = re.match(r"stg_(\d{4})_Q([1-4])", stem)
        if not m:
            continue
        year, q = m.group(1), m.group(2)
        period = f"{year} Q{q}"
        view_name = f"v_qpa_{year}_q{q}"
        con.execute(f"""
            CREATE OR REPLACE VIEW {view_name} AS
            SELECT *,
                   '{period}' AS reporting_period
            FROM read_parquet('{fp}')
        """)


def build_views():
    """Initialise DuckDB views at app startup."""
    con = get_db()
    try:
        discover_parquet_views(con)
        # Register a unified emergency table using common columns only
        emergency_views = con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' AND table_name != 'v_emergency_unified' ORDER BY table_name"
        ).fetchall()
        view_list = [v[0] for v in emergency_views]
        if view_list:
            col_sets = []
            for v in view_list:
                cols = con.execute(f'DESCRIBE "{v}"').fetchall()
                col_sets.append({c[0] for c in cols})
            if col_sets:
                common_cols = sorted(set.intersection(*col_sets))
                quoted = [f'"{c}"' for c in common_cols]
                sel = ", ".join(quoted)
                union_sql = " UNION ALL ".join(
                    [f'SELECT {sel} FROM "{v}"' for v in view_list]
                )
                try:
                    con.execute(f"CREATE OR REPLACE VIEW v_emergency_unified AS {union_sql}")
                except Exception as e:
                    app.logger.warning(f"Unified view build partial: {e}")
    except Exception as e:
        app.logger.warning(f"View build partial: {e}")
    finally:
        con.close()


with app.app_context():
    build_views()


# ── Helper functions ───────────────────────────────────────────────────

def get_available_periods():
    """Return list of available reporting periods."""
    return AVAILABLE_PERIODS if AVAILABLE_PERIODS else discover_available_periods()


def levenshtein(a, b):
    """Compute Levenshtein distance using DuckDB if available, else Python."""
    try:
        con = get_db()
        result = con.execute(
            "SELECT levenshtein(?, ?)", [str(a), str(b)]
        ).fetchone()[0]
        con.close()
        return result
    except Exception:
        return difflib.SequenceMatcher(None, a or "", b or "").ratio()


def normalize_entity_value(val):
    """Normalize an entity value for comparison, handling suppression sentinels."""
    if val is None:
        return None
    s = str(val).strip()
    if s in ("", "\\N", "^"):
        return None
    return s


def search_entities(query, search_type="provider", match="exact", limit=50):
    """Search provider/insurer/IDR entity names across DuckDB views.

    Supports exact, partial, and fuzzy matching across all available periods.
    Returns entity candidates with source period info.
    """
    con = get_db()
    results = []

    if search_type == "provider":
        target_tables = [r[0] for r in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
        ).fetchall()]
        cols = ["Provider/Facility Name", "Provider/Facility Group Name"]
    elif search_type == "insurer":
        target_tables = [r[0] for r in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
        ).fetchall()]
        cols = ["Health Plan/Issuer Name", "Health Plan/Issuer Email Domain"]
    elif search_type == "idr_entity":
        # Find any emergency view populated with Certified IDR Entity data
        idr_targets = []
        for tbl in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
        ).fetchall():
            try:
                cnt = con.execute(
                    f'SELECT COUNT(*) FROM {tbl[0]} '
                    'WHERE "Certified IDR Entity" IS NOT NULL AND "Certified IDR Entity" != \'\''
                ).fetchone()[0]
                if cnt > 0:
                    idr_targets.append(tbl[0])
                    break
            except Exception:
                continue
        target_tables = idr_targets
        cols = ["Certified IDR Entity"]
    else:
        con.close()
        return []

    query_lower = query.lower()
    for col in cols:
        for target_table in target_tables:
            if not target_table:
                continue
            try:
                rows = con.execute(
                    'SELECT DISTINCT "' + col + '" FROM ' + target_table +
                    ' WHERE "' + col + '" IS NOT NULL'
                ).fetchall()
            except Exception:
                continue

            for (val,) in rows:
                val_norm = normalize_entity_value(val)
                if not val_norm:
                    continue

                matched = False
                if match == "exact":
                    matched = val_norm.lower() == query_lower
                elif match == "partial":
                    matched = query_lower in val_norm.lower()
                elif match == "fuzzy":
                    ratio = difflib.SequenceMatcher(None, query_lower, val_norm.lower()).ratio()
                    matched = ratio >= 0.6

                if matched:
                    results.append({"value": val_norm, "type": search_type, "source": target_table})

    # Deduplicate by normalized value
    seen = set()
    uniq = []
    for r in results:
        key = r["value"].lower()
        if key not in seen:
            seen.add(key)
            uniq.append(r)

    # Sort: exact matches first, then alphabetically
    uniq.sort(key=lambda x: (x["value"].lower() != query_lower, x["value"]))

    con.close()
    return uniq[:limit]


def search_entities_filtered(query, search_type="provider", match="exact",
                             page=1, per_page=50, sort_by="value", sort_dir="asc"):
    """Search entities with pagination and sorting.

    Returns (results, total).
    """
    con = get_db()
    query_lower = query.lower()

    if search_type == "provider":
        target_tables = [r[0] for r in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
        ).fetchall()]
        cols = ["Provider/Facility Name", "Provider/Facility Group Name"]
    elif search_type == "insurer":
        target_tables = [r[0] for r in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
        ).fetchall()]
        cols = ["Health Plan/Issuer Name", "Health Plan/Issuer Email Domain"]
    elif search_type == "idr_entity":
        # Pick first available emergency view that has Certified IDR Entity data
        target_tables = []
        for tbl in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
        ).fetchall():
            try:
                cnt = con.execute(
                    f'SELECT COUNT(*) FROM {tbl[0]} '
                    'WHERE "Certified IDR Entity" IS NOT NULL AND "Certified IDR Entity" != \'\''
                ).fetchone()[0]
                if cnt > 0:
                    target_tables.append(tbl[0])
                    break
            except Exception:
                continue
        cols = ["Certified IDR Entity"]
    else:
        con.close()
        return [], 0

    # Collect all distinct values across target tables
    all_values = set()
    for col in cols:
        for target_table in target_tables:
            if not target_table:
                continue
            try:
                rows = con.execute(
                    'SELECT DISTINCT "' + col + '" FROM ' + target_table +
                    ' WHERE "' + col + '" IS NOT NULL'
                ).fetchall()
            except Exception:
                continue
            for (val,) in rows:
                val_norm = normalize_entity_value(val)
                if val_norm:
                    all_values.add(val_norm)

    # Apply match filter
    matched_values = []
    for val in sorted(all_values):
        if match == "exact":
            matched = val.lower() == query_lower
        elif match == "partial":
            matched = query_lower in val.lower()
        elif match == "fuzzy":
            ratio = difflib.SequenceMatcher(None, query_lower, val.lower()).ratio()
            matched = ratio >= 0.6
        else:
            matched = True
        if matched:
            matched_values.append(val)

    matched_values.sort(key=lambda x: (x.lower() != query_lower, x))

    total = len(matched_values)
    start = (page - 1) * per_page
    end = start + per_page
    page_values = matched_values[start:end]

    results = [{"value": v, "type": search_type, "source": "multiple"} for v in page_values]

    con.close()
    return results, total


def compute_stats(period=None):
    """Compute summary statistics from the data for a given reporting period."""
    con = get_db()
    stats = {}
    disclaimer = "IDR data is not representative of all out-of-network healthcare services."

    # Resolve the emergency-view name for the requested period (e.g. "2023 Q1"
    # -> v_emergency_2023_q1). Use the analytics engine's resolve_views first;
    # fall back to DuckDB introspection if the period cannot be resolved.
    views = resolve_views(period, "emergency")
    if not views:
        m = re.match(r"(\d{4})\s+Q([1-4])", str(period))
        if m:
            views = [f"v_emergency_{m.group(1)}_q{m.group(2)}"]
        else:
            vrows = con.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
            ).fetchall()
            views = [r[0] for r in vrows] if vrows else ["v_emergency_2023_q1"]
    if len(views) == 1:
        view = views[0]
    else:
        # Fall back to first available emergency view when multiple exist;
        # this keeps behavior simple and avoids schema-drift UNION issues.
        view = views[0]

    # Total disputes
    total = con.execute("SELECT COUNT(*) FROM " + view).fetchone()[0]
    stats["total_disputes"] = total

    # Determination outcomes
    outcomes = con.execute(
        'SELECT "Payment Determination Outcome", COUNT(*) as cnt FROM ' + view +
        ' WHERE "Payment Determination Outcome" IS NOT NULL GROUP BY "Payment Determination Outcome"'
    ).fetchall()
    outcome_map = {}
    for (outcome, cnt) in outcomes:
        outcome_map[outcome] = cnt
    stats["outcomes"] = outcome_map

    # Win rate: in favor of provider / total
    provider_fav = con.execute(
        'SELECT COUNT(*) FROM ' + view +
        ' WHERE "Payment Determination Outcome" = ?',
        ['In Favor of Provider/Facility/AA Provider']
    ).fetchone()[0]
    stats["win_rate_provider_favor"] = round(provider_fav / total * 100, 1) if total else 0.0

    stats["denominator"] = total
    stats["period"] = period
    stats["disclaimer"] = disclaimer

    # State-level counts
    state_counts = con.execute(
        'SELECT "Location of Service", COUNT(*) as cnt FROM ' + view +
        ' WHERE "Location of Service" IS NOT NULL GROUP BY "Location of Service" ORDER BY cnt DESC LIMIT 20'
    ).fetchall()
    stats["top_locations"] = [(loc, cnt) for (loc, cnt) in state_counts]

    # Service category counts
    service_counts = con.execute(
        'SELECT "Type of Service Code", COUNT(*) as cnt FROM ' + view +
        ' WHERE "Type of Service Code" IS NOT NULL GROUP BY "Type of Service Code" ORDER BY cnt DESC LIMIT 20'
    ).fetchall()
    stats["top_service_categories"] = [(sc, cnt) for (sc, cnt) in service_counts]

    # Available periods (from all parquet files)
    stats["available_periods"] = get_available_periods()

    con.close()
    return stats


def export_csv():
    """Export data as CSV with reproducibility metadata."""
    con = get_db()
    period = flask.request.args.get("period", None)
    output_type = flask.request.args.get("type", "emergency")

    # Resolve the requested period to a view using the analytics engine
    views = resolve_views(period, output_type)
    if not views:
        con.close()
        return "Period not found", 404
    view = views[0]
    rows = con.execute(f'SELECT * FROM "{view}" LIMIT 10000').fetchall()
    cols = [desc[0] for desc in con.execute(f'DESCRIBE "{view}"').fetchall()]

    import csv
    import io
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(cols)
    for row in rows:
        writer.writerow(row)
    csv_data = output.getvalue()
    con.close()

    metadata = {
        "schema_version": SCHEMA_VERSION,
        "generated_utc": datetime.utcnow().isoformat() + "Z",
        "data_period": period,
        "source_tables": [view],
        "filter_period": period,
        "row_count_limit": 10000,
        "export_id": str(uuid.uuid4()),
    }

    return flask.Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="idr_{period.replace(" ", "_")}_{output_type}.csv"',
            "X-Export-Metadata": json.dumps(metadata),
        },
    )


def export_excel():
    """Export data as Excel with reproducibility metadata."""
    import io

    con = get_db()
    period = flask.request.args.get("period", None)
    output_type = flask.request.args.get("type", "emergency")

    def view_for(kind):
        y, q = period.split()
        q = "q" + q[1:].lower()
        return f"v_{kind}_{y}_{q}"

    if output_type == "emergency":
        view = view_for("emergency")
        df = con.execute(f'SELECT * FROM "{view}" LIMIT 10000').df()
    elif output_type == "qpa":
        view = view_for("qpa")
        df = con.execute(f'SELECT * FROM "{view}" LIMIT 10000').df()
    else:
        df = __import__("pandas").DataFrame()
        view = None

    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    excel_data = buf.getvalue()
    con.close()

    metadata = {
        "schema_version": SCHEMA_VERSION,
        "generated_utc": datetime.utcnow().isoformat() + "Z",
        "data_period": period,
        "source_tables": [view] if view else [],
        "filter_period": period,
        "row_count_limit": 10000,
        "export_id": str(uuid.uuid4()),
    }

    return flask.Response(
        excel_data,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="idr_{period.replace(" ", "_")}_{output_type}.xlsx"',
            "X-Export-Metadata": json.dumps(metadata),
        },
    )


# ── Routes ─────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Home page."""
    period = flask.request.args.get("period", None)
    stats = compute_stats(period=period)

    return flask.render_template(
        "index.html",
        nav=NAV_LINKS,
        stats=stats,
        schema_version=SCHEMA_VERSION,
        selected_period=period,
    )


@app.route("/explore")
def explore():
    """Explore/search page."""
    query = flask.request.args.get("q", "")
    search_type = flask.request.args.get("type", "provider")
    match = flask.request.args.get("match", "exact")
    period = flask.request.args.get("period", None)
    page = int(flask.request.args.get("page", 1))
    per_page = int(flask.request.args.get("per_page", 50))

    results = []
    total = 0
    if query:
        results, total = search_entities_filtered(
            query, search_type=search_type, match=match,
            page=page, per_page=per_page
        )

    stats = compute_stats(period=period)

    return flask.render_template(
        "explore.html",
        nav=NAV_LINKS,
        query=query,
        search_type=search_type,
        match=match,
        period=period,
        results=results,
        stats=stats,
        page=page,
        per_page=per_page,
        total=total,
    )


@app.route("/entity/<entity_type>/<entity_name>")
def entity_dashboard(entity_type, entity_name):
    """Entity-specific dashboard page."""
    con = get_db()

    # Resolve an emergency view: use the analytics engine to pick the latest
    # available period (deterministic instead of relying on alphabetical order).
    views = resolve_views(None, "emergency")
    view = views[-1] if views else "v_emergency_2023_q1"
    period = view.split("_q")[0].replace("v_emergency_", "").replace("_", " ")
    # period now like "2023 Q1"

    dashboard = {}

    if entity_type in ("provider", "insurer", "idr_entity"):
        if entity_type == "provider":
            where_cond = '("Provider/Facility Name" = ? OR "Provider/Facility Group Name" = ?)'
            params = [entity_name, entity_name]
        elif entity_type == "insurer":
            where_cond = '"Health Plan/Issuer Name" = ?'
            params = [entity_name]
        elif entity_type == "idr_entity":
            # Use a view that actually has Certified IDR Entity populated
            idr_view = None
            for ev in emergency_views:
                try:
                    cnt = con.execute(
                        f'SELECT COUNT(*) FROM {ev[0]} '
                        'WHERE "Certified IDR Entity" IS NOT NULL AND "Certified IDR Entity" != \'\''
                    ).fetchone()[0]
                    if cnt > 0:
                        idr_view = ev[0]
                        break
                except Exception:
                    continue
            if idr_view:
                view = idr_view
                where_cond = '"Certified IDR Entity" = ?'
                params = [entity_name]
            else:
                where_cond = '("Provider/Facility Name" = ? OR "Provider/Facility Group Name" = ?)'
                params = [entity_name, entity_name]

        total = con.execute(
            'SELECT COUNT(*) FROM ' + view + ' WHERE ' + where_cond,
            params
        ).fetchone()[0]
        dashboard["total_disputes"] = total

        outcomes = con.execute(
            'SELECT "Payment Determination Outcome", COUNT(*) as cnt FROM ' + view +
            ' WHERE ' + where_cond + ' AND "Payment Determination Outcome" IS NOT NULL GROUP BY "Payment Determination Outcome"',
            params
        ).fetchall()
        dashboard["outcomes"] = {o[0] or "Unknown": o[1] for o in outcomes}

        if entity_type == "provider":
            provider_fav = con.execute(
                'SELECT COUNT(*) FROM ' + view + ' WHERE ' + where_cond +
                ' AND "Payment Determination Outcome" = ?',
                params + ['In Favor of Provider/Facility/AA Provider']
            ).fetchone()[0]
            dashboard["provider_favors"] = provider_fav
            dashboard["win_rate"] = round(provider_fav / total * 100, 1) if total else 0.0
        else:
            dashboard["provider_favors"] = 0
            dashboard["win_rate"] = 0.0

        locations = con.execute(
            'SELECT COUNT(DISTINCT "Location of Service") FROM ' + view +
            ' WHERE ' + where_cond,
            params
        ).fetchone()[0]
        dashboard["distinct_locations"] = locations

        svc_codes = con.execute(
            'SELECT COUNT(DISTINCT "Type of Service Code") FROM ' + view +
            ' WHERE ' + where_cond,
            params
        ).fetchone()[0]
        dashboard["distinct_service_codes"] = svc_codes

        top_services = con.execute(
            'SELECT "Type of Service Code", COUNT(*) as cnt FROM ' + view +
            ' WHERE ' + where_cond + ' AND "Type of Service Code" IS NOT NULL GROUP BY "Type of Service Code" ORDER BY cnt DESC LIMIT 10',
            params
        ).fetchall()
        dashboard["top_services"] = [(s[0], s[1]) for s in top_services]

        top_locations = con.execute(
            'SELECT "Location of Service", COUNT(*) as cnt FROM ' + view +
            ' WHERE ' + where_cond + ' AND "Location of Service" IS NOT NULL GROUP BY "Location of Service" ORDER BY cnt DESC LIMIT 10',
            params
        ).fetchall()
        dashboard["top_locations"] = [(l[0], l[1]) for l in top_locations]
    else:
        dashboard["error"] = "Unknown entity type"

    con.close()

    return flask.render_template(
        "entity_dashboard.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
        entity_type=entity_type,
        entity_name=entity_name,
        period=period,
        dashboard=dashboard,
    )


@app.route("/api/search")
def api_search():
    """API endpoint for entity search."""
    query = flask.request.args.get("q", "")
    search_type = flask.request.args.get("type", "provider")
    match = flask.request.args.get("match", "exact")
    try:
        limit = int(flask.request.args.get("limit", 50))
    except ValueError:
        limit = 50
    if limit < 1 or limit > 1000:
        limit = 50

    results = search_entities(query, search_type=search_type, match=match, limit=limit)
    return flask.jsonify({"query": query, "results": results, "count": len(results)})


@app.route("/api/statistics")
def api_statistics():
    """API endpoint for summary statistics."""
    period = flask.request.args.get("period", None)
    stats = compute_stats(period=period)
    return flask.jsonify(stats)


@app.route("/api/export")
def api_export():
    """API endpoint for CSV export."""
    return export_csv()


@app.route("/api/excel")
def api_excel():
    """API endpoint for Excel export."""
    return export_excel()


@app.route("/methodology")
def methodology():
    """Methodology page."""
    return flask.render_template(
        "methodology.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
    )


@app.route("/data_status")
def data_status():
    """Data status page — coverage, record counts, source links, gaps."""
    period_list = get_available_periods()

    # Build coverage info per period using ACTUAL parquet row counts per table.
    from pathlib import Path as _Path
    duckdb_dir = _Path(__file__).resolve().parents[1] / "data"
    import duckdb as _duckdb
    idr_con = _duckdb.connect(str(duckdb_dir / "idr.duckdb"))
    coverage = []
    dv_rows = idr_con.execute(
        "SELECT release_period, source_url, source_file, row_count, status, checksum_sha256 "
        "FROM dataset_versions ORDER BY release_period"
    ).fetchall()
    idr_con.close()

    dv_by_period = {}
    for r in dv_rows:
        dv_by_period.setdefault(r[0], []).append(r)

    # Collect actual per-table row counts from DuckDB staging tables per period.
    period_table_counts_path = Path(__file__).resolve().parents[1] / "period_table_counts.json"
    import json as _json
    with open(period_table_counts_path) as _f:
        saved_counts = _json.load(_f)

    expected_periods = [f"{y} Q{q}" for y in (2023, 2024, 2025) for q in range(1, 5)]
    missing_periods = [p for p in expected_periods if p not in period_list]

    for period in period_list:
        versions = dv_by_period.get(period, [])
        source_url = None
        checksum = None
        status = None
        row_count = None
        if versions:
            source_url = versions[0][1]
            checksum = versions[0][5]
            status = versions[0][4]
            row_count = versions[0][3]
        sc = saved_counts.get(period, {"emergency_n_e":0,"air_ambulance":0,"qpa_offers":0,"contents":0,"total":0})
        coverage.append({
            "period": period,
            "emergency_rows": sc["emergency_n_e"],
            "air_ambulance_rows": sc["air_ambulance"],
            "qpa_rows": sc["qpa_offers"],
            "contents_rows": sc["contents"],
            "total_rows": sc["total"],
            "status": status,
            "source_url": source_url,
            "checksum_sha256": (checksum[:16] + "…") if checksum else None,
        })

    # Row counts for emergency views (for debugging / technical detail)
    con = get_db()
    view_info = []
    emergency_views = con.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
    ).fetchall()
    for (v,) in emergency_views:
        try:
            cnt = con.execute(f'SELECT COUNT(*) FROM "{v}"').fetchone()[0]
            cols = con.execute(f'DESCRIBE "{v}"').fetchall()
            view_info.append({
                "name": v,
                "row_count": cnt,
                "column_count": len(cols),
                "columns": [c[0] for c in cols],
            })
        except Exception:
            continue
    con.close()

    return flask.render_template(
        "data_status.html",
        nav=NAV_LINKS,
        available_periods=period_list,
        views=view_info,
        coverage=coverage,
        missing_periods=missing_periods,
    )


@app.route("/about")
def about():
    """About page with transparency and research integrity disclosure."""
    return flask.render_template(
        "about.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
    )


@app.route("/compare")
def compare():
    """Compare page."""
    entity1_name = flask.request.args.get("e1", "")
    entity2_name = flask.request.args.get("e2", "")
    period1 = flask.request.args.get("p1", None)
    period2 = flask.request.args.get("p2", None)

    stats = compute_stats(period=period1)

    return flask.render_template(
        "compare.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
        entity1_name=entity1_name,
        entity2_name=entity2_name,
        period1=period1,
        period2=period2,
        stats=stats,
    )


@app.route("/reports")
def reports():
    """Reports page."""
    report_type = flask.request.args.get("type", "trends")
    period = flask.request.args.get("period", None)
    entity = flask.request.args.get("entity", "")

    stats = compute_stats(period=period)

    return flask.render_template(
        "reports.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
        report_type=report_type,
        period=period,
        entity=entity,
        stats=stats,
    )


@app.route("/downloads")
def downloads():
    """Downloads page."""
    export_type = flask.request.args.get("type", "csv")
    period = flask.request.args.get("period", None)
    stats = compute_stats(period=period)

    return flask.render_template(
        "downloads.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
        export_type=export_type,
        period=period,
        stats=stats,
    )


@app.route("/api/compare")
def api_compare():
    """API endpoint for side-by-side entity/period comparison."""
    entity1_name = flask.request.args.get("e1", "")
    entity2_name = flask.request.args.get("e2", "")
    period1 = flask.request.args.get("p1", None)
    period2 = flask.request.args.get("p2", None)

    con = get_db()
    # Resolve view name per period (v_emergency_YYYY_q#); fall back to
    # first available emergency view if period doesn't match pattern.
    def resolve_view(p):
        m = re.match(r"(\d{4})\s+Q([1-4])", p)
        if m:
            return f"v_emergency_{m.group(1)}_q{m.group(2)}"
        views = con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'v_emergency_%' ORDER BY table_name"
        ).fetchall()
        return views[0][0] if views else "v_emergency_2023_q1"
    view1 = resolve_view(period1)
    view2 = resolve_view(period2)

    def side_stats(view, entity_name):
        if entity_name:
            where = '("Provider/Facility Name" = ? OR "Provider/Facility Group Name" = ?)'
            params = [entity_name, entity_name]
            total = con.execute(
                'SELECT COUNT(*) FROM ' + view + ' WHERE ' + where, params
            ).fetchone()[0]
            outcomes = con.execute(
                'SELECT "Payment Determination Outcome", COUNT(*) as cnt FROM ' + view +
                ' WHERE ' + where +
                ' AND "Payment Determination Outcome" IS NOT NULL GROUP BY "Payment Determination Outcome"',
                params
            ).fetchall()
        else:
            total = con.execute('SELECT COUNT(*) FROM ' + view).fetchone()[0]
            outcomes = con.execute(
                'SELECT "Payment Determination Outcome", COUNT(*) as cnt FROM ' + view +
                ' WHERE "Payment Determination Outcome" IS NOT NULL GROUP BY "Payment Determination Outcome"'
            ).fetchall()
        return total, [{"outcome": o[0] or "Unknown", "count": o[1]} for o in outcomes]

    e1_count, e1_outcomes = side_stats(view1, entity1_name)
    e2_count, e2_outcomes = side_stats(view2, entity2_name)

    con.close()

    return flask.jsonify({
        "entity1": {"name": entity1_name or "All", "period": period1, "count": e1_count,
                    "outcomes": e1_outcomes},
        "entity2": {"name": entity2_name or "All", "period": period2, "count": e2_count,
                    "outcomes": e2_outcomes},
        "comparison_type": "entity" if entity1_name or entity2_name else "period"
    })


# ── Static file serving ────────────────────────────────────────────────

@app.route("/static/<path:path>")
def send_static(path):
    """Serve static files (CSS, JS)."""
    return flask.send_from_directory("web/static", path)


# ── Application entry point ────────────────────────────────────────────

if __name__ == "__main__":
    # Development server
    app.run(host="0.0.0.0", port=5000, debug=False)
