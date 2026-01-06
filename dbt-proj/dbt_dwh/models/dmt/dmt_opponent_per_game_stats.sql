{{
    config(
        materialized='view',
        schema='dmt'
    )
}}

with opponent_totals as (
    select
        t1.team_name,
        count(*) as games_played,

        -- Shooting totals (from opponents)
        sum(t2.field_goals_made) as total_fg_made,
        sum(t2.field_goals_attempted) as total_fg_attempted,
        sum(t2.three_point_made) as total_3p_made,
        sum(t2.three_point_attempted) as total_3p_attempted,
        sum(t2.free_throws_made) as total_ft_made,
        sum(t2.free_throws_attempted) as total_ft_attempted,

        -- Two-pointers (derived from FG - 3P)
        sum(t2.field_goals_made - t2.three_point_made) as total_2p_made,
        sum(t2.field_goals_attempted - t2.three_point_attempted) as total_2p_attempted,

        -- Rebounds
        sum(t2.offensive_rebounds) as total_oreb,
        sum(t2.defensive_rebounds) as total_dreb,
        sum(t2.total_rebounds) as total_reb,

        -- Other stats
        sum(t2.assists) as total_ast,
        sum(t2.steals) as total_stl,
        sum(t2.blocks) as total_blk,
        sum(t2.turnovers) as total_tov,
        sum(t2.fouls) as total_pf,
        sum(t2.points_scored) as total_pts

    from {{ ref('fct_team_boxscores') }} as t1
    inner join {{ ref('fct_team_boxscores') }} as t2
        on
            t1.event_id = t2.event_id
            and t1.opponent_team_name = t2.team_name
    group by t1.team_name
)

select
    team_name,
    games_played,
    games_played * 48 as minutes_played,

    -- Per game averages
    round(total_fg_made::double / games_played, 1) as field_goals_per_game,
    round(total_fg_attempted::double / games_played, 1) as field_goal_attempts_per_game,
    round((total_fg_made::double / nullif(total_fg_attempted, 0)) * 100, 1) as field_goal_percentage,

    round(total_3p_made::double / games_played, 1) as three_points_made_per_game,
    round(total_3p_attempted::double / games_played, 1) as three_points_attempted_per_game,
    round((total_3p_made::double / nullif(total_3p_attempted, 0)) * 100, 1) as three_point_percentage,

    round(total_2p_made::double / games_played, 1) as two_points_made_per_game,
    round(total_2p_attempted::double / games_played, 1) as two_points_attempted_per_game,
    round((total_2p_made::double / nullif(total_2p_attempted, 0)) * 100, 1) as two_point_percentage,

    round(total_ft_made::double / games_played, 1) as free_throws_made_per_game,
    round(total_ft_attempted::double / games_played, 1) as free_throws_attempted_per_game,
    round((total_ft_made::double / nullif(total_ft_attempted, 0)) * 100, 1) as free_throw_percentage,

    round(total_oreb::double / games_played, 1) as offensive_rebounds_per_game,
    round(total_dreb::double / games_played, 1) as defensive_rebounds_per_game,
    round(total_reb::double / games_played, 1) as total_rebounds_per_game,

    round(total_ast::double / games_played, 1) as assists_per_game,
    round(total_stl::double / games_played, 1) as steals_per_game,
    round(total_blk::double / games_played, 1) as blocks_per_game,
    round(total_tov::double / games_played, 1) as turnovers_per_game,
    round(total_pf::double / games_played, 1) as personal_fouls_per_game,
    round(total_pts::double / games_played, 1) as points_per_game

from opponent_totals
order by points_per_game asc
