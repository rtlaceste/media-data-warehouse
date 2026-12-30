{% set platforms = ['google_ads', 'meta', 'trade_desk'] %}

{% for platform in platforms %}
select
    '{{ platform }}' as platform,
    campaign_day_id,
    date_day,
    campaign_id,
    impressions,
    clicks,
    conversions,
    spend_usd,
    exported_at
from {{ ref('stg_' ~ platform ~ '__daily') }}
{% if not loop.last %}union all{% endif %}
{% endfor %}