"""Charts for the article and README, drawn from the marts in warehouse.duckdb into docs/charts/.

    python -I analysis/charts.py
"""
from pathlib import Path

import duckdb
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "charts"
INK, MUTED, GRID = "#1f2328", "#6b7280", "#e5e7eb"
AFRICA, OTHER, EUROPE = "#c8553d", "#9ca3af", "#2a6fdb"
REGION = {"North": "#2a6fdb", "West": "#e0a100", "Central": "#7a5195", "East": "#2e8b57", "Southern": "#c8553d"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150, "savefig.bbox": "tight",
})
con = duckdb.connect(str(ROOT / "warehouse.duckdb"), read_only=True)


def q(sql):
    return con.sql(sql).df()


def title(fig, text, sub, y=0.995):
    fig.text(0.01, y, text, fontsize=14, fontweight="bold", color=INK, va="top")
    fig.text(0.01, y - 0.055, sub, fontsize=10, color=MUTED, va="top")


def source(fig, text, y=-0.01):
    fig.text(0.01, y, text, fontsize=8, color=MUTED, va="top")


def africa_share():
    d = q("select * from marts.mart_africa_share")
    order = ["population", "internet users", "listed data centres", "internet exchange capacity", "public cloud regions"]
    d = d.set_index("measure").loc[order].reset_index()
    fig, ax = plt.subplots(figsize=(9, 3.8))


SRC_ES = "World Bank Enterprise Surveys (latest round since 2020)"


