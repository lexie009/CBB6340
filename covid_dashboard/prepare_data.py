"""Download source archives and create the compact local SQLite cache."""
from pathlib import Path
from urllib.request import urlretrieve
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import json
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
NYT = "https://raw.githubusercontent.com/nytimes/covid-19-data/master/"
SOURCES = {**{f"us-counties-{year}.csv": NYT + f"us-counties-{year}.csv"
              for year in range(2020, 2024)},
           "us-states.csv": NYT + "us-states.csv",
           "counties.geojson": "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json",
           "NYT_LICENSE": NYT + "LICENSE",
           "NYT_README.md": NYT + "README.md"}


def download(item):
    name, url = item
    path = DATA / name
    if not path.exists():
        temporary = path.with_suffix(path.suffix + ".download")
        urlretrieve(url, temporary)
        temporary.replace(path)


def prepare():
    DATA.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(download, SOURCES.items()))

    geo = json.loads((DATA / "counties.geojson").read_text())
    features = {f["id"]: f for f in geo["features"]}
    parts = ["36005", "36047", "36061", "36081", "36085"]
    polygons = []
    for fips in parts:
        geometry = features.pop(fips)["geometry"]
        polygons.extend([geometry["coordinates"]] if geometry["type"] == "Polygon"
                        else geometry["coordinates"])
    features["NYC"] = {"type": "Feature", "id": "NYC",
                       "properties": {"NAME": "New York City", "LSAD": "combined reporting area"},
                       "geometry": {"type": "MultiPolygon", "coordinates": polygons}}
    geo["features"] = list(features.values())
    (DATA / "map.geojson").write_text(json.dumps(geo, separators=(",", ":")))

    frames = [pd.read_csv(DATA / f"us-counties-{y}.csv", dtype={"fips": str})
              for y in range(2020, 2024)]
    county = pd.concat(frames, ignore_index=True)
    county["id"] = county["fips"].fillna("")
    missing = county.id == ""
    county.loc[missing, "id"] = ("area:" + county.loc[missing, "state"] + ":"
                                  + county.loc[missing, "county"])
    county.loc[(county.state == "New York") & (county.county == "New York City"), "id"] = "NYC"
    states = pd.read_csv(DATA / "us-states.csv", dtype={"fips": str})
    states["id"] = "state:" + states.state
    states["county"] = ""
    frame = pd.concat([county, states], ignore_index=True).sort_values(["id", "date"])
    suffixes = {"County": "County", "Parish": "Parish", "Borough": "Borough",
                "CA": "Census Area", "Muny": "Municipality", "Cty&Bor": "City and Borough",
                "city": "city", "Muno": "Municipio"}
    tmp = DATA / "covid.build.sqlite"
    if tmp.exists():
        tmp.unlink()
    db = sqlite3.connect(tmp)
    db.execute("""CREATE TABLE series (
        id TEXT PRIMARY KEY, name TEXT, state TEXT, kind TEXT,
        mapped INTEGER, first_date TEXT, last_date TEXT, data BLOB)""")
    for ident, group in frame.groupby("id", sort=False):
        group = group.drop_duplicates("date", keep="last")
        row = group.iloc[0]
        state = row.state
        kind = "state" if ident.startswith("state:") else "county"
        name = state if kind == "state" else row.county
        if ident == "NYC":
            name = "New York City (five-county reporting area)"
        elif ident in features:
            prop = features[ident]["properties"]
            suffix = suffixes.get(prop["LSAD"], prop["LSAD"])
            # Some source names already contain the geographic suffix.
            name = prop["NAME"]
            if suffix and not name.lower().endswith(suffix.lower()):
                name += " " + suffix
        elif kind != "state":
            name += " (unmapped reporting area)"
        payload = {"dates": group.date.tolist()}
        for metric in ["cases", "deaths"]:
            payload[metric] = [None if pd.isna(x) else int(x) for x in group[metric]]
        db.execute("INSERT INTO series VALUES (?,?,?,?,?,?,?,?)",
                   (ident, name, state, kind, int(ident in features), group.date.iloc[0],
                    group.date.iloc[-1], gzip.compress(json.dumps(payload, separators=(",", ":")).encode())))
    db.commit()
    db.close()
    tmp.replace(DATA / "covid.sqlite")
    manifest = {"prepared_utc": datetime.now(timezone.utc).isoformat(),
                "source_urls": SOURCES, "min_date": county.date.min(), "max_date": county.date.max(),
                "county_rows": len(county), "state_rows": len(states),
                "county_entities": county.id.nunique()}
    (DATA / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    prepare()
