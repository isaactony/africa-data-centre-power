# Can Africa's grid power its data centres?

The 189 data centres listed in PeeringDB for Africa's 55 countries, set against how often the grid fails, how many
firms keep a generator, how clean the electricity is and how much of it there is. Modelled in dbt on DuckDB and shown
in a Streamlit app. The question: which countries could host data locally without diesel backup carrying the load?

![Reliable grids against clean grids, by country](docs/charts/reliable_vs_clean.png)

## What it found

Firms in the median African country report 3.9 power outages in a typical month, against 0.2 in Europe and 0.4 in
Asia, and 46% of them own or share a generator. That is the median of the latest Enterprise Survey since 2020 in 50
African countries.

Only 31 of the 189 listed data centres (16%) are in the 7 countries where firms report under one outage a month:
Tanzania, Mauritius, Morocco, Tunisia, Cabo Verde, Equatorial Guinea and Seychelles. 39 (21%) are in countries with 10
or more, including all 19 in Nigeria.

None of those 7 reliable grids gets half its electricity from renewables and nuclear. Tanzania is the cleanest at 37%.
The clean grids, Kenya at 91%, Ethiopia, Zambia, Mozambique and DR Congo, all have more frequent outages. No African
country passes all three tests used here: under one outage a month, at least half clean generation, and room for a
20 MW data centre in under 1% of national generation. Five pass two of them: Morocco and Tunisia (reliable, with
room) and Mozambique, Zambia and Ethiopia (clean, with room).

## Sources

| Source | What | Terms |
| --- | --- | --- |
| [World Bank Enterprise Surveys](https://www.enterprisesurveys.org/) via the [Data360 API](https://data360.worldbank.org/) | Outages in a typical month, median outage length, losses from outages, firms with a generator, electricity as a constraint, all firms, every survey round | CC BY 4.0 |
| [World Development Indicators](https://data.worldbank.org/) via the Data360 API | Electricity access, transmission and distribution losses, population, internet use | CC BY 4.0 |
| [Ember yearly electricity data](https://ember-energy.org/data/yearly-electricity-data/) | Generation, demand, mix and carbon intensity by country, latest year | CC BY 4.0 |
| [PeeringDB](https://www.peeringdb.com/) API, December 2026 | Facilities by country | Downloaded for research under the [PeeringDB AUP](https://www.peeringdb.com/aup). Not republished: this repo, the app and the CSVs hold country counts only |

The World Bank's Doing Business series, which measured outage hours and the price of electricity for firms, ended in
2021 and is not on Data360, so there is no electricity price in this study.

## Pipeline

```
ingest/peeringdb.py      PeeringDB facilities -> data/raw/peeringdb (gitignored)
ingest/download.py       Enterprise Surveys and WDI from Data360, Ember yearly CSV -> data/raw (gitignored)
ingest/load_raw.py       raw.* tables in warehouse.duckdb (PeeringDB contact fields are never loaded)
dbt/                     seeds, staging views, marts, tests and mart_checks
analysis/charts.py       matplotlib charts -> docs/charts
analysis/export.py       aggregate marts -> app/data (Parquet) and docs/data (CSV)
app/streamlit_app.py     the app, reading app/data with DuckDB
```

| Mart | Grain |
| --- | --- |
| `mart_country_power` | African country: listed data centres, latest survey, Ember generation and mix, World Bank figures, and the three tests |
| `mart_outage_bands` | outage band: countries, data centres and people |
| `mart_outage_trend` | African country and survey year: every Enterprise Survey round |
| `mart_continent_grid` | continent: median outages and generator ownership, generation per person |
| `mart_checks` | 8 checks, 5 pass and 3 explained |

## Data notes

Enterprise Surveys ask formal firms with five or more employees, mostly in cities, so they describe the grid a
business sees, not the grid at a data centre's substation. The figure used is the average number of outages a firm
experienced in a typical month. A survey counts as current from 2020. That leaves out Algeria, Libya, Eritrea, Sudan
and Western Sahara, and it keeps South Africa's 2020 round, taken before the worst load shedding of 2022 and 2023.
The median outage length is 0 hours in 10 African survey rounds that report one or more outages a month, so outage
hours are shown but not used. Clean means renewables and nuclear in Ember's definition. A 20 MW data centre running
all year uses 175.2 GWh. The size is a variable (`dc_mw` in `dbt/dbt_project.yml`) and the app has a slider for it.

## Run it

```bash
uv venv --python 3.13 && uv pip install dbt-duckdb duckdb pandas pyarrow matplotlib streamlit altair websocket-client requests
.venv/bin/python -I ingest/peeringdb.py
.venv/bin/python -I ingest/download.py
.venv/bin/python -I ingest/load_raw.py
cd dbt && ../.venv/bin/dbt build --profiles-dir . && cd ..
.venv/bin/python -I analysis/charts.py
.venv/bin/python -I analysis/export.py
.venv/bin/streamlit run app/streamlit_app.py
```

## Charts

![Outages by continent](docs/charts/continents.png)
![Data centres by outage band](docs/charts/outage_bands.png)
![Firms with generators against outages](docs/charts/generators.png)
![Outages across survey rounds](docs/charts/outage_trend.png)
![A 20 MW data centre as a share of national generation](docs/charts/room_on_grid.png)