def continents():
    d = q("select * from marts.mart_continent_grid order by median_outages_per_month")
    fig, ax = plt.subplots(figsize=(9, 3.8))
    y = np.arange(len(d))
    ax.barh(y, d.median_outages_per_month, color=[AFRICA if c == "Africa" else OTHER for c in d.continent], height=0.6)
    for yi, v, n in zip(y, d.median_outages_per_month, d.surveyed_countries):
        ax.text(v + 0.05, yi, f"{v:.1f}  ({n} countries)", va="center", fontsize=9, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(d.continent)
    ax.set_xlim(0, d.median_outages_per_month.max() * 1.35)
    ax.set_xlabel("Power outages in a typical month, median country")
    ax.grid(axis="y", visible=False)
    a = d.set_index("continent").median_outages_per_month
    title(fig, f"Firms in the median African country report {a['Africa']:.1f} power cuts a month, against {a['Europe']:.1f} in Europe",
          "Average number of outages firms report in a typical month, median across each continent's surveyed countries.", y=1.06)
    fig.subplots_adjust(top=0.86)
    source(fig, f"Source: {SRC_ES}. Continents as Ember groups them.", y=-0.03)
    fig.savefig(OUT / "continents.png")
    plt.close(fig)


def reliable_vs_clean():
    d = q("""select country, region, facilities, outages_per_month, clean_pct from marts.mart_country_power
             where recent_survey and clean_pct is not null""")
    fig, ax = plt.subplots(figsize=(9.5, 6.4))
    ax.axvspan(0.08, 1, ymin=0, ymax=1, color="#eef5ee", zorder=0)
    ax.axhline(50, color=MUTED, lw=0.8, ls="--")
    ax.axvline(1, color=MUTED, lw=0.8, ls="--")
    for region, color in REGION.items():
        s = d[d.region == region]
        ax.scatter(s.outages_per_month.clip(lower=0.1), s.clean_pct, s=25 + s.facilities * 14, color=color, alpha=0.8,
                   edgecolor="white", lw=0.6, label=f"{region} Africa", zorder=3)
    nudge = {"Seychelles": (4, -11), "Cabo Verde": (-4, -12), "Equatorial Guinea": (5, 5), "Angola": (-8, 6),
             "Tunisia": (-6, 6)}
    for _, r in d[(d.facilities >= 5) | (d.outages_per_month < 1)].iterrows():
        dx, dy = nudge.get(r.country, (5, 3))
        ax.annotate(r.country, (max(r.outages_per_month, 0.1), r.clean_pct), xytext=(dx, dy), textcoords="offset points",
                    fontsize=8, color=INK, ha="right" if dx < 0 else "left")
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_xlim(0.08, 60)
    ax.set_ylim(-3, 105)
    ax.set_xlabel("Power outages firms report in a typical month (log scale)")
    ax.set_ylabel("Clean electricity, % of generation")
    ax.text(0.09, 101, "Reliable and clean: empty", fontsize=9, color=MUTED, va="top")
    leg = ax.legend(frameon=False, fontsize=8, loc="lower right")
    for h in leg.legend_handles:
        h.set_sizes([40])
    rel = d[d.outages_per_month < 1]
    title(fig, f"None of the {len(rel)} African countries with under one power cut a month gets half its power from clean sources",
          "Each dot is a country, sized by data centres listed in PeeringDB. Shaded: fewer than one outage a month.")
    fig.subplots_adjust(top=0.88)
    source(fig, f"Sources: {SRC_ES}, Ember yearly electricity data (latest year, clean = renewables and nuclear), PeeringDB.")
    fig.savefig(OUT / "reliable_vs_clean.png")
    plt.close(fig)


def bands():
    order = ["Under 1", "1 to 3", "3 to 10", "10 or more", "No survey since 2020"]
    d = q("select * from marts.mart_outage_bands").set_index("outage_band").loc[order].reset_index()
    colors = ["#2e8b57", "#9cc5a1", "#e0a100", AFRICA, OTHER]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    y = np.arange(len(d))[::-1]
    ax.barh(y, d.facilities, color=colors, height=0.6)
    for yi, v, s, n in zip(y, d.facilities, d.share_facilities, d.countries):
        ax.text(v + 1, yi, f"{int(v)} data centres ({s * 100:.0f}%) in {n} countries", va="center", fontsize=9, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([("Under 1 outage a month" if b == "Under 1" else f"{b} outages a month") if b != order[-1] else b
                        for b in d.outage_band])
    ax.set_xlim(0, d.facilities.max() * 1.7)
    ax.set_xlabel("Data centres listed in PeeringDB")
    ax.grid(axis="y", visible=False)
    worst = d.set_index("outage_band").loc["10 or more"]
    best = d.set_index("outage_band").loc["Under 1"]
    title(fig, f"{best.share_facilities * 100:.0f}% of Africa's listed data centres are in countries with under one power cut a month",
          f"And {worst.share_facilities * 100:.0f}% are where firms report 10 or more, including all 19 in Nigeria.", y=1.06)
    fig.subplots_adjust(top=0.86)
    source(fig, f"Sources: PeeringDB facilities (December 2026), {SRC_ES}.", y=-0.03)
    fig.savefig(OUT / "outage_bands.png")
    plt.close(fig)


def trend():
    d = q("""select country, survey_year, outages_per_month from marts.mart_outage_trend
             where country in ('Zambia', 'South Africa', 'Nigeria', 'Kenya', 'Tanzania', 'Ghana') order by country, survey_year""")
    fig, axes = plt.subplots(2, 3, figsize=(11, 5.6), sharex=True, sharey=True)
    for ax, (country, s) in zip(axes.flat, sorted(d.groupby("country"), key=lambda kv: -kv[1].outages_per_month.iloc[-1])):
        up = s.outages_per_month.iloc[-1] > s.outages_per_month.iloc[0]
        color = AFRICA if up else "#2e8b57"
        ax.plot(s.survey_year, s.outages_per_month, color=color, lw=2.2, marker="o", ms=5)
        for x, v in zip(s.survey_year, s.outages_per_month):
            ax.text(x, v + 1.2, f"{v:.1f}", ha="center", fontsize=8, color=INK)
        ax.set_title(country, fontsize=10, loc="left", color=INK)
        ax.set_xlim(2004, 2027)
        ax.set_ylim(0, 37)
    for ax in axes[:, 0]:
        ax.set_ylabel("Outages a month")
    title(fig, "Zambia and South Africa got worse while Nigeria, Ghana, Kenya and Tanzania improved",
          "Power outages firms report in a typical month, at each Enterprise Survey round. Red: more than in the first round.", y=1.03)
    fig.subplots_adjust(top=0.86, hspace=0.35)
    source(fig, "Source: World Bank Enterprise Surveys. South Africa's last round was 2020, before the worst load shedding of 2022 and 2023.", y=0.0)
    fig.savefig(OUT / "outage_trend.png")
    plt.close(fig)


def room():
    d = q("""select country, region, facilities, dc_share_of_generation, generation_twh from marts.mart_country_power
             where facilities >= 3 order by dc_share_of_generation""")
    fig, ax = plt.subplots(figsize=(9, 6))
    y = np.arange(len(d))[::-1]
    ax.barh(y, d.dc_share_of_generation * 100, color=[REGION[r] for r in d.region], height=0.65)
    for yi, v, t in zip(y, d.dc_share_of_generation * 100, d.generation_twh):
        ax.text(v + 0.3, yi, f"{v:.2f}%  of {t:,.1f} TWh", va="center", fontsize=8, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(d.country, fontsize=9)
    ax.axvline(1, color=MUTED, lw=0.8, ls="--")
    ax.set_xlabel("Electricity one 20 MW data centre would use, % of the country's yearly generation")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, d.dc_share_of_generation.max() * 100 * 1.45)
    big = d[d.dc_share_of_generation >= 0.01]
    title(fig, f"In {len(big)} of these {len(d)} countries one 20 MW data centre would use more than 1% of all the electricity generated",
          "Countries with at least 3 listed data centres. 20 MW running all year is 175 GWh.", y=1.03)
    fig.subplots_adjust(top=0.9)
    source(fig, "Sources: Ember yearly electricity data (latest year), PeeringDB.", y=0.0)
    fig.savefig(OUT / "room_on_grid.png")
    plt.close(fig)


def generators():
    d = q("""select country, region, facilities, outages_per_month, firms_with_generator_pct from marts.mart_country_power
             where recent_survey""")
    fig, ax = plt.subplots(figsize=(9.5, 6))
    for region, color in REGION.items():
        s = d[d.region == region]
        ax.scatter(s.outages_per_month.clip(lower=0.1), s.firms_with_generator_pct, s=25 + s.facilities * 14, color=color,
                   alpha=0.8, edgecolor="white", lw=0.6, label=f"{region} Africa")
    nudge = {"Tanzania": (-8, 6), "Angola": (-8, 6), "Mauritius": (5, 8)}
    for _, r in d[(d.facilities >= 5) | (d.outages_per_month > 20)].iterrows():
        dx, dy = nudge.get(r.country, (5, 3))
        ax.annotate(r.country, (max(r.outages_per_month, 0.1), r.firms_with_generator_pct), xytext=(dx, dy),
                    textcoords="offset points", fontsize=8, color=INK, ha="right" if dx < 0 else "left")
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_xlabel("Power outages firms report in a typical month (log scale)")
    ax.set_ylabel("Firms that own or share a generator, %")
    leg = ax.legend(frameon=False, fontsize=8, loc="lower right")
    for h in leg.legend_handles:
        h.set_sizes([40])
    med = d.firms_with_generator_pct.median()
    title(fig, f"In the median African country {med:.0f}% of firms keep a generator",
          "Each dot is a country, sized by data centres listed in PeeringDB.")
    fig.subplots_adjust(top=0.88)
    source(fig, f"Sources: {SRC_ES}, PeeringDB.")
    fig.savefig(OUT / "generators.png")
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (continents, reliable_vs_clean, bands, trend, room, generators):
        f()
        print("drew", f.__name__)


if __name__ == "__main__":
    main()
