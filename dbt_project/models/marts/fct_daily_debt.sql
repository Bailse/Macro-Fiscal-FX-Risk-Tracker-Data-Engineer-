    SELECT record_date, tot_pub_debt_out_amt, debt_held_public_amt, intragov_hold_amt ,
    (tot_pub_debt_out_amt - LAG(tot_pub_debt_out_amt) OVER (ORDER BY record_date)) AS debt_change_1d
    FROM {{ref('stg_treasury_debt')}}