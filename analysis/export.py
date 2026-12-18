"""Export the marts the app and the article use: Parquet to app/data/ and CSV to docs/data/.

PeeringDB appears only as a count of listed data centres per country, as its acceptable use policy requires.

    python -I analysis/export.py
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
TABLES = {
    "country_power": "select * from marts.mart_country_power order by facilities desc, country",
    "outage_bands": """select outage_band, countries, facilities, population, share_facilities,
                              array_to_string(countries_with_facilities, ', ') as countries_with_facilities
                       from marts.mart_outage_bands""",
    "outage_trend": "select * from marts.mart_outage_trend order by country, survey_year",
    "continent_grid": "select * from marts.mart_continent_grid order by median_outages_per_month desc",
    "checks": "select * from marts.mart_checks order by status desc, check_name",
}


def main():
    con = duckdb.connect(str(ROOT / "warehouse.duckdb"), read_only=True)
    (ROOT / "app" / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "data").mkdir(parents=True, exist_ok=True)
    for name, sql in TABLES.items():
        con.execute(f"copy ({sql}) to '{ROOT / 'app' / 'data' / name}.parquet' (format parquet)")
        con.execute(f"copy ({sql}) to '{ROOT / 'docs' / 'data' / name}.csv' (header)")
        print(name, con.execute(f"select count(*) from ({sql})").fetchone()[0])


if __name__ == "__main__":
    main()
