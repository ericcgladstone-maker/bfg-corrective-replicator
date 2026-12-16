#!/bin/zsh
# Launches the pre-specified revision experiments. a1 uses 8 workers; a3, a2, a4 run sequentially with 4.
cd "$(dirname "$0")"
LOG=../logs
python3 run_revision.py --exp a1 --workers 8 > $LOG/a1.log 2>&1 &
( python3 run_revision.py --exp a3 --workers 4 > $LOG/a3.log 2>&1 ;
  python3 run_revision.py --exp a2 --workers 4 > $LOG/a2.log 2>&1 ;
  python3 run_revision.py --exp a4 --workers 4 > $LOG/a4.log 2>&1 ) &
wait
echo ALL_DONE > $LOG/all_done.flag
