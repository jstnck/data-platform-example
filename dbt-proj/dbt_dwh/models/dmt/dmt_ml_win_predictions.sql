{{
    config(
        materialized='view',
        schema='dmt'
    )
}}

with predictions as (
    select
        prediction_uuid,
        game_date,
        home_team_name,
        away_team_name,
        home_win_pred
    from {{ ref('stg_ml_win_predictions') }}
)

select
    prediction_uuid,
    game_date,
    home_team_name,
    away_team_name,
    home_win_pred,

    -- Derived fields for easier analysis
    case
        when home_win_pred = 1 then home_team_name
        when home_win_pred = 0 then away_team_name
    end as predicted_winner,

    case
        when home_win_pred = 1 then 'Home'
        when home_win_pred = 0 then 'Away'
    end as predicted_winner_home_away,

    home_team_name || ' vs ' || away_team_name as matchup

from predictions
order by game_date desc
