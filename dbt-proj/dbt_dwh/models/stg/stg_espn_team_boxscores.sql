{{
    config(
        materialized='incremental',
        unique_key='team_boxscore_uuid'
    )
}}

with source as (
    select * from {{ source('raw', 'raw_espn_summary') }}
    {% if is_incremental() %}
        where date_str >= (
            select
                coalesce(
                    strftime(strptime(max(t.date_str), '%Y%m%d') - interval 1 day, '%Y%m%d'),
                    '19000101'
                )
            from {{ this }} as t
        )
    {% endif %}
),

final as (
    select
        event_id,
        date_str,
        cast(json_extract_string(team_data, '$.displayOrder') as integer) as display_order,
        json_extract_string(team_data, '$.team.id') as team_id,
        json_extract_string(team_data, '$.team.abbreviation') as team_abbreviation,
        json_extract_string(team_data, '$.team.displayName') as team_name,
        json_extract_string(team_data, '$.homeAway') as home_away,

        -- Keep the full statistics array for downstream processing
        json_extract(team_data, '$.statistics') as team_statistics

    from source,
        unnest(cast(json_extract(boxscore, '$.teams') as json [])) as t (team_data)
)

select
    *,
    cast(md5(event_id || '|' || team_id) as uuid) as team_boxscore_uuid
from final
