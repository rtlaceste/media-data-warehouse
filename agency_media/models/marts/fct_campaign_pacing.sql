with delivery as (

    select * from {{ ref('fct_media_delivery_daily') }}

),

media_plan as (

    select
        *,
        planned_budget_usd
            / ({{ dbt.datediff('flight_start', 'flight_end', 'day') }} + 1) as planned_daily_usd
    from {{ ref('stg_media_plan') }}

),

daily as (

    select
        delivery.campaign_day_id,
        delivery.date_day,
        delivery.campaign_id,
        delivery.spend_usd,
        media_plan.planned_daily_usd
    from delivery
    left join media_plan
        on delivery.campaign_id = media_plan.campaign_id
        and delivery.date_day >= media_plan.valid_from
        and (delivery.date_day < media_plan.valid_to or media_plan.valid_to is null)

),

running as (

    select
        campaign_day_id,
        date_day,
        campaign_id,
        spend_usd,
        planned_daily_usd,
        sum(spend_usd) over (
            partition by campaign_id order by date_day
            rows between unbounded preceding and current row
        ) as spend_to_date_usd,
        sum(planned_daily_usd) over (
            partition by campaign_id order by date_day
            rows between unbounded preceding and current row
        ) as planned_to_date_usd
    from daily

)

select
    campaign_day_id,
    date_day,
    campaign_id,
    spend_usd,
    planned_daily_usd,
    spend_to_date_usd,
    planned_to_date_usd,
    spend_to_date_usd / planned_to_date_usd as pacing_ratio,
    case
        when spend_to_date_usd / planned_to_date_usd < 0.9 then 'Under budget'
        when spend_to_date_usd / planned_to_date_usd > 1.1 then 'Over budget'
        else 'On track'
    end as pacing_status
from running