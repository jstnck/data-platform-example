-- this sql reads from raw.raw_espn_season_schedule (2025-26 full season schedule)
-- extracts game-level data from the 'events' json array

{{ config(materialized='table') }}

with source as (
    select
        json_extract_string(event_data.value, '$.id') as event_id,
        json_extract_string(event_data.value, '$.uid') as event_uid,
        json_extract_string(event_data.value, '$.date') as utc_datetime_raw,
        json_extract_string(event_data.value, '$.shortName') as shortname,
        json_extract_string(event_data.value, '$.season.slug') as season_type,
        json_extract(event_data.value, '$.competitions[0].competitors') as competitors,
        json_extract(event_data.value, '$.competitions[0].notes') as notes
    from {{ source('raw', 'raw_espn_season_schedule') }} as s,
        json_each(s.events) as event_data
),

teams as (
    select
        s.event_id,
        s.event_uid,
        s.shortname,
        s.season_type,
        s.notes,
        -- Normalize to format "YYYY-MM-DD HH:MM:SSZ"
        cast(json_extract_string(comp.value, '$.score') as integer) as points,
        regexp_replace(
            regexp_replace(s.utc_datetime_raw, 'T', ' '),  -- Replace 'T' with space
            'Z$', ':00Z'                                   -- Add ':00' if missing seconds
        ) as utc_datetime,
        json_extract_string(comp.value, '$.team.id') as team_id,
        json_extract_string(comp.value, '$.team.displayName') as team_name,
        json_extract_string(comp.value, '$.homeAway') as homeaway,
        json_extract_string(comp.value, '$.winner') as winner_flag
    from source as s,
        json_each(s.competitors) as comp
),

pivoted as (
    select
        event_id,
        event_uid,
        shortname,
        utc_datetime,
        season_type,
        notes,
        max(case when homeaway = 'home' then team_id end) as home_team_id,
        max(case when homeaway = 'away' then team_id end) as away_team_id,
        max(case when homeaway = 'home' then team_name end) as home_team_name,
        max(case when homeaway = 'away' then team_name end) as away_team_name,
        max(case when homeaway = 'home' then points end) as home_points,
        max(case when homeaway = 'away' then points end) as away_points,
        max(case when winner_flag = 'true' then team_id end) as winner_team_id
    from teams
    group by event_id, event_uid, shortname, utc_datetime, season_type, notes
)

select
    event_id,
    event_uid,
    shortname,
    utc_datetime,
    '2025-26' as season_year,
    season_type,
    home_team_id,
    away_team_id,
    home_team_name,
    away_team_name,
    home_points,
    away_points,
    winner_team_id,
    cast(md5(event_id) as uuid) as game_uuid,
    case
        when notes like '%NBA Cup%' then true
        when notes like '%In-Season Tournament%' then true
        else false
    end as is_in_season_tournament,
    (cast(utc_datetime as timestamptz) at time zone 'America/New_York') as start_est,
    strftime((cast(utc_datetime as timestamptz) at time zone 'America/New_York'), '%Y-%m-%d') as local_date_est,
    strftime((cast(utc_datetime as timestamptz) at time zone 'America/New_York'), '%H:%M') as local_start_time_est
from pivoted
