WITH base_rates AS (
    SELECT record_date,
        base,
        quote,
        rate,
        is_forward_filled,
        LAG (rate) OVER (PARTITION BY base,quote ORDER BY record_date) AS prev_rate
    FROM {{ref('int_fx_rates_daily')}}

    )

    SELECT 
        record_date,
        base,
        quote,
        rate,
        is_forward_filled,
        prev_rate,
        (rate - prev_rate) / NULLIF(prev_rate,0) AS daily_return
    FROM base_rates