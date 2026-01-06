{{
    config(
        materialized='view',
        schema='dwh'
    )
}}

select
    team_uuid,
    team_id,
    team_code,
    full_name as team_name,
    nickname,
    city,
    logo_url

from {{ ref('stg_espn_teams') }}
