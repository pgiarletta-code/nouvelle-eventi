#!/bin/bash
# Production-like startup check against a copied DB (prodsim_db) on port 8765.
cd /app/backend
PORT=8765
for run in 1 2; do
  DB_NAME=prodsim_db PUBLIC_APP_URL=https://nouvelleventi.it SUPERADMIN_EMAIL=superadmin@studionouvelle.it SUPERADMIN_PASSWORD='ProdSim-2026!x' \
    timeout 45 /root/.venv/bin/uvicorn server:app --host 127.0.0.1 --port $PORT > /tmp/sim$run.log 2>&1 &
  PID=$!
  sleep 25
  echo "== run $run"
  curl -s -o /dev/null -w "openapi %{http_code}\n" localhost:$PORT/api/openapi.json
  curl -s -X POST localhost:$PORT/api/auth/login -H "Content-Type: application/json" -d '{"email":"superadmin@studionouvelle.it","password":"ProdSim-2026!x"}' | head -c 60; echo
  curl -s -X POST localhost:$PORT/api/auth/login -H "Content-Type: application/json" -d '{"email":"admin@ateliersignore.it","password":"Atelier2026!"}' | grep -o '"next":"[a-z-]*"'
  kill $PID 2>/dev/null; wait $PID 2>/dev/null
  grep -E "Migrazione|Seed|Traceback|ERROR|Indice globale|SUPERADMIN|Scheduler started" /tmp/sim$run.log | cut -c1-600
done
