with source as (

    select * from {{ source('raw_media', 'meta_export') }}

),

ranked as (

    select
        *,
        row_number() over (
            partition by campaign_id, date_start
            order by exported_at desc
        ) as row_num
    from source

)

select
    concat(campaign_id, '-', cast(date_start as string)) as campaign_day_id,
    date_start as date_day,
    campaign_id,
    upper(replace(trim(campaign_name), '-', '_')) as campaign_name,
    impressions,
    link_clicks as clicks,
    purchases as conversions,
    spend as spend_usd,
    exported_at
from ranked
where row_num = 1