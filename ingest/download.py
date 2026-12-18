"""Download World Bank Enterprise Surveys and World Development Indicators (Data360 API) and Ember's yearly
electricity data.

    python -I ingest/download.py
"""
import json
import time
from pathlib import Path

import requests

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
WDI_SERIES = ["WB_WDI_EG_ELC_ACCS_ZS", "WB_WDI_EG_ELC_ACCS_UR_ZS", "WB_WDI_EG_ELC_LOSS_ZS", "WB_WDI_SP_POP_TOTL",
              "WB_WDI_IT_NET_USER_ZS"]
# Enterprise Surveys: firms' own reports of the grid
ES_SERIES = {
    "WB_ES_T_BREADY_IN2": "outages in a typical month",
    "WB_ES_T_BREADY_IN3_MEDIAN": "typical outage duration, hours (median)",
    "WB_ES_T_BREADY_IN4_MEDIAN": "losses due to outages, % of annual sales (median)",
    "WB_ES_T_BREADY_IN9": "firms owning or sharing a generator, %",
    "WB_ES_T_IN12": "firms naming electricity a major or very severe constraint, %",
    "WB_ES_T_IN16": "firms experiencing outages, %",
    "WB_ES_T_OBST8": "firms naming electricity their biggest obstacle, %",
}


def get(url, tries=6, **kw):
    for attempt in range(tries):
        try:
            r = requests.get(url, timeout=90, **kw)
            if r.status_code == 200:
                return r
        except requests.exceptions.RequestException as e:
            print("retry", attempt + 1, type(e).__name__)
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed: {url} {kw}")


def data360(database, series, folder):
    """Every observation of each series from the World Bank Data360 API (the v2 API returned 502 for these)."""
    (RAW / folder).mkdir(parents=True, exist_ok=True)
    for ind in series:
        out = RAW / folder / f"{ind}.json"
        if out.exists():
            continue
        rows, skip = [], 0
        while True:
            r = get("https://data360api.worldbank.org/data360/data",
                    params={"DATABASE_ID": database, "INDICATOR": ind, "skip": skip}).json()
            rows += r["value"]
            skip += len(r["value"])
            if not r["value"] or skip >= r["count"]:
                break
        out.write_text(json.dumps(rows))
        print(ind, len(rows))


def ember():
    (RAW / "ember").mkdir(parents=True, exist_ok=True)
    r = get("https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv")
    (RAW / "ember" / "yearly_generation.csv").write_bytes(r.content)
    print("ember", len(r.content))


if __name__ == "__main__":
    data360("WB_ES", ES_SERIES, "enterprise_surveys")
    data360("WB_WDI", WDI_SERIES, "worldbank")
    ember()
