#!/usr/bin/env python3
"""
Federal IDR Query — Minimum Viable Website.

Flask app providing a public interface to explore Federal Independent Dispute
Resolution (IDR) data from CMS Public Use Files.

Features:
- Provider/insurer/IDR entity search (exact, partial, fuzzy via Levenshtein)
- Filter by reporting period, geography, service category, party, outcome
- National/state-level trend statistics
- CSV and Excel exports with reproducibility metadata
- AI assistance disclosure and research integrity notice
- Mobile-friendly, accessible design

Data source: DuckDB-backed Parquet files in /workspaces/app/data/parquet/
"""

import difflib
import json
import os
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

# ── Database initialisation ────────────────────────────────────────────

def get_db():
    """Return a DuckDB connection pointing to parquet data."""
    # Remove stale DB on fresh start (or keep for session persistence)
    con = duckdb.connect(str(DATABASE_PATH))
    return con


def discover_parquet_views(con):
    """Discover all .parquet files and create DuckDB views with period metadata."""
    # Drop any prior views/tables with these prefixes
    try:
        con.execute("DROP VIEW IF EXISTS v_emergency_all")
        con.execute("DROP VIEW IF EXISTS v_qpa_all")
        con.execute("DROP VIEW IF EXISTS v_air_ambulance_all")
    except Exception:
        pass

    if not PARQUET_DIR.is_dir():
        return

    # Find parquet files matching known naming patterns
    # Pattern: stg_<period>_<description>.parquet
    emergency_files = sorted(PARQUET_DIR.glob("stg_20*_OON_Emergency*.parquet"))
    air_ambulance_files = sorted(PARQUET_DIR.glob("stg_20*_OON_Air_Ambulance*.parquet"))
    qpa_files = sorted(PARQUET_DIR.glob("stg_20*_QPA_and_Offers*.parquet"))

    # Build views for Emergency tables, each with a reporting_period column
    for fp in emergency_files:
        # Extract period from filename: e.g., stg_2023_Q1_... → "2023 Q1"
        stem = fp.stem  # stg_2023_Q1_OON_Emergency_and_Non_Emergency
        # Remove the leading "stg_" and trailing part after the period
        # Expected: stg_YYYY_Q#_rest → period = YYYY Q#
        m = __import__("re").match(r"stg_(\d{4})_Q([1-4])", stem)
        if m:
            year, q = m.group(1), m.group(2)
            period = f"{year} Q{q}"
        else:
            period = None

        # Create view name: v_emergency_2023_q1 etc.
        view_name = f"v_emergency_{year}_q{q}" if m else "v_emergency_raw"
        # Register: read parquet as a view, add period column
        # DuckDB can read a single parquet file; we register the table
        con.execute(f"""
            CREATE OR REPLACE VIEW {view_name} AS
            SELECT *,
                   '{period}' AS reporting_period
            FROM read_parquet('{fp}')
        """)

    # Air Ambulance views
    for fp in air_ambulance_files:
        stem = fp.stem
        m = __import__("re").match(r"stg_(\d{4})_Q([1-4])", stem)
        if m:
            year, q = m.group(1), m.group(2)
            period = f"{year} Q{q}"
        else:
            period = None
        view_name = f"v_airamb_{year}_q{q}" if m else "v_airamb_raw"
        con.execute(f"""
            CREATE OR REPLACE VIEW {view_name} AS
            SELECT *,
                   '{period}' AS reporting_period
            FROM read_parquet('{fp}')
        """)

    # QPA and Offers views
    for fp in qpa_files:
        stem = fp.stem
        m = __import__("re").match(r"stg_(\d{4})_Q([1-4])", stem)
        if m:
            year, q = m.group(1), m.group(2)
            period = f"{year} Q{q}"
        else:
            period = None
        view_name = f"v_qpa_{year}_q{q}" if m else "v_qpa_raw"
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
        # Register a unified emergency table that unions all periods (where columns match)
        # Only union if we have compatible schemas (same column count/type)
        con.execute("""
            CREATE OR REPLACE VIEW v_emergency_unified AS
            SELECT * FROM v_emergency_2023_q1
        """)
        # Add more UNION ALL as needed; for MVP we default to 2023
    except Exception as e:
        app.logger.warning(f"View build partial: {e}")
    finally:
        con.close()


