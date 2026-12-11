#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v docker >/dev/null || { echo 'Docker required'; exit 2; }
name="aidexa-acceptance-$(python -c 'import uuid; print(uuid.uuid4().hex)')"
cleanup(){ docker rm -fv "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
docker run -d --name "$name" --network none -e POSTGRES_PASSWORD=local_test_only -e POSTGRES_DB=aidexa_acceptance postgres:16 >/dev/null
for i in $(seq 1 60); do
  if docker exec "$name" pg_isready -U postgres -d aidexa_acceptance >/dev/null 2>&1; then break; fi
  sleep 1
done
docker exec "$name" psql -v ON_ERROR_STOP=1 -U postgres -d aidexa_acceptance -c "CREATE ROLE aidexa_runtime LOGIN PASSWORD 'runtime_test_only';"
# Python runner shares only the isolated database container network namespace.
docker run --rm --network "container:$name" -v "$PWD:/src:rw" -w /src \
  -e PYTHONDONTWRITEBYTECODE=1 -e AIDEXA_PEOPLE_TEST_ONLY=YES \
  -e AIDEXA_PEOPLE_MIGRATION_DSN=postgresql://postgres:local_test_only@127.0.0.1/aidexa_acceptance \
  -e AIDEXA_PEOPLE_RUNTIME_ROLE=aidexa_runtime \
  -e AIDEXA_PEOPLE_TEST_DSN=postgresql://aidexa_runtime:runtime_test_only@127.0.0.1/aidexa_acceptance \
  aidexa-acceptance-python:local sh -ec 'python migrate.py; python migrate.py; python -m unittest discover -s tests -v'
