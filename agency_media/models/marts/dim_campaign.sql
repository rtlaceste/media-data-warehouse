select
    campaign_id,
    campaign_name,
    client_code,
    client_name,
    channel,
    split_part(campaign_name, '_', 3) as objective,
    flight_start,
    flight_end,
    planned_budget_usd as current_budget_usd
from {{ ref('stg_media_plan') }}
where valid_to is null