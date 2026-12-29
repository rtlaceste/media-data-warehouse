select
    concat(campaign_id, '-', cast(plan_version as string)) as plan_version_id,
    campaign_id,
    campaign_name,
    client_code,
    client_name,
    channel,
    flight_start,
    flight_end,
    planned_budget_usd,
    plan_version,
    effective_date as valid_from,
    lead(effective_date) over (
        partition by campaign_id
        order by plan_version
    ) as valid_to
from {{ source('raw_media', 'media_plan') }}