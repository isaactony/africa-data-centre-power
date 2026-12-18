-- One row per check: observed against expected, with status pass, explained (a known cause in note) or fail.
with cp as (select * from {{ ref('mart_country_power') }}),
checks as (
    select 'African countries in the country table' as check_name, count(*) as observed, 55 as expected, null as note from cp
    union all
    select 'countries with an Enterprise Survey since {{ var('recent_survey_year') }}', count(*) filter (where recent_survey), 55,
           string_agg(country, ', ' order by country) filter (where not coalesce(recent_survey, false))
             || ': no Enterprise Survey since {{ var('recent_survey_year') }}, so left out of the reliability test.'
    from cp
    union all
    select 'countries with Ember generation data', count(*) filter (where generation_twh is not null), 55,
           string_agg(country, ', ' order by country) filter (where generation_twh is null) || ': not in Ember''s country list.'
    from cp
    union all
    select 'countries with World Bank population', count(*) filter (where population is not null), 55,
           string_agg(country, ', ' order by country) filter (where population is null) || ': no World Bank population.'
    from cp
    union all
    select 'listed facilities in the 55 countries', sum(facilities), 189, null from cp
    union all
    select 'survey shares outside 0 to 100', count(*), 0, null
    from {{ ref('stg_es__surveys') }}
    where firms_with_generator_pct not between 0 and 100 or firms_with_outages_pct not between 0 and 100
       or electricity_major_constraint_pct not between 0 and 100
    union all
    select 'Ember clean and fossil shares adding to about 100%', count(*) filter (where abs(clean_pct + fossil_pct - 100) <= 1), count(*), null
    from cp where generation_twh > 0
    union all
    select 'surveys reporting outages per month but a median outage of 0 hours', count(*), 0,
           'The survey publishes only the median outage length, and it is 0 in these rounds although firms report an average of one or more outages a month. Outage hours are shown but not used in the tests.'
    from {{ ref('stg_es__surveys') }} s join {{ ref('african_countries') }} using (iso3)
    where outages_per_month >= 1 and outage_hours_median = 0
)
select check_name, observed, expected,
       case when observed = expected then 'pass' when note is not null then 'explained' else 'fail' end as status, note
from checks
