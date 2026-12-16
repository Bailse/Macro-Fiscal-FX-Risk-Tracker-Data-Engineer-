SELECT
    CAST(record_date AS DATE) AS record_date,
    CAST(security_type_desc AS VARCHAR) AS security_type_desc,
    CAST(security_desc AS VARCHAR) AS security_desc,
    CAST(avg_interest_rate_amt AS DECIMAL(18,6)) AS avg_interest_rate_amt
FROM {{source('bronze', 'treasury_interest')}}
WHERE record_date IS NOT NULL AND security_type_desc IS NOT NULL AND security_desc is NOT NULL
QUALIFY 
    ROW_NUMBER() OVER (
        PARTITION BY CAST(record_date AS DATE), CAST(security_type_desc AS VARCHAR), CAST(security_desc AS VARCHAR)
        ORDER BY dt DESC
    ) = 1