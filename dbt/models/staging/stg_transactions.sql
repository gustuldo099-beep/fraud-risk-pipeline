-- stg_transactions: limpeza e tipagem das transações brutas
with source as (
    select * from {{ source('raw', 'transactions') }}
),

renamed as (
    select
        transaction_id,
        client_id,
        cast(amount as numeric(18, 2))        as amount,
        transaction_type,
        origin_city,
        destination_bank,
        cast(timestamp as timestamp)           as transaction_at,
        extract(hour from cast(timestamp as timestamp)) as transaction_hour,
        is_fraud_injected                      as is_fraud_ground_truth
    from source
    where amount > 0
      and transaction_id is not null
)

select * from renamed
