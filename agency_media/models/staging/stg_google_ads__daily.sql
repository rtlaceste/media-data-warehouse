with source as (

    select * from {{ source('raw_media', 'google_ads_export') }}

),

ranked as (

    select
        *,
        row_number() over (
            partition by campaign_id, segments_date
            order by exported_at desc
        ) as row_num
    from source

)

select
    concat(campaign_id, '-', cast(segments_date as string)) as campaign_day_id,
    segments_date as date_day,
    campaign_id,
    upper(replace(trim(campaign_name), '-', '_')) as campaign_name,
    impressions,
    clicks,
    conversions,
    cast(cost_micros / 1000000.0 as decimal(18, 2)) as spend_usd,
    exported_at
from ranked
where row_num = 1