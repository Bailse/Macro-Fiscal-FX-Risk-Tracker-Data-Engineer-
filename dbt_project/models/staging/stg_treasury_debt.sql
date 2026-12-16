SELECT 
    CAST(record_date AS DATE) AS record_date,
    CAST(tot_pub_debt_out_amt AS DECIMAL(18,2)) AS tot_pub_debt_out_amt,
    CAST(debt_held_public_amt AS DECIMAL(18,2)) AS debt_held_public_amt,
    CAST(intragov_hold_amt AS DECIMAL(18,2)) AS intragov_hold_amt
FROM {{source('bronze', 'treasury_debt')}}
WHERE record_date IS NOT NULL
QUALIFY 

    ROW_NUMBER() OVER (
        PARTITION BY CAST(record_date AS DATE)
        ORDER BY dt DESC
    ) = 1