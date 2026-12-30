select
    campaign_day_id,
    date_day,
    campaign_id,
    platform,
    impressions,
    clicks,
    conversions,
    spend_usd,
    exported_at
from {{ ref('int_media__delivery_unioned') }}