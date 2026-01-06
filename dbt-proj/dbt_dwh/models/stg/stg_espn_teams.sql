{{
    config(
        materialized='table'
    )
}}

with stg_table as (
    select
        id as team_id,
        uid as team_uid,
        abbreviation as team_code,
        display_name as full_name,
        location as city,
        name as nickname,
        logo_href as logo_url,
        'NBA' as league
    from {{ source('raw', 'raw_espn_teams') }}
)

select
    *,
    md5(team_id)::uuid as team_uuid
from stg_table
