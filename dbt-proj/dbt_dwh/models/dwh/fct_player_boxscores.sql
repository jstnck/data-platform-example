{{
    config(
        materialized='view',
        schema='dwh'
    )
}}

with player_games as (
    select
        pb.player_boxscore_uuid,
        pb.event_id,
        s.local_date_est as game_date,
        pb.team_id,
        pb.player_id,
        pb.player_name,
        pb.player_position,
        pb.is_starter,
        pb.minutes,
        pb.points,
        pb.rebounds,
        pb.assists,
        case
            when pb.team_id = s.home_team_id then s.away_team_id
            when pb.team_id = s.away_team_id then s.home_team_id
        end as opponent_team_id,
        case
            when pb.team_id = s.home_team_id then 'home'
            else 'away'
        end as home_away
    from {{ ref('stg_espn_player_boxscores') }} as pb
    inner join {{ ref('stg_espn_scoreboard') }} as s
        on pb.event_id = s.event_id
)

select
    pg.player_boxscore_uuid,
    pg.event_id,
    pg.game_date,
    t.team_name,
    opp.team_name as opponent_team_name,
    pg.home_away,
    pg.player_name,
    pg.player_position,
    pg.is_starter,
    pg.minutes,
    pg.points,
    pg.rebounds,
    pg.assists
from player_games as pg
inner join {{ ref('dim_teams') }} as t on pg.team_id = t.team_id
inner join {{ ref('dim_teams') }} as opp on pg.opponent_team_id = opp.team_id
