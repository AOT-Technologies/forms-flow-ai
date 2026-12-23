#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 AOT Technologies
#
# SPDX-License-Identifier: Apache-2.0

# Installs and builds formsflow.ai for the OSS Scanner image. Usage: build.sh python|bpm|web
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENVS="${VENVS:-/opt/venvs}"
TEST_TOOLS="pytest pytest-asyncio pytest-cov pytest-it pytest-mock lovely-pytest-docker rsa"

build_python() {
  local service venv
  for service in api documents data-layer; do
    venv="$VENVS/$service"
    python3.13 -m venv "$venv"
    cd "$ROOT/forms-flow-$service"
    # requirements.txt pulls formsflow_api_utils from a release branch on GitHub.
    # Skip that copy and install the one in this checkout, so the scanned code is the code that runs.
    grep -v '^formsflow_api_utils' requirements.txt > "/tmp/$service-requirements.txt"
    if [[ "$service" == data-layer ]]; then
      # shellcheck disable=SC2086
      "$venv/bin/pip" install -q -r "/tmp/$service-requirements.txt" $TEST_TOOLS
    else
      # shellcheck disable=SC2086
      "$venv/bin/pip" install -q -r "/tmp/$service-requirements.txt" -e "$ROOT/forms-flow-api-utils" $TEST_TOOLS
      "$venv/bin/pip" install -q --no-deps -e .
    fi
    "$venv/bin/pip" check
  done
}

build_bpm() {
  cd "$ROOT/forms-flow-bpm"
  # Runs the tests too, so Maven also caches its test plugins for offline use.
  mvn -B -q -s settings-docker.xml install -P camunda -Dmaven.test.failure.ignore=true
}

build_web() {
  local package
  for package in forms-flow-web forms-flow-web-root-config; do
    cd "$ROOT/$package"
    npm ci --ignore-scripts --no-audit --no-fund
    npm run build
  done
}

case "${1:-}" in
  python|bpm|web) "build_$1" ;;
  *) echo "usage: $0 python|bpm|web" >&2; exit 2 ;;
esac
