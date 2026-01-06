{{
    config(
        materialized='view',
        schema='dwh'
    )
}}

with distinct_players as (
    select distinct on (player_id)
        player_id,
        full_name,
        display_name,
        first_name,
        last_name,
        jersey,
        player_position,
        height,
        weight,
        age,
        date_of_birth,
        college,
        debut_year,
        headshot_url
    from {{ ref('stg_espn_rosters') }}
    order by player_id asc, season_year desc
)

select
    md5(player_id)::uuid as player_uuid,
    player_id,
    full_name as player_name,
    display_name,
    first_name,
    last_name,
    jersey,
    player_position,
    height,
    weight,
    age,
    date_of_birth,
    college,
    debut_year,
    headshot_url

from distinct_players
