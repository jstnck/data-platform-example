{{
    config(
        materialized='view',
        schema='dwh'
    )
}}

select
    s.game_uuid,
    s.event_id,
    s.season_year,
    s.local_date_est as game_date,
    s.start_est as game_datetime_est,
    s.local_start_time_est as game_time_est,
    s.season_type,
    s.is_in_season_tournament,

    -- Home team
    home.team_name as home_team_name,
    s.home_team_id,

    -- Away team
    away.team_name as away_team_name,
    s.away_team_id,

    -- Game result (null for future games)
    s.home_points,
    s.away_points,
    case
        when s.winner_team_id = s.home_team_id then home.team_name
        when s.winner_team_id = s.away_team_id then away.team_name
    end as winner_team_name

from {{ ref('stg_espn_season_schedule') }} as s
inner join {{ ref('dim_teams') }} as home on s.home_team_id = home.team_id
inner join {{ ref('dim_teams') }} as away on s.away_team_id = away.team_id
