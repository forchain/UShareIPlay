#!/bin/bash
# run58-accept read-only probe 2: full W/E list + end/recreate window + post 10:17:30 non-D log
LOGS=/home/tony/github.com/forchain/logs
cd "$LOGS" || exit 1
echo "=== TS ==="
date '+REMOTE %Y-%m-%d %H:%M:%S %Z'
echo "=== ALL W/E LINES IN ACTIVE MAIN LOG ==="
grep -nE '^[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} \[[WE]\]' UShareIPlay.log
echo "=== END/RECREATE WINDOW 10:15:20-10:16:00 (all levels) ==="
awk '$2 >= "10:15:20" && $2 <= "10:16:00"' UShareIPlay.log | head -120
echo "=== POST 10:17:30 NON-D/DEBUG LINES ==="
awk '$2 > "10:17:30"' UShareIPlay.log | grep -vE '\[D\]' | head -160
echo "=== LAST 40 LINES (all) ==="
tail -40 UShareIPlay.log
echo "=== PROBE2 DONE ==="
