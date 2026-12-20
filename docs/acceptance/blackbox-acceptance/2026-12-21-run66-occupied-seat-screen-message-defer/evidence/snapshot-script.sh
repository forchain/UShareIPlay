#!/usr/bin/env bash
set -u
REPO=/home/tony/github.com/forchain/UShareIPlay
LOGS=/home/tony/github.com/forchain/logs
MAINLOG=$LOGS/UShareIPlay.log
CHATLOG=$LOGS/chat.log
cd "$REPO" || exit 1

echo "=== TS ==="
date '+%Y-%m-%d %H:%M:%S %Z'
echo "=== HEAD ==="
git rev-parse HEAD
git rev-parse --abbrev-ref HEAD
git log --oneline -1
git tag --points-at HEAD
echo "-- origin/main ref --"
git rev-parse origin/main 2>&1
echo "=== GIT STATUS ==="
git status --short
echo "=== WORKTREE ==="
git worktree list
echo "=== PROCESSES ==="
ps -eo pid,lstart,cmd | grep -E 'appium\.sh|/usr/local/bin/appium|run\.sh|ushareiplay|uiautomator2' | grep -v grep
echo "=== APPIUM STATUS ==="
curl -sS -m 10 -w '\nHTTP_CODE=%{http_code}\n' http://127.0.0.1:4723/status
echo "=== ADB DEVICES ==="
adb devices -l
echo "=== MAIN LOG STAT ==="
wc -l "$MAINLOG"
stat -c '%s %y' "$MAINLOG"
echo "=== CHAT LOG STAT ==="
wc -l "$CHATLOG"
stat -c '%s %y' "$CHATLOG"
echo "=== MAIN LOG ANALYSIS ==="
python3 - "$MAINLOG" <<'PY'
import re,sys,collections
p=sys.argv[1]
lvl=collections.Counter(); tb=0; we=[]; trig=[]
markers={
 'Application stopped':0,'logger 设置完成':0,'toggle_paused':0,'paused by !stop':0,
 'Timer manager started':0,'Timer manager stopped':0,'_on_driver_reinit':0,
 '初始化 Appium Remote Driver 失败':0,'Failed to write observability event':0,
 'wall-clock budget':0,'bounded_connection':0,'observability-writer':0,
}
sigs=[
 'driver.request_timeout','driver.reinit','recovery.reinitialized','recovery.failed','recovery.retry_failed','recovery.no_retry',
 'cannot find input box entry after one retry, message not sent',
 'cannot find input box entry, might be in loading/chat screen',
 'input_box_entry:cn.soulapp.android:id/tvChat not found',
 'avatar_card','Playback started','Playback failed','Playback rejected','send_playing_message',
 'Online users count mismatch','room_name_in_dialog','try_click_element','click_element_at','Failed to find greet button',
 'No occupant for seat','close_profile_card','_toggle','Entered message','Own message skipped',
]
sigc={s:0 for s in sigs}
n=0
for line in open(p,errors='replace'):
    n+=1
    m=re.search(r'\[([DIWEC])\]',line)
    if m:
        lvl[m.group(1)]+=1
        if m.group(1) in ('W','E'): we.append(line.rstrip())
    else:
        lvl['NONE']+=1
    if 'Traceback' in line: tb+=1
    for k in markers:
        if k in line: markers[k]+=1
    for s in sigs:
        if s in line: sigc[s]+=1
    if 'Triggering timer' in line: trig.append(line.rstrip())
print('n',n,'levels',dict(lvl),'Traceback',tb)
print('markers',markers)
print('signatures',sigc)
print('WE_LINES',len(we))
for l in we[:80]: print('  ',l[:300])
print('TRIGGERING_TIMER',len(trig))
for l in trig[:40]: print('  ',l[:300])
PY
echo "=== LOCKS ==="
python3 - "$MAINLOG" <<'PY'
import sys,re
held=0; acq=0; rel=0; over=0; under=0; cbf_a=0; cbf_r=0; lock_we=0; lock_c=0; tb_in_lock=0
for line in open(sys.argv[1],errors='replace'):
    if '[ui_lock] acquired' in line:
        acq+=1
        if 'acquired: chat_backfill' in line: cbf_a+=1
        held+=1
        if held>1: over+=1
    elif '[ui_lock] released' in line:
        rel+=1
        if 'released: chat_backfill' in line: cbf_r+=1
        if held==0: under+=1
        else: held-=1
    m=re.search(r'\[([WEC])\]',line)
    if m and held>0:
        if m.group(1) in ('W','E'): lock_we+=1
        else: lock_c+=1
        if 'Traceback' in line: tb_in_lock+=1
