WITH currencies AS (
    SELECT DISTINCT base, quote FROM {{ ref('stg_fx_rates') }}
)
SELECT
    d.date_day AS record_date,
    c.base,
    c.quote,
    
    LAST_VALUE(f.rate IGNORE NULLS) OVER (
        PARTITION BY c.base, c.quote
        ORDER BY d.date_day
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS rate,
    (f.rate IS NULL) AS is_forward_filled
FROM {{ ref('dim_date') }} d
CROSS JOIN currencies c
LEFT JOIN {{ ref('stg_fx_rates') }} f
    ON d.date_day = f.record_date AND c.base = f.base AND c.quote = f.quote
QUALIFY rate IS NOT NULL