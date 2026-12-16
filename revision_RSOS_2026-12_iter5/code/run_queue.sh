#!/bin/zsh
# Iteration-2 queue (addendum 1). V0 gate first; stop if it fails.
cd "$(dirname "$0")"
L=../logs
python3 run_iter2.py --block V0 --workers 10 > $L/V0.log 2>&1
python3 validate_iter2.py > $L/V0_validate.out 2>&1
grep -q "'verdict': 'PASS'" $L/V0_validate.out || { echo "V0 FAILED" > $L/queue_status; exit 1; }
for b in A B D F E C2 C1; do
  echo "running $b $(date)" > $L/queue_status
  python3 run_iter2.py --block $b --workers 10 > $L/$b.log 2>&1
done
echo "ALL DONE $(date)" > $L/queue_status
