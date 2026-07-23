-- mart_risk_score: score de risco por cliente (consultado pela API)
with behavior as (
    select * from {{ ref('int_client_behavior') }}
),

fraud_summary as (
    select
        client_id,
        sum(case when fraud_score >= 50 then 1 else 0 end) as fraud_flag_count,
        avg(fraud_score)                                    as avg_fraud_score
    from {{ ref('int_fraud_flags') }}
    group by client_id
),

clients as (
    select * from {{ ref('stg_clients') }}
)

select
    c.client_id,
    c.cpf,
    c.client_name,
    c.home_city,
    c.bank_code,
    b.total_transactions,
    b.avg_amount,
    b.transaction_value_cv,
    coalesce(f.fraud_flag_count, 0)             as fraud_flag_count,
    coalesce(f.avg_fraud_score, 0)              as avg_fraud_score,

    -- Score de risco final 0-100
    least(100,
        50                                                          -- Baseline
        + coalesce(f.fraud_flag_count, 0) * 8                      -- Histórico de flags
        + case when b.transaction_value_cv > 1.5 then 10 else 0 end -- Volatilidade
        + case when b.avg_amount > 10000 then 5 else 0 end          -- Ticket alto
    )::numeric(5,2)                             as risk_score,

    current_timestamp                           as calculated_at
from clients c
left join behavior b using (client_id)
left join fraud_summary f using (client_id)
