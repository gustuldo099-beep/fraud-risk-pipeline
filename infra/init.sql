-- Criação dos schemas no PostgreSQL
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

-- Permissões
GRANT ALL ON SCHEMA raw TO fraud_user;
GRANT ALL ON SCHEMA staging TO fraud_user;
GRANT ALL ON SCHEMA marts TO fraud_user;
