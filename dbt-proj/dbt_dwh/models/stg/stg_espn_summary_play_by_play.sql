{{
    config(
        materialized='table'
    )
}}

with source as (
    select * from {{ source('raw', 'raw_espn_summary') }}
),

final_table as (
    select
        event_id,
        json_extract_string(play_data, '$.sequenceNumber')::integer as sequence_number,
        json_extract_string(play_data, '$.awayScore')::integer as away_score,

        json_extract_string(play_data, '$.homeScore')::integer as home_score,
        json_extract_string(play_data, '$.scoringPlay')::boolean as scoring_play,
        json_extract_string(play_data, '$.scoreValue')::integer as score_value,

        json_extract_string(play_data, '$.shootingPlay')::boolean as shooting_play,
        json_extract_string(play_data, '$.period.number')::integer as period_number,
        json_extract_string(play_data, '$.coordinate.x')::integer as coordinate_x,
        json_extract_string(play_data, '$.coordinate.y')::integer as coordinate_y,
        json_extract_string(play_data, '$.wallclock')::timestamp as wallclock,

        _dlt_load_id,
        json_extract_string(play_data, '$.id') as play_id,
        json_extract_string(play_data, '$.type.id') as play_type_id,

        json_extract_string(play_data, '$.type.text') as play_type_text,

        -- Extract up to 3 participants
        json_extract_string(play_data, '$.text') as play_text,
        json_extract_string(play_data, '$.period.displayValue') as period_display,
        json_extract_string(play_data, '$.clock.displayValue') as clock_display,

        json_extract_string(play_data, '$.team.id') as team_id,
        json_extract_string(play_data, '$.participants[0].athlete.id') as player_id_1,

        json_extract_string(play_data, '$.participants[1].athlete.id') as player_id_2,

        json_extract_string(play_data, '$.participants[2].athlete.id') as player_id_3

    from source,
        unnest(json_extract(plays, '$')::json []) as t (play_data)
    where plays is not null
)

select
    *,
    md5(event_id || '|' || play_id)::uuid as play_uuid
from final_table
