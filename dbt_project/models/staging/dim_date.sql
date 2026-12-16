WITH bounds AS( 
    SELECT

        LEAST(
            (SELECT MIN(record_date) FROM {{ ref('stg_treasury_debt') }}),
            (SELECT MIN(record_date) FROM {{ ref('stg_fx_rates') }})
        ) AS min_date,
        GREATEST(
            (SELECT MAX(record_date) FROM {{ ref('stg_treasury_debt') }}),
            (SELECT MAX(record_date) FROM {{ ref('stg_fx_rates') }})
        ) AS max_date

),

spine AS (

    SELECT CAST(UNNEST(GENERATE_SERIES(min_date, max_date, INTERVAL 1 DAY)) AS DATE) AS date_day
    FROM bounds

)

SELECT
    date_day,
    EXTRACT(ISODOW FROM date_day) IN (6, 7) AS is_weekend
FROM spine