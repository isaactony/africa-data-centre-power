select id as facility_id, upper(country) as iso2, city, latitude, longitude, year(created::timestamp) as listed_year
from {{ source('raw', 'peeringdb_fac') }}
where status = 'ok'
