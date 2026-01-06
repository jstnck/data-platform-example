{{
    config(
        materialized='view',
        schema='dwh'
    )
}}

with games as (
    select
        home_team_id as team_id,
        event_id,
        case when winner_team_id = home_team_id then 1 else 0 end as is_win
    from {{ ref('stg_espn_scoreboard') }}

    union all

    select
        away_team_id as team_id,
        event_id,
        case when winner_team_id = away_team_id then 1 else 0 end as is_win
    from {{ ref('stg_espn_scoreboard') }}
),

team_stats as (
    select
        team_id,
        count(*) as games_played,
        sum(is_win) as wins,
        count(*) - sum(is_win) as losses
    from games
    group by team_id
)

select
    t.team_name,
    ts.games_played,
    ts.wins,
    ts.losses,
    seed.division,
    seed.conference
from team_stats as ts
inner join {{ ref('dim_teams') }} as t on ts.team_id = t.team_id
inner join {{ ref('raw_seed_teams') }} as seed on t.city = seed.city and t.nickname = seed.nickname
order by seed.conference, ts.wins / ts.losses desc
