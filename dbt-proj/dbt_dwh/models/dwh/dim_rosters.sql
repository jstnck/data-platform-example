{{
    config(
        materialized='view',
        schema='dwh'
    )
}}

select
    roster_uuid,
    player_id,
    team_id,
    season_year,
    jersey,
    player_position,
    status

from {{ ref('stg_espn_rosters') }}
where team_id is not null
