#!/bin/bash
set -e

# Create database if it doesn't exist
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    -- Ensure the postgres user exists and has proper permissions
    DO \$\$
    BEGIN
        IF NOT EXISTS (SELECT FROM pg_catalog.pg_user WHERE usename = 'postgres') THEN
            CREATE USER postgres WITH SUPERUSER PASSWORD 'postgres';
        END IF;
    END
    \$\$;
    
    -- Grant all privileges
    GRANT ALL PRIVILEGES ON DATABASE contextfabric TO postgres;
EOSQL

