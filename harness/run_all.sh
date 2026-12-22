#!/bin/sh
# Runs every suite, repeats, ablations and the baseline, then rebuilds RESULTS.md.
# About 2.5 hours on an M1 Air (MPS). Each line can also be run on its own.
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
$PY -m harness.run --suite track
$PY -m harness.run --suite track --tag rep2
$PY -m harness.run --suite track --tag rep3
$PY -m harness.run --suite extended
$PY -m harness.run --suite unseen
$PY -m harness.run --suite trap
$PY -m harness.run --suite icons
$PY -m harness.run --suite extended --variant no_read
$PY -m harness.run --suite extended --variant som
$PY -m harness.run --suite extended --variant ocr     # needs the tesseract binary
$PY -m harness.run --suite icons --variant ocr
$PY -m harness.run --suite track --agent baseline
$PY -m harness.run --suite extended --agent baseline
$PY -m harness.run --suite track --only original --tag video --video   # browser recording for the demo
$PY -m harness.report
