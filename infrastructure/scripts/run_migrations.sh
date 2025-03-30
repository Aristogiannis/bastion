#!/bin/bash
set -e

# Run Alembic migrations for all Bastion services
SERVICES=("market-data" "portfolio" "analytics" "insight")

for service in "${SERVICES[@]}"; do
    echo "=== Running migrations for $service ==="
    cd "$(dirname "$0")/../../services/$service"
    alembic upgrade head
    cd - > /dev/null
    echo "=== $service migrations complete ==="
    echo
done

echo "All migrations completed successfully."
