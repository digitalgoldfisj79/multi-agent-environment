#!/bin/bash
# Waits for the main detail pass and the TEI screening pass, then runs the remaining steps.
set -e
cd "$(dirname "$0")/.."
until [ $(grep -c "details: DONE" data/logs/step03_main.out 2>/dev/null || echo 0) -ge 1 ] && \
      [ $(grep -c "details: DONE" data/logs/step03_screen.out 2>/dev/null || echo 0) -ge 1 ]; do sleep 20; done
python3 -I scripts/02_select_targets.py envelope
python3 -I scripts/03_harvest_details.py --workers 4 --batch 40 --targets data/out/target_ids.json
python3 -I scripts/04_extract.py
python3 -I scripts/05_search_pigmentation.py
python3 -I scripts/05b_classify_hits.py
python3 -I scripts/05c_visual_inspection_frame.py
python3 -I scripts/06_coverage_and_package.py --resweep --coverage
echo CHAIN_DONE
