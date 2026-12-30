#!/bin/sh
# Rerun everything from data/ (after ./fetch_data.sh). Needs python3 with numpy scipy pandas openpyxl pytest.
set -e
PY=${PY:-python3}
$PY -m pytest -q tests
$PY -I src/run_all.py
$PY -I src/diagnostics.py > /dev/null
$PY -I src/candidates.py > /dev/null
$PY -I crosscheck/match_independent.py > /dev/null
$PY -I src/compare_crosscheck.py
$PY -I src/posthoc_r1.py > /dev/null
$PY -I referee/R1_scripts/n1_displacement_scale.py "$PWD" 1 > results/r1_n1_displacement_scale.txt
$PY -I referee/R1_scripts/n2_sector_stratified.py "$PWD" > results/r1_n2_sector_stratified.txt
$PY -I src/fig_summary.py
