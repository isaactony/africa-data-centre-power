-- How Africa's grids compare: the median country's outages and generator ownership in surveys since
-- {{ var('recent_survey_year') }}, and electricity generated per person.
with es as (
    select s.*, e.continent from {{ ref('stg_es__surveys') }} s join {{ ref('stg_ember__generation') }} e using (iso3)
    where s.survey_year >= {{ var('recent_survey_year') }}
    qualify row_number() over (partition by s.iso3 order by s.survey_year desc) = 1
),
gen as (
    select e.continent, sum(e.generation_twh) * 1e9 / sum(w.population) as generation_kwh_per_person,
           count(*) as ember_countries
    from {{ ref('stg_ember__generation') }} e join {{ ref('stg_wdi__latest') }} w using (iso3)
    where w.population is not null group by 1
)
select es.continent, count(*) as surveyed_countries,
       median(outages_per_month) as median_outages_per_month,
       median(firms_with_generator_pct) as median_firms_with_generator_pct,
       median(electricity_major_constraint_pct) as median_electricity_major_constraint_pct,
       any_value(gen.generation_kwh_per_person) as generation_kwh_per_person,
       any_value(gen.ember_countries) as ember_countries
from es join gen using (continent)
group by 1
