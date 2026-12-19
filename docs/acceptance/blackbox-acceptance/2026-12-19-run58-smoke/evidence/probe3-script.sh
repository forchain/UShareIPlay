#!/bin/bash
# run58-accept read-only probe 3: context of post-recreate W cluster (topic/room_info/stale/sweep)
LOGS=/home/tony/github.com/forchain/logs
cd "$LOGS" || exit 1
echo "=== TS ==="
date '+REMOTE %Y-%m-%d %H:%M:%S %Z'
echo "=== 10:18:20-10:19:10 (I/W/E/C only) ==="
awk '$2 >= "10:18:20" && $2 <= "10:19:10"' UShareIPlay.log | grep -vE '\[D\]' | head -80
echo "=== 10:19:50-10:21:10 (I/W/E/C only) ==="
awk '$2 >= "10:19:50" && $2 <= "10:21:10"' UShareIPlay.log | grep -vE '\[D\]' | head -80
echo "=== LINES CONTAINING topic/title/message_content near 10:18:20-10:19:00 (all levels, first 60) ==="
awk '$2 >= "10:18:20" && $2 <= "10:19:00"' UShareIPlay.log | grep -E 'topic|title|set_topic|set_title|room_info|message_content|sweep' | head -60
echo "=== PROBE3 DONE ==="
