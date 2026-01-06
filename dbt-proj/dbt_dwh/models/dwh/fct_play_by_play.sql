{{
    config(
        materialized='table',
        schema='dwh'
    )
}}

with plays as (
    select * from {{ ref('stg_espn_summary_play_by_play') }}
),

games as (
    select
        event_id,
        home_team_id,
        away_team_id,
        start_est as game_datetime,
        local_date_est as game_date
    from {{ ref('stg_espn_scoreboard') }}
),

enriched as (
    select
        -- UUID and Identifiers (inherit from staging)
        p.play_uuid,
        p.play_id,
        p.event_id,
        p.sequence_number,

        -- Game context
        g.game_date,
        g.game_datetime,
        g.home_team_id,
        g.away_team_id,

        -- Team/Player FKs
        p.team_id,
        p.player_id_1 as player_id,

        p.player_id_2 as assist_player_id,
        p.player_id_3,
        p.play_type_id,

        -- Play classification
        p.play_type_text,
        p.play_text,
        p.period_number,

        -- Time attributes
        p.period_display,
        p.clock_display,
        p.score_value as points_scored,

        -- Parse clock to seconds (format: "MM:SS")
        -- Handle empty strings and null values
        p.home_score,

        -- Calculate total game seconds elapsed
        -- Each period is 12 minutes (720 seconds) for NBA
        p.away_score,

        -- Scoring metrics
        p.scoring_play,
        p.shooting_play,
        p.coordinate_x,
        p.coordinate_y,
        p.shooting_play as is_shot_attempt,
        p.wallclock,

        -- Shot coordinates
        p._dlt_load_id,
        case
            when p.team_id = g.home_team_id then g.away_team_id
            when p.team_id = g.away_team_id then g.home_team_id
        end as opponent_team_id,

        -- Derived flags from play type and text
        case
            when p.clock_display is null or p.clock_display = '' then null
            else
                try_cast(split_part(p.clock_display, ':', 1) as integer) * 60
                + try_cast(split_part(p.clock_display, ':', 2) as integer)
        end as period_seconds_remaining,
        case
            when p.clock_display is null or p.clock_display = '' then null
            else
                (p.period_number - 1) * 720
                + (720 - (
                    try_cast(split_part(p.clock_display, ':', 1) as integer) * 60
                    + try_cast(split_part(p.clock_display, ':', 2) as integer)
                ))
        end as game_seconds_elapsed,
        p.home_score - p.away_score as score_margin,
        (p.scoring_play and p.shooting_play) as is_made_shot,
        (lower(p.play_text) like '%three point%' or lower(p.play_text) like '%3-point%') as is_three_pointer,
        (lower(p.play_type_text) like '%free throw%') as is_free_throw,
        (lower(p.play_text) like '%assists%') as is_assist,
        (lower(p.play_type_text) like '%turnover%') as is_turnover,
        (lower(p.play_type_text) like '%steal%' or lower(p.play_text) like '%steals%') as is_steal,
        (lower(p.play_type_text) like '%foul%') as is_foul,
        (lower(p.play_type_text) like '%rebound%') as is_rebound,
        (lower(p.play_type_text) = 'offensive rebound') as is_offensive_rebound,
        (lower(p.play_type_text) = 'defensive rebound') as is_defensive_rebound,
        (lower(p.play_text) like '%block%') as is_block,

        -- Metadata
        (lower(p.play_type_text) = 'substitution') as is_substitution,
        (lower(p.play_type_text) like '%timeout%') as is_timeout

    from plays as p
    left join games as g on p.event_id = g.event_id
)

select * from enriched
