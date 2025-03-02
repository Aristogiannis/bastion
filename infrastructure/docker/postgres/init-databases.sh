#!/bin/bash
set -e

# Create separate databases for each microservice
# This enforces data isolation between bounded contexts

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" <<-EOSQL
    CREATE DATABASE bastion_market;
    CREATE DATABASE bastion_portfolio;
    CREATE DATABASE bastion_analytics;
    CREATE DATABASE bastion_insights;

    GRANT ALL PRIVILEGES ON DATABASE bastion_market TO $POSTGRES_USER;
    GRANT ALL PRIVILEGES ON DATABASE bastion_portfolio TO $POSTGRES_USER;
    GRANT ALL PRIVILEGES ON DATABASE bastion_analytics TO $POSTGRES_USER;
    GRANT ALL PRIVILEGES ON DATABASE bastion_insights TO $POSTGRES_USER;
EOSQL

echo "All Bastion databases created successfully."
