{{
    config(
        materialized='view',
        schema='dmt'
    )
}}

with schedule_base as (
    select
        game_uuid,
        event_id,
        season_year,
        game_date,
        game_datetime_est,
        game_time_est,
        season_type,
        is_in_season_tournament,
        home_team_name,
        home_team_id,
        away_team_name,
        away_team_id,
        home_points,
        away_points,
        winner_team_name,

        -- Game status
        case
            when cast(game_date as date) < current_date then 'completed'
            when cast(game_date as date) = current_date then 'today'
            else 'upcoming'
        end as game_status,

        -- Days until game (negative for past games)
        date_diff('day', current_date, cast(game_date as date)) as days_until_game

    from {{ ref('fct_schedule') }}
),

-- Union all games from each team's perspective (both home and away)
team_games as (
    select
        event_id,
        game_date,
        season_type,
        home_team_name as team_name,
        home_team_id as team_id
    from schedule_base

    union all

    select
        event_id,
        game_date,
        season_type,
        away_team_name as team_name,
        away_team_id as team_id
    from schedule_base
),

-- Calculate rest days for each team based on all their games
team_rest_days as (
    select
        event_id,
        team_name,
        team_id,
        season_type,
        case
            -- If previous game was a different season type, set to NULL
            when lag(season_type) over (
                partition by team_name
                order by game_date
            ) != season_type then null
            -- Otherwise calculate rest days normally
            else date_diff(
                'day',
                lag(cast(game_date as date)) over (
                    partition by team_name
                    order by game_date
                ),
                cast(game_date as date)
            ) - 1
        end as rest_days,
        row_number() over (
            partition by team_name, season_type
            order by game_date
        ) as game_num
    from team_games
),

schedule_with_rest as (
    select
        s.*,

        -- Rest days for home team (from their previous game, home or away)
        -- NULL if first game of season type or no previous game
        h.rest_days as home_rest_days,

        -- Rest days for away team (from their previous game, home or away)
        -- NULL if first game of season type or no previous game
        a.rest_days as away_rest_days,

        -- Game number in season for home team
        coalesce(h.game_num, 0) as home_game_num,

        -- Game number in season for away team
        coalesce(a.game_num, 0) as away_game_num

    from schedule_base as s
    left join team_rest_days as h
        on
            s.event_id = h.event_id
            and s.home_team_name = h.team_name
    left join team_rest_days as a
        on
            s.event_id = a.event_id
            and s.away_team_name = a.team_name
)

select
    game_uuid,
    event_id,
    season_year,
    game_date,
    game_datetime_est,
    game_time_est,
    season_type,
    is_in_season_tournament,
    game_status,
    days_until_game,

    -- Teams
    home_team_name,
    home_team_id,
    away_team_name,
    away_team_id,

    -- Rest advantage
    home_rest_days,
    away_rest_days,
    home_game_num,

    -- Season progress
    away_game_num,
    home_points,

    -- Back-to-back indicators
    away_points,
    winner_team_name,

    -- Game result
    home_rest_days - away_rest_days as rest_advantage,
    coalesce(home_rest_days = 0, false) as home_back_to_back,
    coalesce(away_rest_days = 0, false) as away_back_to_back,
    case
        when home_points is not null then abs(home_points - away_points)
    end as point_differential,

    -- Matchup string for easy filtering
    home_team_name || ' vs ' || away_team_name as matchup

from schedule_with_rest
order by game_date, game_time_est
