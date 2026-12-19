#!/bin/bash
cd /home/tony/github.com/forchain/UShareIPlay || exit 1
echo "=== TS ==="; date '+%Y-%m-%d %H:%M:%S %Z'
echo "=== GIT ==="
git rev-parse HEAD
git branch --show-current
git log --oneline -1
git tag --points-at HEAD
git rev-parse origin/main 2>/dev/null
git status --short
git worktree list
echo "=== PROCESSES ==="
ps -eo pid,lstart,cmd | grep -E 'appium|run\.sh|ushareiplay|uiautomator2' | grep -v grep
echo "=== APPIUM ==="
curl -sS -m 10 -w '\nHTTP_CODE=%{http_code}\n' http://127.0.0.1:4723/status
echo "=== ADB ==="
adb devices -l
echo "=== MAINLOG ==="
wc -l -c ../logs/UShareIPlay.log
stat -c '%y' ../logs/UShareIPlay.log
echo "=== MAINLOG COUNTS ==="
awk 'BEGIN{w=0;e=0;d=0;i=0;c=0}
/^[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] \[W\]/{w++}
/^[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] \[E\]/{e++}
/^[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] \[D\]/{d++}
/^[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] \[I\]/{i++}
/^[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] \[C\]/{c++}
END{printf "W=%d E=%d D=%d I=%d C=%d\n",w,e,d,i,c}' ../logs/UShareIPlay.log
echo "=== MARKERS ==="
echo "Application_stopped=$(grep -c 'Application stopped' ../logs/UShareIPlay.log)"
echo "logger_init=$(grep -c 'logger 设置完成' ../logs/UShareIPlay.log)"
echo "Traceback=$(grep -c 'Traceback' ../logs/UShareIPlay.log)"
echo "Timer_started=$(grep -c 'Timer manager started' ../logs/UShareIPlay.log)"
echo "Timer_stopped=$(grep -c 'Timer manager stopped' ../logs/UShareIPlay.log)"
echo "paused_true=$(grep -c 'paused: True' ../logs/UShareIPlay.log)"
echo "=== UILOCK ==="
echo "acquired=$(grep -c '\[ui_lock\] acquired' ../logs/UShareIPlay.log)"
echo "released=$(grep -c '\[ui_lock\] released' ../logs/UShareIPlay.log)"
echo "=== WE_LINES ==="
grep -nE '^[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] \[[WE]\]' ../logs/UShareIPlay.log || echo NONE
echo "=== TIMERS ==="
grep -n 'Triggering timer' ../logs/UShareIPlay.log | tail -12 || echo NONE
echo "=== CHATLOG ==="
wc -l -c ../logs/chat.log
stat -c '%y' ../logs/chat.log
echo "=== ARTIFACTS ==="
ls -lt artifacts/ | head -5
LATEST=$(ls -dt artifacts/2* | head -1)
echo "LATEST=$LATEST"
ls -l "$LATEST"
echo "=== STATUS ==="
cat "$LATEST/status.json"
echo "=== EVENT STATS ==="
python3 - "$LATEST/events.jsonl" <<'PY'
import sys,json,collections
p=sys.argv[1]
ev=collections.Counter(); lvl=collections.Counter(); last_ts={}
cmd_ok=0; cmd_fail=0
snap_both=0; snap_missing_msg=0; snap_total=0
ready_last=None
min_ts=max_ts=None
with open(p,encoding='utf-8',errors='replace') as f:
    for line in f:
        line=line.strip()
        if not line: continue
        try: d=json.loads(line)
        except Exception: continue
        e=d.get('event','?'); ev[e]+=1; lvl[d.get('level','?')]+=1
        ts=d.get('ts',''); last_ts[e]=ts
        if ts:
            if min_ts is None: min_ts=ts
            max_ts=ts
        ctx=d.get('ctx') or {}
        if e=='state.ready': ready_last=ts
        if e=='command.result':
            if ctx.get('success') is True: cmd_ok+=1
            else: cmd_fail+=1
        if e=='state.snapshot':
            snap_total+=1
            anchors=ctx.get('anchors') or []
            if 'message_content' in anchors and 'input_box_entry' in anchors: snap_both+=1
            elif 'message_content' not in anchors: snap_missing_msg+=1
print("total_events",sum(ev.values()))
print("levels",dict(lvl))
print("first_ts",min_ts,"last_ts",max_ts)
for k in ['state.ready','state.snapshot','command.received','command.dispatch','command.result','command.retry','driver.reinit.start','driver.reinit.ok','driver.reinit.error','driver.request_timeout','recovery.reinitialized','recovery.failed','recovery.retry','recovery.no_retry','recovery.retry_failed','message.dispatch.screen','message.dispatch.suppressed','queue.enqueue','queue.drain.start','queue.drain.end','automation.post_party_create.fired','app.start','driver.init.start','driver.init.ok']:
    print(k,ev.get(k,0),"last_ts",last_ts.get(k,'-'))
print("command_result_ok",cmd_ok,"command_result_fail",cmd_fail)
print("state_snapshot_total",snap_total,"both_anchors",snap_both,"missing_message_content",snap_missing_msg)
print("ready_last",ready_last)
PY
echo "=== ROOMSTATE ==="
stat -c '%s %y' data/room_state.json
sha256sum data/room_state.json
cat data/room_state.json; echo
echo "=== TAIL ==="
tail -n 12 ../logs/UShareIPlay.log
echo "=== END ==="
