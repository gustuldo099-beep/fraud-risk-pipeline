-- int_fraud_flags: aplica as regras de detecção de fraude por transação
with transactions as (
    select * from {{ ref('stg_transactions') }}
),

clients as (
    select * from {{ ref('stg_clients') }}
),

client_behavior as (
    select * from {{ ref('int_client_behavior') }}
),

flagged as (
    select
        t.transaction_id,
        t.client_id,
        t.amount,
        t.transaction_type,
        t.origin_city,
        t.transaction_at,
        t.transaction_hour,
        t.is_fraud_ground_truth,
        c.home_city,
        cb.avg_amount                           as client_avg_amount,

        -- Flag 1: Valor muito acima da média do cliente
        case
            when t.amount > cb.avg_amount * 3 then 1
            else 0
        end                                     as flag_high_value,

        -- Flag 2: Cidade de origem diferente da habitual
        case
            when t.origin_city != c.home_city then 1
            else 0
        end                                     as flag_unusual_location,

        -- Flag 3: Transação de madrugada (00h-05h)
        case
            when t.transaction_hour between 0 and 4 then 1
            else 0
        end                                     as flag_unusual_hour

    from transactions t
    left join clients c using (client_id)
    left join client_behavior cb using (client_id)
)

select
    *,
    -- Score composto 0-100
    (flag_high_value * 50 + flag_unusual_location * 30 + flag_unusual_hour * 20) as fraud_score
from flagged
