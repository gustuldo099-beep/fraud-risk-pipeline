-- mart_fraud_analysis: visão analítica de fraude para o dashboard
with fraud_flags as (
    select * from {{ ref('int_fraud_flags') }}
)

select
    client_id,
    origin_city,
    count(*)                                            as total_transactions,
    sum(case when fraud_score >= 50 then 1 else 0 end)  as high_risk_transactions,
    round(
        sum(case when fraud_score >= 50 then 1 else 0 end)::numeric
        / nullif(count(*), 0) * 100, 2
    )                                                   as fraud_rate_pct,
    avg(fraud_score)                                    as avg_fraud_score,
    max(fraud_score)                                    as max_fraud_score,
    sum(amount)                                         as total_amount,
    max(transaction_at)                                 as last_transaction_at
from fraud_flags
group by client_id, origin_city
