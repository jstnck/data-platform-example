{{
    config(
        materialized='view',
        schema='dmt'
    )
}}

with schedule as (
    select
        event_id,
        game_date,
        home_team_name,
        away_team_name,
        home_rest_days,
        away_rest_days
    from {{ ref('dmt_schedule') }}
    where
        season_type = 'regular-season'
        and cast(game_date as date) < current_date
),

home_box as (
    select
        event_id,
        three_point_pct,
        free_throws_attempted,
        points_scored
    from {{ ref('fct_team_boxscores') }}
    where home_away = 'home'
),

away_box as (
    select
        event_id,
        three_point_pct,
        free_throws_attempted,
        points_scored
    from {{ ref('fct_team_boxscores') }}
    where home_away = 'away'
)

select
    -- Context
    s.event_id as game_id,
    s.game_date,
    s.home_team_name,
    s.away_team_name,

    -- Features (X)
    h.three_point_pct - a.three_point_pct as home_3p_diff,
    h.free_throws_attempted - a.free_throws_attempted as home_fta_diff,
    coalesce(s.home_rest_days - s.away_rest_days, 0) as home_rest_diff,

    -- Target (Y)
    case
        when h.points_scored > a.points_scored then 1
        else 0
    end as home_win

from schedule as s
left join home_box as h on s.event_id = h.event_id
left join away_box as a on s.event_id = a.event_id
where h.points_scored is not null  -- ensure game was actually played
