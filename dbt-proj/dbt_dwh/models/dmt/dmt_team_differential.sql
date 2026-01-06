{{
    config(
        materialized='view',
        schema='dmt'
    )
}}

select
    team_name,
    count(*) as games_played,
    sum(case when is_win then 1 else 0 end) as wins,
    sum(case when not is_win then 1 else 0 end) as losses,
    sum(points_scored) as points_scored,
    sum(opponent_points) as points_against,
    sum(points_scored - opponent_points) as point_differential
from {{ ref('fct_team_boxscores') }}
group by team_name
order by point_differential desc
