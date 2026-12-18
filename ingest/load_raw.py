"""Load the raw files into warehouse.duckdb as raw.* tables.

PeeringDB facilities are read from the research download in data/raw/peeringdb (gitignored, not republished), and
only the columns the analysis needs are loaded, so contact details never reach the warehouse.

    python -I ingest/load_raw.py
"""
import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def data360(folder):
    rows = []
    for f in sorted((RAW / folder).glob("WB_*.json")):
        for r in json.loads(f.read_text()):
            rows.append({"indicator": r["INDICATOR"], "iso3": r["REF_AREA"], "year": int(r["TIME_PERIOD"][:4]),
                         "value": None if r["OBS_VALUE"] in (None, "") else float(r["OBS_VALUE"]),
                         "breakdown_1": r.get("COMP_BREAKDOWN_1"), "breakdown_2": r.get("COMP_BREAKDOWN_2"),
                         "breakdown_3": r.get("COMP_BREAKDOWN_3"), "sex": r.get("SEX"), "age": r.get("AGE"),
                         "urbanisation": r.get("URBANISATION"), "unit": r.get("UNIT_MEASURE")})
    return pd.DataFrame(rows)


def main():
    con = duckdb.connect(str(ROOT / "warehouse.duckdb"))
    con.execute("create schema if not exists raw")
    es = data360("enterprise_surveys")
    con.execute("create or replace table raw.enterprise_surveys as select * from es")
    wdi = data360("worldbank")
    con.execute("create or replace table raw.wdi as select * from wdi")
    con.execute(f"create or replace table raw.ember_yearly as select * from read_csv_auto('{RAW / 'ember' / 'yearly_generation.csv'}', header = true)")
    keep = ["id", "city", "country", "region_continent", "latitude", "longitude", "status", "created"]
    fac = pd.DataFrame(json.loads((RAW / "peeringdb" / "fac.json").read_text()))[keep]
    con.execute("create or replace table raw.peeringdb_fac as select * from fac")
    for (t,) in con.execute("select table_name from information_schema.tables where table_schema = 'raw' order by 1").fetchall():
        print(t, con.execute(f"select count(*) from raw.{t}").fetchone()[0])


if __name__ == "__main__":
    main()
