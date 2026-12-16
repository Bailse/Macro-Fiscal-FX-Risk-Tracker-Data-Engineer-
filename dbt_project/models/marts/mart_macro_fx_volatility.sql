 WITH monthly_interest AS (
    SELECT
    DATE_TRUNC('month' , record_date) AS interest_month , 
    AVG(avg_interest_rate_amt) AS avg_treasury_interest_rate
    FROM {{ref('stg_treasury_interest')}}
    GROUP BY 1
    )
    ,
    fx_volatility AS (
            SELECT record_date, base, quote, rate, daily_return,
            STDDEV_SAMP(daily_return) OVER (
            PARTITION BY base, quote
            ORDER BY record_date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS rolling_30d_volatility
        FROM {{ref('fct_fx_rates')}}
    )

    SELECT     
        fx.record_date,                     
        fx.base,
        fx.quote,
        fx.rate,
        fx.daily_return,
        fx.rolling_30d_volatility,
        d.tot_pub_debt_out_amt,             
        d.debt_change_1d,                   
        mi.avg_treasury_interest_rate       
    FROM fx_volatility fx
    LEFT JOIN {{ref('fct_daily_debt')}} d ON fx.record_date = d.record_date
    LEFT JOIN monthly_interest mi ON DATE_TRUNC('month', fx.record_date) = mi.interest_month