select *
from {{ ref('fct_media_delivery_daily') }}
where spend_usd < 0