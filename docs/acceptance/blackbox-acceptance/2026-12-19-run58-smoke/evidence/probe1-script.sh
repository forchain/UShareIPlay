#!/bin/bash
# run58-accept read-only probe: inspect new W/E after 10:14 and 10:16 transition
REPO=/home/tony/github.com/forchain/UShareIPlay
LOGS=/home/tony/github.com/forchain/logs
cd "$LOGS" || exit 1
echo "=== TS ==="
date '+REMOTE %Y-%m-%d %H:%M:%S %Z'
echo "=== W/E LINES (whole active main log, with line numbers) ==="
grep -nE '^[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} \[[WE]\]' UShareIPlay.log
echo "=== LINES AFTER 10:14:00 (selected: I/W/E/C + room/party/seat/gift/timer/command/event) ==="
awk '/^12-19 10:14:/,/^$/' UShareIPlay.log | head -5
awk '$2 >= "10:14:00" && $2 <= "10:17:30"' UShareIPlay.log | grep -vE '\[D\]' | head -120
echo "=== TRACEBACK CONTEXT if any ==="
grep -n 'Traceback' UShareIPlay.log | tail -5
echo "=== EVENTS around 10:14-10:17 (non state.* ) ==="
cd "$REPO" || exit 1
LATEST=$(ls -1dt artifacts/2026*/ | head -1)
echo "DIR=$LATEST"
python3 - "$LATEST/events.jsonl" <<'PY'
import sys, json
p = sys.argv[1]
lo = "2026-12-19T10:13:50"
hi = "2026-12-19T10:18:00"
cnt = {}
samples = []
for line in open(p, encoding='utf-8', errors='replace'):
    try:
        o = json.loads(line)
    except Exception:
        continue
    ts = o.get("ts", "")
    if lo <= ts <= hi:
        ev = o.get("event", "")
        cnt[ev] = cnt.get(ev, 0) + 1
        if not ev.startswith("state.") or ev in ("state.ready",):
            if len(samples) < 80 and ev not in ("state.ready", "state.snapshot"):
                samples.append(f"{ts} [{o.get('level')}] {ev} {json.dumps(o.get('ctx', {}), ensure_ascii=False)[:300]}")
print("EVENT COUNTS", lo, hi, cnt)
for s in samples:
    print(s)
PY
echo "=== status.json full ==="
cat "$LATEST/status.json"; echo
echo "=== PROBE1 DONE ==="
