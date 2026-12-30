# Referee round 2: blind, adversarial

You are an independent referee with only this repository (the current directory). A previous referee's
round-1 report is in referee/R1_REPORT.md, and the authors' response is in referee/R1_RESPONSE.md.
Do not trust either; check.

1. Reproduce: `./fetch_data.sh`, then `PY=<python with numpy scipy pandas openpyxl pytest> ./run_all.sh`
   (make a venv if needed). Confirm that every number in REPORT.md is produced by a file the run writes
   (results/*.json, results/*.csv, results/r1_*.txt). results/held/ names facilities: never quote facility or
   company names; use plume IDs.
2. For each R1 finding (F1, M1–M6, m1–m12, PRIOR_ART items), say whether it is resolved, partly resolved or
   not resolved, with evidence.
3. Look for new problems introduced by the revision, and for anything round 1 missed: code vs FREEZE.md and
   FREEZE_AMENDMENTS.md, overclaiming, wording that implies wrongdoing, undisclosed post-hoc changes.
4. Write referee/R2_REPORT.md. Classify findings FATAL / MAJOR / MINOR and end with one line:
   `VERDICT: PASS` (no FATAL) or `VERDICT: FAIL`.
Do not access the network except for fetch_data.sh. Do not contact anyone, post anything, or sign in anywhere.
