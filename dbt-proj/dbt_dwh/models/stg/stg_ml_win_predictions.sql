{{
    config(
        materialized='table'
    )
}}

with source as (

    select *
    from {{ source('raw', 'raw_ml_win_predictions') }}

),

cleaned as (

    select
        game_date::date as game_date,
        home_team_name,
        away_team_name,
        home_win_pred
    from source

)

select
    *,
    md5(game_date::varchar || '|' || home_team_name || '|' || away_team_name)::uuid as prediction_uuid
from cleaned
