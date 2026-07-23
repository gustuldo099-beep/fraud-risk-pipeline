-- int_client_behavior: métricas comportamentais por cliente
with transactions as (
    select * from {{ ref('stg_transactions') }}
),

client_metrics as (
    select
        client_id,
        count(*)                                        as total_transactions,
        avg(amount)                                     as avg_amount,
        stddev(amount)                                  as std_amount,
        max(amount)                                     as max_amount,
        sum(amount)                                     as total_amount,
        -- Coeficiente de variação: mede volatilidade de gastos
        case
            when avg(amount) > 0
            then stddev(amount) / avg(amount)
            else 0
        end                                             as transaction_value_cv,
        count(distinct origin_city)                     as distinct_cities,
        count(distinct transaction_type)                as distinct_tx_types
    from transactions
    group by client_id
)

select * from client_metrics
