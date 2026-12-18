-- Africa's listed data centres, people and countries by how often firms say the grid fails.
select outage_band, count(*) as countries, sum(facilities) as facilities, sum(population) as population,
       sum(facilities) / sum(sum(facilities)) over () as share_facilities,
       list(country order by facilities desc, country) filter (where facilities > 0) as countries_with_facilities
from {{ ref('mart_country_power') }}
group by 1