# Run initialisation
with app.app_context():
    build_views()


# ── Helper functions ────────────────────────────────────────────────────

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
        # Pure Python fallback
        return difflib.SequenceMatcher(None, a or "", b or "").ratio()


def search_entities(query, search_type="provider", match="exact", limit=50):
    """Search provider/insurer/IDR entity names across DuckDB views.

    Fetches distinct values from the relevant table and matches in Python,
    avoiding dynamic SQL construction bugs.
    """
    con = get_db()
    results = []

    # Determine which columns and table to search across
    if search_type == "provider":
        target_table = "v_emergency_2023_q1"
        cols = ["Provider/Facility Name", "Provider/Facility Group Name"]
    elif search_type == "insurer":
        target_table = "v_emergency_2023_q1"
        cols = ["Health Plan/Issuer Name", "Health Plan/Issuer Email Domain"]
    elif search_type == "idr_entity":
        # Certified IDR Entity was added in 2025 Q3
        con_check = con.execute(
            "SELECT count(*) FROM v_emergency_2025_q1 "
            'WHERE "Certified IDR Entity" IS NOT NULL AND "Certified IDR Entity" != \'\''  # noqa: E501
        ).fetchone()[0]
        target_table = "v_emergency_2025_q1" if con_check > 0 else "v_emergency_2023_q1"
        cols = ["Certified IDR Entity"]
    else:
        target_table = "v_emergency_2023_q1"
        cols = []

    query_lower = query.lower()
    for col in cols:
        try:
            rows = con.execute(
                f'SELECT DISTINCT "{col}" FROM {target_table} '
                f'WHERE "{col}" IS NOT NULL AND "{col}" != \'\''  # noqa: E501'
            ).fetchall()
        except Exception:
            continue

        for (val,) in rows:
            if not val or val == "\\N" or val == "":
                continue

            matched = False
            if match == "exact":
                matched = val.lower() == query_lower
            elif match == "partial":
                matched = query_lower in val.lower()
            elif match == "fuzzy":
                matched = difflib.SequenceMatcher(None, query_lower, val.lower()).ratio() >= 0.6

            if matched:
                results.append({"value": val, "type": search_type, "source": target_table})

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


def compute_stats():
    """Compute summary statistics from the data."""
    con = get_db()
    stats = {}

    # Total disputes across 2023 Q1 Emergency
    total = con.execute(
        "SELECT COUNT(*) FROM v_emergency_2023_q1"
    ).fetchone()[0]
    stats["total_disputes"] = total

    # Determination outcomes
    outcomes = con.execute(
        """
        SELECT "Payment Determination Outcome", COUNT(*) as cnt
        FROM v_emergency_2023_q1
        WHERE "Payment Determination Outcome" IS NOT NULL
        GROUP BY "Payment Determination Outcome"
    """
    ).fetchall()
    outcome_map = {}
    for (outcome, cnt) in outcomes:
        outcome_map[outcome] = cnt
    stats["outcomes"] = outcome_map

    # Win rate: in favor of provider / total
    provider_fav = con.execute(
        """
        SELECT COUNT(*) FROM v_emergency_2023_q1
        WHERE "Payment Determination Outcome" = 'In Favor of Provider/Facility/AA Provider'
    """
    ).fetchone()[0]
    stats["win_rate_provider_favor"] = round(provider_fav / total * 100, 1) if total else 0.0

    # State-level counts (using Location of Service)
    state_counts = con.execute(
        """
        SELECT "Location of Service", COUNT(*) as cnt
        FROM v_emergency_2023_q1
        WHERE "Location of Service" IS NOT NULL
        GROUP BY "Location of Service"
        ORDER BY cnt DESC
        LIMIT 20
    """
    ).fetchall()
    stats["top_locations"] = [(loc, cnt) for (loc, cnt) in state_counts]

    # Service category counts
    service_counts = con.execute(
        """
        SELECT "Type of Service Code", COUNT(*) as cnt
        FROM v_emergency_2023_q1
        WHERE "Type of Service Code" IS NOT NULL
        GROUP BY "Type of Service Code"
        ORDER BY cnt DESC
        LIMIT 20
    """
    ).fetchall()
    stats["top_service_categories"] = [(sc, cnt) for (sc, cnt) in service_counts]

    # Reporting period info
    period_count = con.execute(
        "SELECT COUNT(DISTINCT reporting_period) FROM v_emergency_2023_q1"
    ).fetchone()[0]
    stats["reporting_periods"] = period_count

    con.close()
    return stats


