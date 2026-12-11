"""Flask APIs for an offline-capable NYT COVID-19 history dashboard."""
from bisect import bisect_right
import csv
from datetime import date
from functools import lru_cache
import gzip
import io
import json
from pathlib import Path
import sqlite3

from flask import Flask, abort, jsonify, render_template, request, Response, send_file
from plotly.offline import get_plotlyjs

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
app = Flask(__name__)
if not (DATA / "covid.sqlite").exists():
    raise RuntimeError("Run python prepare_data.py before starting the dashboard.")

with sqlite3.connect(DATA / "covid.sqlite") as db:
    db.row_factory = sqlite3.Row
    ENTITIES = {r["id"]: dict(r) for r in db.execute(
        "SELECT id,name,state,kind,mapped,first_date,last_date FROM series")}
MANIFEST = json.loads((DATA / "manifest.json").read_text())
MIN_DATE, MAX_DATE = MANIFEST["min_date"], MANIFEST["max_date"]
GEOJSON = json.loads((DATA / "map.geojson").read_text())


@lru_cache(maxsize=4000)
def series(ident):
    with sqlite3.connect(DATA / "covid.sqlite") as db:
        row = db.execute("SELECT data FROM series WHERE id=?", (ident,)).fetchone()
    if row is None:
        abort(404, description="Reporting area was not found.")
    return json.loads(gzip.decompress(row[0]))


def checked_date(value, default):
    value = value or default
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        abort(400, description="Use a valid YYYY-MM-DD date.")
    if not date.fromisoformat(MIN_DATE) <= parsed <= date.fromisoformat(MAX_DATE):
        abort(400, description=f"Choose a date between {MIN_DATE} and {MAX_DATE}.")
    return value


def metric_arg():
    metric = request.args.get("metric", "cases")
    if metric not in {"cases", "deaths"}:
        abort(400, description="Metric must be cases or deaths.")
    return metric


def observation(ident, when):
    data = series(ident)
    i = bisect_right(data["dates"], when) - 1
    if i < 0:
        return {"cases": 0, "deaths": 0, "reported": None, "pre_report": True}
    return {"cases": data["cases"][i], "deaths": data["deaths"][i],
            "reported": data["dates"][i], "pre_report": False}


@lru_cache(maxsize=12)
def snapshot(when, state):
    rows = []
    for ident, meta in ENTITIES.items():
        if meta["kind"] == "state" or (state and meta["state"] != state):
            continue
        rows.append({**meta, **observation(ident, when)})
    return rows


def calendar_series(ident, metric, start, end, mode):
    import pandas as pd
    data = series(ident)
    # A complete calendar exposes missing reporting days instead of differencing across gaps.
    index = pd.date_range(MIN_DATE, MAX_DATE)
    values = pd.Series(data[metric], index=pd.to_datetime(data["dates"]), dtype=float).reindex(index)
    if mode == "daily":
        values = values.diff().rolling(7, min_periods=7).mean()
    values = values.loc[start:end]
    return {"dates": values.index.strftime("%Y-%m-%d").tolist(),
            "values": [None if pd.isna(x) else float(x) for x in values]}


def selected():
    ident = request.args.get("id", "09009")
    if ident not in ENTITIES or ENTITIES[ident]["kind"] == "state":
        abort(400, description="Select a valid county or reporting area.")
    return ident


def range_args():
    start = checked_date(request.args.get("start"), MIN_DATE)
    end = checked_date(request.args.get("end"), MAX_DATE)
    if start > end:
        abort(400, description="Start date must be on or before end date.")
    return start, end


@app.errorhandler(400)
@app.errorhandler(404)
def error(error):
    return jsonify(error=error.description), error.code


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/assets/plotly.js")
def plotly_js():
    return Response(get_plotlyjs(), mimetype="application/javascript")


@app.get("/api/meta")
def metadata():
    counties = [v for v in ENTITIES.values() if v["kind"] == "county"]
    return jsonify(min_date=MIN_DATE, max_date=MAX_DATE, manifest=MANIFEST,
                   states=sorted({v["state"] for v in counties}),
                   counties=sorted(counties, key=lambda x: (x["state"], x["name"])))


@app.get("/api/geojson")
def geojson():
    return jsonify(GEOJSON)


@app.get("/api/map")
def county_map():
    when = checked_date(request.args.get("date"), MAX_DATE)
    state = request.args.get("state", "")
    if state and "state:" + state not in ENTITIES:
        abort(400, description="Unknown state.")
    metric = metric_arg()
    rows = snapshot(when, state)
    mapped = [r for r in rows if r["mapped"]]
    ranked = sorted([r for r in rows if r[metric] is not None],
                    key=lambda x: x[metric], reverse=True)[:6]
    return jsonify(date=when, rows=mapped, ranking=ranked,
                   unmapped=sum(not r["mapped"] for r in rows),
                   missing=sum(r[metric] is None for r in mapped))


@app.get("/api/series")
def county_series():
    ident = selected()
    metric = metric_arg()
    mode = request.args.get("mode", "cumulative")
    if mode not in {"cumulative", "daily"}:
        abort(400, description="Choose cumulative or daily.")
    start, end = range_args()
    meta = ENTITIES[ident]
    state_id = "state:" + meta["state"]
    return jsonify(county=meta, metric=metric, mode=mode,
                   local=calendar_series(ident, metric, start, end, mode),
                   state=calendar_series(state_id, metric, start, end, mode),
                   county_snapshot=observation(ident, end),
                   state_snapshot=observation(state_id, end))


@app.get("/api/download")
def download():
    ident = selected()
    metric = metric_arg()
    mode = request.args.get("mode", "cumulative")
    if mode not in {"cumulative", "daily"}:
        abort(400, description="Choose cumulative or daily.")
    start, end = range_args()
    local = calendar_series(ident, metric, start, end, mode)
    state = calendar_series("state:" + ENTITIES[ident]["state"], metric, start, end, mode)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "county_or_reporting_area", "state", "metric", "mode", "county_value", "state_value"])
    for day, a, b in zip(local["dates"], local["values"], state["values"]):
        writer.writerow([day, ENTITIES[ident]["name"], ENTITIES[ident]["state"], metric, mode, a, b])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="covid_comparison.csv"'})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
