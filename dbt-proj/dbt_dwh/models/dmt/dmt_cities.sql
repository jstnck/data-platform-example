with ref_table as (
    select *
    from {{ ref('dim_teams') }}
),

just_cities as (
    select city
    from ref_table
)

select * from just_cities
