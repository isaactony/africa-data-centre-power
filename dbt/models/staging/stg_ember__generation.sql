-- Latest year for each country in Ember: total generation and demand, the mix and the carbon intensity.
with c as (
    select "ISO 3 code" as iso3, "Area" as area, "Continent" as continent, "Year" as year,
           "Electricity source" as src, "Generation (TWh)" as twh, "Share of generation (%)" as share_pct,
           "Capacity (GW)" as gw, "Emissions intensity (gCO2e/kWh)" as intensity
    from {{ source('raw', 'ember_yearly') }}
    where "Area type" = 'Country or economy'
),
latest as (select iso3, max(year) as year from c where src = 'Total generation' and twh is not null group by 1)
select c.iso3, any_value(c.area) as area, any_value(c.continent) as continent, c.year,
       max(twh) filter (where src = 'Total generation') as generation_twh,
       max(twh) filter (where src = 'Demand') as demand_twh,
       max(gw) filter (where src = 'Total generation') as capacity_gw,
       max(share_pct) filter (where src = 'Clean') as clean_pct,
       max(share_pct) filter (where src = 'Fossil') as fossil_pct,
       max(share_pct) filter (where src = 'Hydro') as hydro_pct,
       max(share_pct) filter (where src = 'Wind and solar') as wind_solar_pct,
       max(share_pct) filter (where src = 'Coal') as coal_pct,
       max(share_pct) filter (where src = 'Gas') as gas_pct,
       max(share_pct) filter (where src = 'Other fossil') as oil_pct,
       max(intensity) filter (where src = 'Total generation') as gco2_per_kwh
from c join latest using (iso3, year)
group by c.iso3, c.year