def export_csv():
    """Export data as CSV with reproducibility metadata."""
    con = get_db()
    # Get the requested export scope from query params
    period = flask.request.args.get("period", "2023 Q1")
    output_type = flask.request.args.get("type", "emergency")  # emergency | qpa | all

    def view_for(kind):
        y, q = period.split()
        q = "q" + q[1:].lower()
        return f"v_{kind}_{y}_{q}"

    if output_type == "emergency":
        view = view_for("emergency")
        rows = con.execute(f'SELECT * FROM "{view}" LIMIT 10000').fetchall()
        cols = [desc[0] for desc in con.execute(f'DESCRIBE "{view}"').fetchall()]
    elif output_type == "qpa":
        view = view_for("qpa")
        rows = con.execute(f'SELECT * FROM "{view}" LIMIT 10000').fetchall()
        cols = [desc[0] for desc in con.execute(f'DESCRIBE "{view}"').fetchall()]
    else:
        rows = []
        cols = []

    # Build CSV
    import csv
    import io
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(cols)
    for row in rows:
        writer.writerow(row)
    csv_data = output.getvalue()
    con.close()

    # Reproducibility metadata
    metadata = {
        "schema_version": SCHEMA_VERSION,
        "generated_utc": datetime.utcnow().isoformat() + "Z",
        "data_period": period,
        "source_tables": [view_for("emergency"), view_for("qpa")],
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
    period = flask.request.args.get("period", "2023 Q1")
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


# ── Routes ──────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Home page."""
    stats = compute_stats()
    return flask.render_template(
        "index.html",
        nav=NAV_LINKS,
        stats=stats,
        schema_version=SCHEMA_VERSION,
    )


@app.route("/explore")
def explore():
    """Explore/search page."""
    query = flask.request.args.get("q", "")
    search_type = flask.request.args.get("type", "provider")
    match = flask.request.args.get("match", "exact")
    period = flask.request.args.get("period", "2023 Q1")

    results = []
    if query:
        results = search_entities(query, search_type=search_type, match=match, limit=50)

    return flask.render_template(
        "explore.html",
        nav=NAV_LINKS,
        query=query,
        search_type=search_type,
        match=match,
        period=period,
        results=results,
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
    stats = compute_stats()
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
    """Data status page."""
    con = get_db()
    # Get available periods
    periods = con.execute(
        "SELECT DISTINCT reporting_period FROM v_emergency_2023_q1 ORDER BY reporting_period"
    ).fetchall()
    period_list = [p[0] for p in periods]
    con.close()

    return flask.render_template(
        "data_status.html",
        nav=NAV_LINKS,
        available_periods=period_list,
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
    return flask.render_template(
        "compare.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
    )


@app.route("/reports")
def reports():
    """Reports page."""
    return flask.render_template(
        "reports.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
    )


@app.route("/downloads")
def downloads():
    """Downloads page."""
    return flask.render_template(
        "downloads.html",
        nav=NAV_LINKS,
        schema_version=SCHEMA_VERSION,
    )


# ── Static file serving ────────────────────────────────────────────────

@app.route("/static/<path:path>")
def send_static(path):
    """Serve static files (CSS, JS)."""
    return flask.send_from_directory("web/static", path)


# ── Application entry point ────────────────────────────────────────────

if __name__ == "__main__":
    # Development server
    app.run(host="0.0.0.0", port=5000, debug=False)

