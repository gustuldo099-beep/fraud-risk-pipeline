-- stg_clients: limpeza e tipagem dos clientes brutos
with source as (
    select * from {{ source('raw', 'clients') }}
),

renamed as (
    select
        client_id,
        cpf,
        name                                    as client_name,
        city                                    as home_city,
        cast(avg_transaction_value as numeric(18,2)) as avg_transaction_value,
        cast(std_transaction_value as numeric(18,2)) as std_transaction_value,
        bank_code,
        agency,
        account,
        cast(created_at as timestamp)           as created_at
    from source
    where client_id is not null
)

select * from renamed
