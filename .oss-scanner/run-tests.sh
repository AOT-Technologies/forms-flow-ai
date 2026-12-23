#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 AOT Technologies
#
# SPDX-License-Identifier: Apache-2.0

# Runs formsflow.ai tests with no network.
# Usage: run-tests.sh all
#        run-tests.sh utils|api|documents|data-layer|bpm|web [extra test arguments]
# WARNING: the API tests drop and recreate the public schema of the local "postgres" database.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENVS="${VENVS:-/opt/venvs}"

REALM=http://localhost:8081/auth/realms/forms-flow-ai
export FLASK_ENV=testing SKIP_IN_CI=True USE_DOCKER_MOCK=False
export DATABASE_URL_TEST=postgresql://postgres:postgres@localhost:5432/postgres
export FORMSFLOW_API_URL=http://localhost:5000 FORMSFLOW_DOC_API_URL=http://localhost:5006
export KEYCLOAK_URL=http://localhost:8081 KEYCLOAK_URL_REALM=forms-flow-ai KEYCLOAK_BPM_CLIENT_SECRET=demo
export JWT_OIDC_ISSUER=$REALM JWT_OIDC_AUDIENCE=forms-flow-web JWT_OIDC_ALGORITHMS=RS256 JWT_OIDC_CACHING_ENABLED=True
export JWT_OIDC_WELL_KNOWN_CONFIG=$REALM/.well-known/openid-configuration
export JWT_OIDC_JWKS_URI=$REALM/protocol/openid-connect/certs
export BPM_API_URL=http://localhost:8080/camunda BPM_CLIENT_ID=forms-flow-bpm BPM_CLIENT_SECRET=demo
export BPM_TOKEN_API=$REALM/protocol/openid-connect/token
export INSIGHT_API_URL=http://localhost:8080/analytics INSIGHT_API_KEY=test
export FORMIO_URL=http://localhost:8080/forms FORMIO_ROOT_EMAIL=test@test.com FORMIO_ROOT_PASSWORD=test

# Tests sign tokens with the throwaway RSA test key that is already public in TestConfig.
load_test_key() {
  JWT_OIDC_TEST_PRIVATE_KEY_PEM="$("$VENVS/api/bin/python" - "$ROOT/forms-flow-api/src/formsflow_api/config.py" <<'PY'
import ast, base64, sys
from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric import rsa

jwk = {}
for node in ast.walk(ast.parse(open(sys.argv[1], encoding="utf-8").read())):
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "JWT_OIDC_TEST_PRIVATE_KEY_JWKS":
        item = node.value.values[0].elts[0]
        jwk = {k.value: v.value for k, v in zip(item.keys, item.values) if isinstance(v, ast.Constant)}
num = lambda n: int.from_bytes(base64.urlsafe_b64decode(jwk[n] + "=" * (-len(jwk[n]) % 4)), "big")
key = rsa.RSAPrivateNumbers(
    num("p"), num("q"), num("d"), num("dp"), num("dq"), num("qi"), rsa.RSAPublicNumbers(num("e"), num("n"))
).private_key()
print(key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.TraditionalOpenSSL, ser.NoEncryption()).decode())
PY
)"
  export JWT_OIDC_TEST_PRIVATE_KEY_PEM
}

start_postgres() {
  local version
  version="$(ls /usr/lib/postgresql | sort -V | tail -1)"
  pg_ctlcluster "$version" main status >/dev/null 2>&1 || pg_ctlcluster "$version" main start
  for _ in $(seq 30); do su postgres -c "psql -qc 'select 1'" >/dev/null 2>&1 && break; sleep 1; done
  su postgres -c "psql -qc \"alter user postgres password 'postgres'\""
}

# --keepalive stops the Docker plugin from running "docker compose down"; there is no Docker in this image.
py() { # py <venv> <directory> [arguments]
  local venv="$1" dir="$2"; shift 2
  (cd "$ROOT/$dir" && "$VENVS/$venv/bin/python" -m pytest -q --no-cov -o log_cli=false --tb=short "$@")
}

run() {
  local target="$1"; shift
  case "$target" in
    utils)      py api forms-flow-api-utils "$@" ;;
    api)        load_test_key; start_postgres; py api forms-flow-api --keepalive "$@" ;;
    documents)  load_test_key; py documents forms-flow-documents --keepalive "$@" ;;
    data-layer) py data-layer forms-flow-data-layer "$@" ;;
    bpm)        (cd "$ROOT/forms-flow-bpm" && mvn -o -B -q -s settings-docker.xml test -P camunda "$@") ;;
    web)        (cd "$ROOT/forms-flow-web" && CI=true npx --no-install craco test --watchAll=false --silent "$@") ;;
    *) echo "usage: $0 utils|api|documents|data-layer|bpm|web|all" >&2; return 2 ;;
  esac
}

if [[ "${1:-}" == all ]]; then
  # The suites use pytest, Maven and Jest, which share no options. For example, -v makes Maven skip the tests.
  if [[ $# -gt 1 ]]; then
    echo "$0: 'all' takes no extra arguments; pass them to a single target" >&2
    exit 2
  fi
  status=0
  for target in utils api documents data-layer bpm web; do
    echo "== $target"
    run "$target" || status=1
  done
  exit "$status"
fi
run "$@"
