-- One row per country and survey year: the all-firms figure for each electricity question.
select iso3, year as survey_year,
       max(value) filter (where indicator = 'WB_ES_T_BREADY_IN2') as outages_per_month,
       max(value) filter (where indicator = 'WB_ES_T_BREADY_IN3_MEDIAN') as outage_hours_median,
       max(value) filter (where indicator = 'WB_ES_T_BREADY_IN4_MEDIAN') as outage_loss_pct_sales_median,
       max(value) filter (where indicator = 'WB_ES_T_BREADY_IN9') as firms_with_generator_pct,
       max(value) filter (where indicator = 'WB_ES_T_IN12') as electricity_major_constraint_pct,
       max(value) filter (where indicator = 'WB_ES_T_IN16') as firms_with_outages_pct,
       max(value) filter (where indicator = 'WB_ES_T_OBST8') as electricity_biggest_obstacle_pct
from {{ source('raw', 'enterprise_surveys') }}
where breakdown_1 = '_T' and breakdown_2 = '_T' and breakdown_3 = '_T' and value is not null
group by all
