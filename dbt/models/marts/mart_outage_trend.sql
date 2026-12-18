-- Every Enterprise Survey round for African countries, to see whether outages have become more or less frequent.
select c.country, c.african_union_region as region, s.*
from {{ ref('stg_es__surveys') }} s join {{ ref('african_countries') }} c using (iso3)
