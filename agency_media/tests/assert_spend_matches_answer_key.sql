-- Returns a row, and so fails, for any platform whose total spend is wrong.
with actual as (

    select platform, sum(spend_usd) as spend_usd
    from {{ ref('fct_media_delivery_daily') }}
    group by platform

)

select
    expected.platform,
    expected.expected_spend_usd,
    actual.spend_usd
from {{ ref('expected_spend') }} as expected
left join actual on expected.platform = actual.platform
where actual.spend_usd is null
    or abs(actual.spend_usd - expected.expected_spend_usd) > 0.01