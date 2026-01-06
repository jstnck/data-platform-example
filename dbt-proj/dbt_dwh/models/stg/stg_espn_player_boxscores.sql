{{
    config(
        materialized='table'
    )
}}

with source as (
    select * from {{ source('raw', 'raw_espn_summary') }}
),

flattened as (
    select
        event_id,
        json_extract(stat_metadata, '$.keys')::varchar [] as stat_keys,
        athlete_data,
        json_extract_string(team_data, '$.team.id') as team_id

    from source,
        unnest(json_extract(boxscore, '$.players')::json []) as t (team_data),
        unnest(json_extract(team_data, '$.statistics')::json []) as s (stat_metadata),
        unnest(json_extract(stat_metadata, '$.athletes')::json []) as a (athlete_data)
),

final as (
    select
        event_id,
        team_id,
        json_extract(athlete_data, '$.stats')::varchar [] as stats_array,
        stat_keys,
        (json_extract_string(athlete_data, '$.starter'))::boolean as is_starter,
        (json_extract_string(athlete_data, '$.didNotPlay'))::boolean as did_not_play,
        json_extract_string(athlete_data, '$.athlete.id') as player_id,
        json_extract_string(athlete_data, '$.athlete.displayName') as player_name,

        -- Stats
        json_extract_string(athlete_data, '$.athlete.jersey') as jersey_number,
        json_extract_string(athlete_data, '$.athlete.position.abbreviation') as player_position,

        -- Key stats extracted
        case
            when (json_extract_string(athlete_data, '$.didNotPlay'))::boolean then null
            else try_cast(stats_array[list_position(stat_keys, 'minutes')] as varchar)
        end as minutes,

        case
            when (json_extract_string(athlete_data, '$.didNotPlay'))::boolean then null
            else try_cast(stats_array[list_position(stat_keys, 'points')] as integer)
        end as points,

        case
            when (json_extract_string(athlete_data, '$.didNotPlay'))::boolean then null
            else try_cast(stats_array[list_position(stat_keys, 'rebounds')] as integer)
        end as rebounds,

        case
            when (json_extract_string(athlete_data, '$.didNotPlay'))::boolean then null
            else try_cast(stats_array[list_position(stat_keys, 'assists')] as integer)
        end as assists

    from flattened
)

select
    *,
    md5(event_id || '|' || player_id)::uuid as player_boxscore_uuid
from final
