{{
    config(
        materialized='view',
        schema='dmt'
    )
}}

with team_totals as (
    select
        team_name,
        count(*) as games_played,

        -- Shooting totals
        sum(field_goals_made) as total_fg_made,
        sum(field_goals_attempted) as total_fg_attempted,
        sum(three_point_made) as total_3p_made,
        sum(three_point_attempted) as total_3p_attempted,
        sum(free_throws_made) as total_ft_made,
        sum(free_throws_attempted) as total_ft_attempted,

        -- Two-pointers (derived from FG - 3P)
        sum(field_goals_made - three_point_made) as total_2p_made,
        sum(field_goals_attempted - three_point_attempted) as total_2p_attempted,

        -- Rebounds
        sum(offensive_rebounds) as total_oreb,
        sum(defensive_rebounds) as total_dreb,
        sum(total_rebounds) as total_reb,

        -- Other stats
        sum(assists) as total_ast,
        sum(steals) as total_stl,
        sum(blocks) as total_blk,
        sum(turnovers) as total_tov,
        sum(fouls) as total_pf,
        sum(points_scored) as total_pts

    from {{ ref('fct_team_boxscores') }}
    group by team_name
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

from team_totals
order by points_per_game desc
