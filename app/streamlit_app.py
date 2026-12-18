"""Can Africa's grid power its data centres? Outages, clean power and room on the grid against listed data centres.

Reads the Parquet exports in app/data with DuckDB. Run locally with `streamlit run app/streamlit_app.py`.
"""
from pathlib import Path

import pandas as pd  # load pandas fully before Altair inspects it (Streamlit Cloud on Python 3.14)

_ = pd.Timestamp

import altair as alt  # noqa: E402
import duckdb  # noqa: E402
import streamlit as st  # noqa: E402

DATA = Path(__file__).parent / "data"
REGIONS = ["North", "West", "Central", "East", "Southern"]
REGION_SCALE = alt.Scale(domain=REGIONS, range=["#2a6fdb", "#e0a100", "#7a5195", "#2e8b57", "#c8553d"])
BANDS = ["Under 1", "1 to 3", "3 to 10", "10 or more", "No survey since 2020"]
BAND_SCALE = alt.Scale(domain=BANDS, range=["#2e8b57", "#9cc5a1", "#e0a100", "#c8553d", "#9ca3af"])

st.set_page_config(page_title="Can Africa's grid power its data centres?", layout="wide")


@st.cache_resource
def db():
    con = duckdb.connect()
    for f in DATA.glob("*.parquet"):
        con.execute(f"create view {f.stem} as select * from read_parquet('{f}')")
    return con


def q(sql, params=None):
    return db().execute(sql, params or []).df()


st.title("Can Africa's grid power its data centres?")
st.caption("Power outages and generator use reported by firms in the World Bank Enterprise Surveys, electricity "
           "generation and its mix from Ember, and data centres listed in PeeringDB (country counts only). "
           "Built with dbt and DuckDB. Source code: github.com/isaactony/africa-data-centre-power")

cont = q("select * from continent_grid").set_index("continent")
bands = q("select * from outage_bands").set_index("outage_band")
cp = q("select * from country_power")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Outages a month, median African country", f"{cont.loc['Africa', 'median_outages_per_month']:.1f}")
c1.caption(f"Europe {cont.loc['Europe', 'median_outages_per_month']:.1f}, Asia {cont.loc['Asia', 'median_outages_per_month']:.1f}")
c2.metric("Data centres where outages are under 1 a month",
          f"{bands.loc['Under 1', 'share_facilities'] * 100:.0f}%")
c3.metric("Where outages are 10 or more a month", f"{bands.loc['10 or more', 'share_facilities'] * 100:.0f}%")
c4.metric("Countries passing all three grid tests", f"{(cp.tests_passed == 3).sum()} of {len(cp)}")

tabs = st.tabs(["Reliable or clean", "Data centres by outages", "Room on the grid", "Survey rounds", "Countries", "Checks"])

with tabs[0]:
    d = q("""select country, region, facilities, outages_per_month, clean_pct, firms_with_generator_pct, survey_year
             from country_power where recent_survey and clean_pct is not null""")
    d["outages_plot"] = d.outages_per_month.clip(lower=0.1)
    base = alt.Chart(d).encode(
        x=alt.X("outages_plot:Q", scale=alt.Scale(type="log", domain=[0.1, 50], nice=False),
                title="Power outages firms report in a typical month (log scale)"),
        y=alt.Y("clean_pct:Q", title="Clean electricity, % of generation", scale=alt.Scale(domain=[0, 100])))
    pts = base.mark_circle(opacity=0.8, stroke="white", strokeWidth=0.6).encode(
        size=alt.Size("facilities:Q", title="Listed data centres", scale=alt.Scale(range=[30, 700])),
        color=alt.Color("region:N", scale=REGION_SCALE, title="Region"),
        tooltip=["country", "region", "facilities", alt.Tooltip("outages_per_month:Q", format=".1f"),
                 alt.Tooltip("clean_pct:Q", title="Clean %", format=".0f"),
                 alt.Tooltip("firms_with_generator_pct:Q", title="Firms with a generator %", format=".0f"), "survey_year"])
    labels = base.transform_filter("datum.facilities >= 5 || datum.outages_per_month < 1").mark_text(
        align="left", dx=7, dy=-4, fontSize=10).encode(text="country:N")
    rules = (alt.Chart(pd.DataFrame({"x": [1]})).mark_rule(strokeDash=[4, 4], color="#6b7280").encode(x="x:Q")
             + alt.Chart(pd.DataFrame({"y": [50]})).mark_rule(strokeDash=[4, 4], color="#6b7280").encode(y="y:Q"))
    st.altair_chart((rules + pts + labels).properties(height=520), use_container_width=True)
    st.caption("Top left would be a grid that is both reliable (under one outage a month) and mostly clean "
               "(renewables and nuclear at least half of generation). No African country is there.")