print(f'ui_lock_acq={acq} ui_lock_rel={rel} end_held={held} over={over} under={under} chat_backfill_acq={cbf_a} chat_backfill_rel={cbf_r} LOCK_WE={lock_we} LOCK_C={lock_c} TB_IN_LOCK={tb_in_lock}')
PY
echo "=== LATEST ARTIFACTS ==="
P=$(ls -1d artifacts/2026* 2>/dev/null | sort | tail -1)
echo "LATEST=$P"
echo "=== STATUS JSON ==="
python3 - "$P/status.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(json.dumps(d,ensure_ascii=False,sort_keys=True))
PY
echo "=== ROOM STATE ==="
stat -c '%s %y' data/room_state.json
sha256sum data/room_state.json
cat data/room_state.json; echo
echo "=== CONFIG ==="
stat -c '%s %y' config.local.yaml
grep -n 'http_timeout' config.yaml config.local.yaml 2>/dev/null | head -5
echo "=== EVENTS ANALYSIS ==="
python3 - "$P/events.jsonl" <<'PY'
import json,sys,collections
from datetime import datetime
fn=sys.argv[1]
tot=0; lvls=collections.Counter(); evs=collections.Counter()
ready=[]; snap_anchors=collections.Counter()
we_events=[]; cmd_results=[]; screen=[]; timer_evs=[]
for line in open(fn,errors='replace'):
    line=line.strip()
    if not line: continue
    try: d=json.loads(line)
    except Exception: continue
    tot+=1
    lv=d.get('level'); ev=d.get('event'); ts=d.get('ts')
    lvls[lv]+=1
    evs[ev]+=1
    if lv!='INFO': we_events.append((ts,lv,ev,json.dumps(d.get('ctx',{}),ensure_ascii=False)[:200]))
    if ev=='state.ready': ready.append(ts)
    if ev=='state.snapshot':
        a=d.get('ctx',{}).get('anchors')
        snap_anchors[tuple(sorted(a)) if isinstance(a,list) else ('NO_ANCHORS_FIELD',)]+=1
    if ev=='command.result': cmd_results.append(d)
    if ev=='message.dispatch.screen': screen.append(d)
    if ev.startswith('command.') and 'timer' in json.dumps(d.get('ctx',{}),ensure_ascii=False).lower():
        timer_evs.append((ts,ev,json.dumps(d.get('ctx',{}),ensure_ascii=False)[:260]))
print('total',tot,'levels',dict(lvls))
key_events=['app.start','driver.init.start','driver.init.ok','driver.request_timeout','driver.reinit.start','driver.reinit.ok','driver.reinit.error',
 'recovery.reinitialized','recovery.failed','recovery.retry','recovery.retry_failed','recovery.no_retry',
 'state.ready','state.snapshot','command.received','command.dispatch','command.result','command.retry',
 'queue.enqueue','queue.drain.start','queue.drain.end','message.dispatch.screen','message.dispatch.suppressed',
 'automation.post_party_create.signal','automation.post_party_create.fired']
for k in key_events: print('ev',k,'=',evs.get(k,0))
print('nonINFO_events',len(we_events))
for x in we_events[:30]: print('  ',x)
gaps=[]
if len(ready)>=2:
    ts=[datetime.fromisoformat(x) for x in ready]
    for a,b in zip(ts,ts[1:]): gaps.append((b-a).total_seconds())
print('state.ready n',len(ready),'first',ready[0] if ready else None,'last',ready[-1] if ready else None)
if gaps:
    print('ready gap max',max(gaps),'>30',sum(1 for g in gaps if g>30),'>90',sum(1 for g in gaps if g>90),'>300',sum(1 for g in gaps if g>300))
    for i,g in enumerate(gaps):
        if g>90: print('  BIGGAP',ready[i],ready[i+1],g)
print('snapshot anchors',dict(snap_anchors))
print('cmd_results',len(cmd_results))
ok=0; fail=0
for d in cmd_results:
    s=d.get('ctx',{}).get('success')
    if s is True: ok+=1
    elif s is False: fail+=1
print('cmd_result ok',ok,'fail',fail)
for d in cmd_results[-12:]:
    ctx=d.get('ctx',{})
    print('  cmdres',d.get('ts'),'prefix='+str(ctx.get('prefix')),'success='+str(ctx.get('success')),'response='+str(ctx.get('response'))[:60],'error='+str(ctx.get('error'))[:60])
print('timer_command_events',len(timer_evs))
for x in timer_evs[-10:]: print('  TIMEREV',x)
print('screen total',len(screen),'sent_true',sum(1 for d in screen if d.get('ctx',{}).get('sent') is True),'sent_false',sum(1 for d in screen if d.get('ctx',{}).get('sent') is False))
for d in screen:
    if d.get('ctx',{}).get('sent') is False:
        print('  SCREEN_FALSE',d.get('ts'),json.dumps(d.get('ctx',{}),ensure_ascii=False)[:220])
PY
echo "=== SNAP_END ==="
date '+%Y-%m-%d %H:%M:%S %Z'
