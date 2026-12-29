with source as (

    select * from {{ source('raw_media', 'trade_desk_export') }}

),

ranked as (

    select
        *,
        row_number() over (
            partition by CampaignId, ReportHourUTC
            order by ExportedAt desc
        ) as row_num
    from source

),

hourly as (

    select
        cast(from_utc_timestamp(ReportHourUTC, 'America/New_York') as date) as date_day,
        CampaignId as campaign_id,
        upper(replace(trim(CampaignName), '-', '_')) as campaign_name,
        Impressions as impressions,
        Clicks as clicks,
        TotalConversions as conversions,
        AdvertiserCostUSD as spend_usd,
        ExportedAt as exported_at
    from ranked
    where row_num = 1

)

select
    concat(campaign_id, '-', cast(date_day as string)) as campaign_day_id,
    date_day,
    campaign_id,
    campaign_name,
    sum(impressions) as impressions,
    sum(clicks) as clicks,
    sum(conversions) as conversions,
    sum(spend_usd) as spend_usd,
    max(exported_at) as exported_at
from hourly
group by date_day, campaign_id, campaign_name