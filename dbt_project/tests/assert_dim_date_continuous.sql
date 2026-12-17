WITH date_check AS (
    SELECT
        date_day,
        LAG(date_day) OVER (ORDER BY date_day) AS prev_date  
    FROM {{ ref('dim_date') }}
)

SELECT 
    date_day,
    prev_date
FROM date_check
WHERE prev_date IS NOT NULL
 AND date_day - prev_date != 1