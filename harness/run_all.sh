#!/bin/sh
# Runs every suite for the agent and the baseline. About 35 minutes on an M1 Air (MPS).
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
for args in "--suite track" "--suite extended" "--suite track --agent baseline" "--suite extended --agent baseline"; do
  echo "== $args"
  $PY -m harness.run $args
done
$PY -m harness.report
