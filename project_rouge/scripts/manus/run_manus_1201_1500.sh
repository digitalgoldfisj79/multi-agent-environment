#!/bin/bash
# Manus Online 1201-1500 extension (re-uses 1400-1450 raw files by hard-link)
set -e
cd "$(dirname "$0")"
export MANUS_LO=1201 MANUS_HI=1500
python3 -I 01_harvest_lists.py main deco le1450
python3 -I 02_select_targets.py initial
python3 -I 03_harvest_details.py --tei-only --workers 3 --batch 30 --targets ../../raw/manus_1201_1500/data/out/screen_ids.json --ckpt screen_tei.pkl
python3 -I 02_select_targets.py envelope
python3 -I 03_harvest_details.py --workers 4 --batch 40
python3 -I 04_extract.py
echo MANUS_CHAIN_DONE
