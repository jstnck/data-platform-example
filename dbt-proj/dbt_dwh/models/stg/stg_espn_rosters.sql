{{
    config(
        materialized='table'
    )
}}

with source as (
    select * from {{ source('raw', 'raw_espn_rosters') }}
),

final as (
    select
        id as player_id,
        team_id,
        '2024-25' as season_year,
        full_name,
        display_name,
        first_name,
        last_name,
        jersey,
        position as player_position,
        height,
        weight,
        age,
        date_of_birth,
        college,
        debut_year,
        headshot as headshot_url,
        status
    from source
)

select
    *,
    md5(player_id || '|' || team_id || '|' || season_year)::uuid as roster_uuid
from final
