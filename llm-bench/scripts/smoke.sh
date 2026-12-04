#!/usr/bin/env bash
# Offline smoke run: starts the fake model server on a spare port, runs the suites against it, writes a report.
# Uses a temp results dir. Stops only the server it started.
set -eu
cd "$(dirname "$0")/.."
PORT="${PORT:-8099}"
TMP="$(mktemp -d)"
python3 tests/fake_server.py --port "$PORT" >"$TMP/server.log" 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null || true' EXIT
sleep 1
cat >"$TMP/models.yaml" <<EOF
models:
  fake-good: {base_url: "http://127.0.0.1:$PORT/v1", model: fake-good, context: 8192, price_in_per_mtok: 1.0, price_out_per_mtok: 2.0, notes: {quant: none, hardware: fake server}}
  fake-bad: {base_url: "http://127.0.0.1:$PORT/v1", model: fake-bad, context: 8192}
EOF
python3 -I ./llmbench selftest
python3 -I ./llmbench run --models "$TMP/models.yaml" --suite all --repeats 2 --results "$TMP/results"
python3 -I ./llmbench report --results "$TMP/results"
echo "smoke ok; results in $TMP/results"
