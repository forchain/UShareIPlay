#!/usr/bin/env bash
set -u
cd /home/tony/github.com/forchain/UShareIPlay || exit 1
echo "=== TS ==="
date '+%Y-%m-%d %H:%M:%S %Z'
echo "=== AVATAR_CARD CONTEXT (main log) ==="
grep -n 'avatar_card\|12:30:0' /home/tony/github.com/forchain/logs/UShareIPlay.log | sed -n '1,40p' | cut -c1-240
echo "=== TIMER STOP CONTEXT (main log lines with timer) ==="
grep -n 'Timer manager\|/timer stop\|command.*timer' /home/tony/github.com/forchain/logs/UShareIPlay.log | tail -15 | cut -c1-240
echo "=== RECENT MAIN LOG TAIL ==="
tail -n 6 /home/tony/github.com/forchain/logs/UShareIPlay.log | cut -c1-240
