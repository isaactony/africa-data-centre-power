-- One row per African country: listed data centres against how much electricity there is, how clean it is and how
-- often it fails. Three tests ask whether a data centre could rely on the grid rather than diesel.
with c as (select * from {{ ref('african_countries') }}),
fac as (select iso2, count(*) as facilities from {{ ref('stg_peeringdb__facilities') }} group by 1),
es as (select * from {{ ref('stg_es__surveys') }} qualify row_number() over (partition by iso3 order by survey_year desc) = 1),
dc as (select {{ var('dc_mw') }} * 8760 / 1e6 as dc_twh),
base as (
    select c.iso2, c.iso3, c.country, c.african_union_region as region,
           coalesce(fac.facilities, 0) as facilities,
           w.population, w.population * w.internet_pct / 100 as internet_users,
           w.electricity_access_pct, w.electricity_access_year, w.urban_electricity_access_pct,
           w.grid_losses_pct, w.grid_losses_year,
           es.survey_year, es.survey_year >= {{ var('recent_survey_year') }} as recent_survey,
           es.outages_per_month, es.firms_with_outages_pct, es.firms_with_generator_pct, es.outage_hours_median,
           es.outage_loss_pct_sales_median, es.electricity_major_constraint_pct,
           e.year as ember_year, e.generation_twh, e.demand_twh, e.capacity_gw,
           e.generation_twh * 1e9 / w.population as generation_kwh_per_person,
           e.clean_pct, e.fossil_pct, e.hydro_pct, e.wind_solar_pct, e.coal_pct, e.gas_pct, e.oil_pct, e.gco2_per_kwh,
           dc.dc_twh / nullif(e.generation_twh, 0) as dc_share_of_generation
    from c cross join dc
    left join fac on fac.iso2 = c.iso2
    left join {{ ref('stg_wdi__latest') }} w on w.iso3 = c.iso3
    left join es on es.iso3 = c.iso3
    left join {{ ref('stg_ember__generation') }} e on e.iso3 = c.iso3
)
select *,
       case when outages_per_month is null or not recent_survey then 'No survey since {{ var('recent_survey_year') }}'
            when outages_per_month < 1 then 'Under 1'
            when outages_per_month < 3 then '1 to 3'
            when outages_per_month < 10 then '3 to 10'
            else '10 or more' end as outage_band,
       recent_survey and outages_per_month < 1 as test_reliable,
       clean_pct >= 50 as test_clean,
       dc_share_of_generation < 0.01 as test_room,
       coalesce((recent_survey and outages_per_month < 1)::int, 0) + coalesce((clean_pct >= 50)::int, 0)
         + coalesce((dc_share_of_generation < 0.01)::int, 0) as tests_passed
from base