with tabs[1]:
    d = q("select * from outage_bands")
    st.altair_chart(alt.Chart(d).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("facilities:Q", title="Data centres listed in PeeringDB"),
        y=alt.Y("outage_band:N", sort=BANDS, title="Outages a month"),
        color=alt.Color("outage_band:N", scale=BAND_SCALE, legend=None),
        tooltip=["outage_band", "facilities", alt.Tooltip("share_facilities:Q", format=".0%"), "countries",
                 "countries_with_facilities"],
    ).properties(height=260), use_container_width=True)
    st.dataframe(d[["outage_band", "countries", "facilities", "countries_with_facilities"]], hide_index=True,
                 use_container_width=True)

with tabs[2]:
    mw = st.slider("Data centre size, MW drawn all year", 5, 100, 20, 5)
    d = q("""select country, region, facilities, generation_twh, ? * 8760 / 1e6 / generation_twh * 100 as share_pct
             from country_power where generation_twh > 0 and facilities >= 1 order by share_pct""", [mw])
    st.altair_chart(alt.Chart(d).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("share_pct:Q", title=f"Electricity one {mw} MW data centre would use, % of national generation"),
        y=alt.Y("country:N", sort="x", title=None, axis=alt.Axis(labelOverlap=False)),
        color=alt.Color("region:N", scale=REGION_SCALE, title="Region"),
        tooltip=["country", "facilities", alt.Tooltip("generation_twh:Q", title="Generation TWh", format=",.2f"),
                 alt.Tooltip("share_pct:Q", title="Share %", format=".2f")],
    ).properties(height=max(300, 18 * len(d))), use_container_width=True)
    st.caption("Countries with at least one listed data centre, latest year in Ember.")

with tabs[3]:
    countries = q("select distinct country from outage_trend order by 1").country.tolist()
    pick = st.multiselect("Countries", countries,
                          default=[c for c in ["Kenya", "Nigeria", "South Africa", "Zambia", "Ghana", "Tanzania"] if c in countries])
    d = q("select country, survey_year, outages_per_month, firms_with_generator_pct from outage_trend "
          "where country in (select unnest(?::varchar[]))", [pick])
    st.altair_chart(alt.Chart(d).mark_line(point=True).encode(
        x=alt.X("survey_year:O", title="Survey year"), y=alt.Y("outages_per_month:Q", title="Outages in a typical month"),
        color=alt.Color("country:N", title=None),
        tooltip=["country", "survey_year", alt.Tooltip("outages_per_month:Q", format=".1f"),
                 alt.Tooltip("firms_with_generator_pct:Q", title="Firms with a generator %", format=".0f")],
    ).properties(height=420), use_container_width=True)

with tabs[4]:
    st.dataframe(q("""select country, region, facilities, survey_year, round(outages_per_month, 1) as outages_per_month,
                             round(firms_with_generator_pct) as generator_pct, ember_year, round(generation_twh, 2) as generation_twh,
                             round(clean_pct) as clean_pct, round(gco2_per_kwh) as gco2_per_kwh,
                             round(electricity_access_pct) as access_pct, test_reliable, test_clean, test_room, tests_passed
                      from country_power order by facilities desc, country"""), hide_index=True, use_container_width=True)
    st.caption("Tests: reliable = under one outage a month in a survey since 2020. Clean = renewables and nuclear at "
               "least half of generation. Room = one 20 MW data centre under 1% of national generation.")

with tabs[5]:
    st.dataframe(q("select * from checks"), hide_index=True, use_container_width=True)
