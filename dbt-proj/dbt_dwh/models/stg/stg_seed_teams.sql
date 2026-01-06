{{
    config(
        materialized='table'
    )
}}

with source as (

    select *
    from {{ ref('raw_seed_teams') }}

),

cleaned as (

    select
        city,
        nickname as team_name,
        concat_ws(' ', city, nickname) as full_name
    from source

)

select
    *,
    md5(city || '|' || team_name)::uuid as team_seed_uuid
from cleaned
