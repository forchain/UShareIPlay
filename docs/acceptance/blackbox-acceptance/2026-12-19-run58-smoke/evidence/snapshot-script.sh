#!/bin/bash
# run58-accept read-only post/current-build acceptance snapshot (no mutations)
REPO=/home/tony/github.com/forchain/UShareIPlay
LOGS=/home/tony/github.com/forchain/logs
echo "=== TS ==="
date '+REMOTE %Y-%m-%d %H:%M:%S %Z'
echo "=== HEAD ==="
cd "$REPO" || exit 1
git rev-parse HEAD
git branch --show-current
git log --oneline -1
git rev-parse origin/main
git status --short
echo "=== WORKTREES ==="
git worktree list
echo "=== PROCESSES ==="
ps -eo pid,lstart,etime,cmd | grep -E '[a]ppium\.sh|[n]ode .*appium|bash \./run\.sh|uv run ushareiplay|[.]venv/bin/ushareiplay' | grep -v 'grep'
echo "=== APPIUM STATUS ==="
curl -sS -m 10 -w '\nHTTP_CODE=%{http_code}\n' http://127.0.0.1:4723/status
echo "=== ADB DEVICES ==="
adb devices -l
echo "=== LOG FILES (recent) ==="
cd "$LOGS" || exit 1
ls -lt --time-style=long-iso | head -20
echo "=== ROOM STATE ==="
cat "$REPO/data/room_state.json"; echo
stat -c 'size=%s mtime=%y' "$REPO/data/room_state.json"
sha256sum "$REPO/data/room_state.json"
echo "=== CONFIG LOCAL (only selected keys) ==="
grep -n 'default_party_id\|party_restart_minutes\|http_timeout' "$REPO/config.local.yaml" | head -10
echo "=== MAIN LOG WC ==="
wc -l -c UShareIPlay.log
stat -c 'size=%s mtime=%y' UShareIPlay.log
echo "=== CHAT LOG WC ==="
wc -l -c chat.log
stat -c 'size=%s mtime=%y' chat.log
echo "=== COUNTS (main log, whole file) ==="
TOT=$(grep -cE '^[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} \[[DIWEC]\]' UShareIPlay.log)
D=$(grep -cE '^[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} \[D\]' UShareIPlay.log)
I=$(grep -cE '^[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} \[I\]' UShareIPlay.log)
W=$(grep -cE '^[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} \[W\]' UShareIPlay.log)
E=$(grep -cE '^[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} \[E\]' UShareIPlay.log)
C=$(grep -cE '^[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} \[C\]' UShareIPlay.log)
TB=$(grep -c 'Traceback' UShareIPlay.log)
STOPPED=$(grep -c 'Application stopped' UShareIPlay.log)
PAUSED=$(grep -c 'toggle_paused' UShareIPlay.log)
echo "TOTAL=$TOT W=$W E=$E C=$C D=$D I=$I TB=$TB STOPPED=$STOPPED PAUSED=$PAUSED"
echo "=== STARTUP MARKERS (first 20) ==="
grep -nE 'logger 设置完成|Loaded [0-9]+ timers|Timer manager (started|stopped|paused|resumed)|Room ID updated|Room verified at startup' UShareIPlay.log | head -20
echo "=== REINIT/TIMEOUT MARKERS ==="
grep -nE 'Driver reinitialized|reinit|driver\.request_timeout|request_timeout' UShareIPlay.log | tail -20
echo "=== TIMER TRIGGERS ==="
grep -n 'Triggering timer' UShareIPlay.log | tail -12
echo "=== MAIN LOG TAIL ==="
tail -25 UShareIPlay.log
echo "=== EVENTS ==="
cd "$REPO" || exit 1
LATEST=$(ls -1dt artifacts/2026*/ 2>/dev/null | head -1)
echo "DIR=$LATEST"
ls -la "$LATEST" | tail -6
echo "-- events tail --"
tail -4 "$LATEST/events.jsonl" | cut -c1-400
echo "-- events driver/recovery recent --"
grep -nE '"event": "(driver\.reinit|recovery\.)' "$LATEST/events.jsonl" | tail -24 | cut -c1-400
echo "-- events counts --"
echo "reinit.start=$(grep -c '"event": "driver.reinit.start"' "$LATEST/events.jsonl") reinit.ok=$(grep -c '"event": "driver.reinit.ok"' "$LATEST/events.jsonl") reinit.error=$(grep -c '"event": "driver.reinit.error"' "$LATEST/events.jsonl") request_timeout=$(grep -c '"event": "driver.request_timeout"' "$LATEST/events.jsonl") recovery.failed=$(grep -c '"event": "recovery.failed"' "$LATEST/events.jsonl") recovery.retry_failed=$(grep -c '"event": "recovery.retry_failed"' "$LATEST/events.jsonl") state.ready=$(grep -c '"event": "state.ready"' "$LATEST/events.jsonl") command.result=$(grep -c '"event": "command.result"' "$LATEST/events.jsonl")"
echo "-- events state.ready tail --"
grep '"event": "state.ready"' "$LATEST/events.jsonl" | tail -3 | cut -c1-300
echo "-- status.json --"
ls -l "$LATEST/status.json"
cat "$LATEST/status.json"; echo
echo "=== SNAP DONE ==="
