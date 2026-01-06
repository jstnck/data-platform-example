-- this sql reads from raw.scoreboard, getting all data from the 'events' json array
-- there is more data that can be extracted

{{ config(
    materialized='incremental',
    unique_key='event_id'
) }}

with source as (
    select
        s.date_str,
        json_extract_string(event_data.value, '$.id') as event_id,
        json_extract_string(event_data.value, '$.uid') as event_uid,
        json_extract_string(event_data.value, '$.date') as utc_datetime_raw,
        json_extract_string(event_data.value, '$.shortName') as short_name,
        json_extract(event_data.value, '$.competitions[0].competitors') as competitors
    from {{ source('raw', 'raw_espn_scoreboard') }} as s,
        json_each(s.events) as event_data
    {% if is_incremental() %}
        where s.date_str >= (
            select
                coalesce(
                    strftime(strptime(max(t.date_str), '%Y%m%d') - interval 1 day, '%Y%m%d'),
                    '19000101'
                )
            from {{ this }} as t
        )
    {% endif %}
),

teams as (
    select
        s.date_str,
        s.event_id,
        s.event_uid,
        s.short_name,
        -- Normalize to format "YYYY-MM-DD HH:MM:SSZ"
        cast(json_extract_string(comp.value, '$.score') as integer) as points,
        regexp_replace(
            regexp_replace(s.utc_datetime_raw, 'T', ' '),  -- Replace 'T' with space
            'Z$', ':00Z'                                   -- Add ':00' if missing seconds
        ) as utc_datetime,
        json_extract_string(comp.value, '$.team.id') as team_id,
        json_extract_string(comp.value, '$.team.displayName') as team_name,
        json_extract_string(comp.value, '$.homeAway') as home_away,
        json_extract_string(comp.value, '$.winner') as winner_flag
    from source as s,
        json_each(s.competitors) as comp
),

pivoted as (
    select
        date_str,
        event_id,
        event_uid,
        short_name,
        utc_datetime,
        max(case when home_away = 'home' then team_id end) as home_team_id,
        max(case when home_away = 'away' then team_id end) as away_team_id,
        max(case when home_away = 'home' then team_name end) as home_team_name,
        max(case when home_away = 'away' then team_name end) as away_team_name,
        max(case when home_away = 'home' then points end) as home_points,
        max(case when home_away = 'away' then points end) as away_points,
        max(case when winner_flag = 'true' then team_id end) as winner_team_id
    from teams
    group by date_str, event_id, event_uid, short_name, utc_datetime
)

select
    *,
    cast(md5(event_id) as uuid) as game_uuid,
    (cast(utc_datetime as timestamptz) at time zone 'America/New_York') as start_est,
    strftime((cast(utc_datetime as timestamptz) at time zone 'America/New_York'), '%Y-%m-%d') as local_date_est,
    strftime((cast(utc_datetime as timestamptz) at time zone 'America/New_York'), '%H:%M') as local_start_time_est
from pivoted
