-- Latest non-null value from 2015 on for each country and indicator, with its year.
with v as (
    select iso3, indicator, year, value
    from {{ source('raw', 'wdi') }}
    where value is not null and year >= 2015
    qualify row_number() over (partition by iso3, indicator order by year desc) = 1
)
select iso3,
       max(value) filter (where indicator = 'WB_WDI_EG_ELC_ACCS_ZS') as electricity_access_pct,
       max(year) filter (where indicator = 'WB_WDI_EG_ELC_ACCS_ZS') as electricity_access_year,
       max(value) filter (where indicator = 'WB_WDI_EG_ELC_ACCS_UR_ZS') as urban_electricity_access_pct,
       max(value) filter (where indicator = 'WB_WDI_EG_ELC_LOSS_ZS') as grid_losses_pct,
       max(year) filter (where indicator = 'WB_WDI_EG_ELC_LOSS_ZS') as grid_losses_year,
       max(value) filter (where indicator = 'WB_WDI_SP_POP_TOTL') as population,
       max(value) filter (where indicator = 'WB_WDI_IT_NET_USER_ZS') as internet_pct
from v group by 1
