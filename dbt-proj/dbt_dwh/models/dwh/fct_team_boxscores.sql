{{
    config(
        materialized='view',
        schema='dwh'
    )
}}

with team_stats_parsed as (
    select
        tb.team_boxscore_uuid,
        tb.event_id,
        tb.team_id,
        tb.team_name,
        tb.home_away,

        -- Parse statistics array into individual columns
        -- Note: ESPN stores made-attempted as combined fields like "45-89"
        max(case
            when json_extract_string(stat.value, '$.name') = 'fieldGoalsMade-fieldGoalsAttempted'
                then cast(split_part(json_extract_string(stat.value, '$.displayValue'), '-', 1) as integer)
        end) as field_goals_made,
        max(case
            when json_extract_string(stat.value, '$.name') = 'fieldGoalsMade-fieldGoalsAttempted'
                then cast(split_part(json_extract_string(stat.value, '$.displayValue'), '-', 2) as integer)
        end) as field_goals_attempted,

        max(case
            when json_extract_string(stat.value, '$.name') = 'threePointFieldGoalsMade-threePointFieldGoalsAttempted'
                then cast(split_part(json_extract_string(stat.value, '$.displayValue'), '-', 1) as integer)
        end) as three_point_made,
        max(case
            when json_extract_string(stat.value, '$.name') = 'threePointFieldGoalsMade-threePointFieldGoalsAttempted'
                then cast(split_part(json_extract_string(stat.value, '$.displayValue'), '-', 2) as integer)
        end) as three_point_attempted,

        max(case
            when json_extract_string(stat.value, '$.name') = 'freeThrowsMade-freeThrowsAttempted'
                then cast(split_part(json_extract_string(stat.value, '$.displayValue'), '-', 1) as integer)
        end) as free_throws_made,
        max(case
            when json_extract_string(stat.value, '$.name') = 'freeThrowsMade-freeThrowsAttempted'
                then cast(split_part(json_extract_string(stat.value, '$.displayValue'), '-', 2) as integer)
        end) as free_throws_attempted,

        max(case
            when json_extract_string(stat.value, '$.name') = 'totalRebounds'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as total_rebounds,
        max(case
            when json_extract_string(stat.value, '$.name') = 'offensiveRebounds'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as offensive_rebounds,
        max(case
            when json_extract_string(stat.value, '$.name') = 'defensiveRebounds'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as defensive_rebounds,

        max(case
            when json_extract_string(stat.value, '$.name') = 'assists'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as assists,
        max(case
            when json_extract_string(stat.value, '$.name') = 'steals'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as steals,
        max(case
            when json_extract_string(stat.value, '$.name') = 'blocks'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as blocks,
        max(case
            when json_extract_string(stat.value, '$.name') = 'turnovers'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as turnovers,

        max(case
            when json_extract_string(stat.value, '$.name') = 'fouls'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as fouls,
        max(case
            when json_extract_string(stat.value, '$.name') = 'largestLead'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as largest_lead,
        max(case
            when json_extract_string(stat.value, '$.name') = 'fastBreakPoints'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as fast_break_points,
        max(case
            when json_extract_string(stat.value, '$.name') = 'pointsInPaint'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as points_in_paint,
        max(case
            when json_extract_string(stat.value, '$.name') = 'turnoverPoints'
                then cast(json_extract_string(stat.value, '$.displayValue') as integer)
        end) as points_off_turnovers

    from {{ ref('stg_espn_team_boxscores') }} as tb,
        json_each(tb.team_statistics) as stat
    group by
        tb.team_boxscore_uuid,
        tb.event_id,
        tb.team_id,
        tb.team_name,
        tb.home_away
),

team_games as (
    select
        tsp.team_boxscore_uuid,
        tsp.event_id,
        s.local_date_est as game_date,
        s.start_est as game_datetime,
        tsp.team_id,
        tsp.home_away,
        tsp.field_goals_made,
        tsp.field_goals_attempted,
        tsp.three_point_made,
        tsp.three_point_attempted,
        tsp.free_throws_made,
        tsp.free_throws_attempted,
        tsp.total_rebounds,
        tsp.offensive_rebounds,
        tsp.defensive_rebounds,
        tsp.assists,
        tsp.steals,
        tsp.blocks,
        tsp.turnovers,
        tsp.fouls,
        tsp.largest_lead,
        tsp.fast_break_points,
        tsp.points_in_paint,
        tsp.points_off_turnovers,
        round(cast(tsp.field_goals_made as double) / nullif(tsp.field_goals_attempted, 0), 3) as field_goal_pct,
        round(cast(tsp.three_point_made as double) / nullif(tsp.three_point_attempted, 0), 3) as three_point_pct,
        round(cast(tsp.free_throws_made as double) / nullif(tsp.free_throws_attempted, 0), 3) as free_throw_pct,
        case
            when tsp.team_id = s.home_team_id then s.away_team_id
            when tsp.team_id = s.away_team_id then s.home_team_id
        end as opponent_team_id,
        case
            when tsp.home_away = 'home' then s.home_points
            when tsp.home_away = 'away' then s.away_points
        end as points_scored,
        case
            when tsp.home_away = 'home' then s.away_points
            when tsp.home_away = 'away' then s.home_points
        end as opponent_points,
        coalesce(tsp.team_id = s.winner_team_id, false) as is_win

    from team_stats_parsed as tsp
    inner join {{ ref('stg_espn_scoreboard') }} as s
        on tsp.event_id = s.event_id
)

select
    tg.team_boxscore_uuid,
    tg.event_id,
    tg.game_date,
    tg.game_datetime,
    t.team_name,
    opp.team_name as opponent_team_name,
    tg.home_away,
    tg.points_scored,
    tg.opponent_points,
    tg.is_win,
    tg.field_goals_made,
    tg.field_goals_attempted,
    tg.field_goal_pct,
    tg.three_point_made,
    tg.three_point_attempted,
    tg.three_point_pct,
    tg.free_throws_made,
    tg.free_throws_attempted,
    tg.free_throw_pct,
    tg.total_rebounds,
    tg.offensive_rebounds,
    tg.defensive_rebounds,
    tg.assists,
    tg.steals,
    tg.blocks,
    tg.turnovers,
    tg.fouls,
    tg.largest_lead,
    tg.fast_break_points,
    tg.points_in_paint,
    tg.points_off_turnovers
from team_games as tg
inner join {{ ref('dim_teams') }} as t on tg.team_id = t.team_id
inner join {{ ref('dim_teams') }} as opp on tg.opponent_team_id = opp.team_id
