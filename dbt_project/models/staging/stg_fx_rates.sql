SELECT
    CAST(record_date as DATE) as record_date,
    CAST(base as VARCHAR) as base,
    CAST(quote as VARCHAR) as quote,
    CAST(rate as DECIMAL(18,4)) as rate
FROM {{source('bronze', 'fx_rates')}}
WHERE record_date IS NOT NULL AND base IS NOT NULL AND quote IS NOT NULL AND rate IS NOT NULL
QUALIFY 
    ROW_NUMBER() OVER (
        PARTITION BY CAST(record_date AS DATE), CAST(base AS VARCHAR), CAST(quote AS VARCHAR)
        ORDER BY dt DESC
    ) = 1
