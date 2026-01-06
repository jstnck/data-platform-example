-- Test: For every unique event_id in stg_espn_scoreboard,
-- there should be exactly 2 rows in stg_espn_team_boxscores
-- (one for home team, one for away team)

with scoreboard_count as (
    select count(distinct event_id) as unique_events
    from {{ ref('stg_espn_scoreboard') }}
),

boxscore_count as (
    select count(*) as total_rows
    from {{ ref('stg_espn_team_boxscores') }}
),

comparison as (
    select
        s.unique_events,
        b.total_rows,
        s.unique_events * 2 as expected_rows,
        b.total_rows - (s.unique_events * 2) as row_difference
    from scoreboard_count as s
    cross join boxscore_count as b
)

select *
from comparison
where expected_rows != total_rows
