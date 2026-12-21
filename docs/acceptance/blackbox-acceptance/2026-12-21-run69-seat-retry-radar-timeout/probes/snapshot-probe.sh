#!/usr/bin/env bash
# run69 acceptance read-only snapshot probe (independent)
# usage: bash /tmp/run69_accept_snap.sh <snap-number>
set -u
SNAP="${1:-1}"
OUT="/tmp/run69_accept_snap${SNAP}.out"
REPO=/home/tony/github.com/forchain/UShareIPlay
LOGS=/home/tony/github.com/forchain/logs
MAINLOG="$LOGS/UShareIPlay.log"
CHATLOG="$LOGS/chat.log"
RUN_DIR="artifacts/20261221-111917-9aa6eb25"   # explicit: current edc4b62 run dir (no glob)
cd "$REPO" || exit 1

{
echo "=== TS ==="
date '+%Y-%m-%d %H:%M:%S %Z'
echo "=== BUILD ==="
git rev-parse HEAD
git rev-parse --abbrev-ref HEAD
git log --oneline -1
git tag --points-at HEAD
echo "origin/main_ref=$(git rev-parse origin/main 2>&1)"
echo "=== GIT STATUS ==="
git status --short
echo "=== WORKTREES ==="
git worktree list
echo "=== PROCESSES ==="
ps -eo pid,lstart,cmd | grep -E 'appium\.sh|/usr/local/bin/appium|run\.sh|ushareiplay|uiautomator2|logcat -v threadtime' | grep -v grep
echo "=== APPIUM STATUS ==="
curl -sS -m 10 -w '\nHTTP_CODE=%{http_code}\n' http://127.0.0.1:4723/status
echo "=== ADB DEVICES ==="
adb devices -l
echo "=== ADB PROBES ==="
for s in $(adb devices | awk 'NR>1 && $2=="device"{print $1}'); do
  t0=$(date +%s%3N)
  adb -s "$s" shell echo ok >/tmp/run69_accept_adb.$$ 2>&1
  rc=$?
  t1=$(date +%s%3N)
  echo "PROBE $s rc=$rc ms=$((t1-t0)) out=$(cat /tmp/run69_accept_adb.$$ | tr -d '\r\n')"
done
rm -f /tmp/run69_accept_adb.$$
echo "=== MAIN LOG ==="
wc -l "$MAINLOG"
stat -c 'size=%s mtime=%y' "$MAINLOG"
echo "first: $(head -1 "$MAINLOG" | cut -c1-160)"
echo "last:  $(tail -1 "$MAINLOG" | cut -c1-200)"
python3 - "$MAINLOG" <<'PY'
import re,sys,collections
p=sys.argv[1]
lvl=collections.Counter(); tb=0; we=[]; trig=[]
markers={
 'Application stopped':0,'logger 设置完成':0,'toggle_paused':0,'paused by !stop':0,
 'Timer manager started':0,'Timer manager stopped':0,'Loaded 33 timers':0,
 '_on_driver_reinit':0,'_console_input':0,'初始化 Appium Remote Driver 失败':0,
 'Failed to write observability event':0,'wall-clock budget':0,'bounded_connection':0,'observability-writer':0,
 'Triggering timer':0,'Playback started':0,'Playback failed':0,'Playback rejected':0,'send_playing_message':0,
 '未找到座位面板按钮':0,'room_name_in_dialog':0,'expand_rescan_and_collapse':0,
 '_read_first_track':0,'_handle_occupied_seat':0,'No occupant for seat':0,'close_button_1':0,
 'Cannot seat':0,'cannot find input box entry after one retry, message not sent':0,
 'cannot find input box entry, might be in loading/chat screen':0,
 'input_box_entry:cn.soulapp.android:id/tvChat not found within 10 seconds':0,
 # run68 fix signatures (old cascade should be 0; new markers expected on deployed edc4b62)
 'online_users_close':0,'close_profile_card':0,'_toggle':0,'react_to_page':0,
 '座位面板展开失败':0,'你已经是管理员了':0,'dismiss_profile_card':0,'profile_page_actions':0,
 'bottomOperationContainer':0,'资料页在屏但缺少底栏判据':0,'缺少按键处理器，无法退出资料页':0,
 '按返回退出资料页失败':0,'资料卡已收起':0,'在线用户抽屉已关闭':0,'Gift received':0,'Enqueued thank-you':0,
 'sender_nickname disappeared dynamically':0,'Expanded seat panel':0,
 # run69 fix signatures (must be 0 on undeployed old build)
 '退避后就地重找再读':0,'座位桌位节点持续被界面重绘':0,'radar_timeout_page_source.xml':0,
 'radio_radar_timeout':0,'evidence:':0,'Radar page did not become ready':0,
 'snapshot_desks':0,'Error accompanying user':0,'_radio_radar_collect':0,
 'expand_and_find_desk_snapshots':0,'_record_radar_timeout_evidence':0,
 'Failed to locate radar song or singer elements':0,
}
sigs=[
 'driver.request_timeout','NoneType','does not support item assignment','Error updating playback info cache',
 'Failed to get song info','Failed to get playback info','无法连接到 Appium 服务器','Appium 会话诊断','设备/ADB 链路',
 'avatar_card','cannot find input box entry after one retry, message not sent',
 'cannot find input box entry, might be in loading/chat screen',
 'input_box_entry:cn.soulapp.android:id/tvChat not found within 10 seconds',
 'attempt 1','driver.reinit',
]
sigc={s:0 for s in sigs}
with open(p,errors='replace') as f:
    for i,line in enumerate(f,1):
        line=line.rstrip('\n')
        m=re.search(r'\[([DIWEC])\]',line)
        if m:
            lvl[m.group(1)]+=1
            if m.group(1) in ('W','E'): we.append((i,line))
        else:
            lvl['NONE']+=1
        if 'Traceback' in line: tb+=1
        for k in markers:
            if k in line: markers[k]+=1
        for s in sigs:
            if s in line: sigc[s]+=1
        if 'Triggering timer' in line: trig.append((i,line))
print('levels',dict(lvl),'Traceback',tb)
print('markers',markers)
print('signatures',sigc)
print('WE_LINES',len(we))
for i,l in we: print(f'  WE line={i} {l[:260]}')
print('TRIGGERING_TIMER',len(trig))
for i,l in trig: print(f'  TRIG line={i} {l[:200]}')
PY
echo "=== 14:10 WINDOW (run68 P1 regression evidence) ==="
grep -n '2026-12-21 14:10:' "$MAINLOG" | head -100
echo "=== LOCKS ==="
python3 - "$MAINLOG" <<'PY'
import sys,re
held=0; acq=0; rel=0; over=0; under=0; cbf_a=0; cbf_r=0; lock_we=0; lock_c=0; tb_in_lock=0
with open(sys.argv[1],errors='replace') as f:
    for line in f:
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
echo "=== CHAT LOG ==="
wc -l "$CHATLOG"
stat -c 'size=%s mtime=%y' "$CHATLOG"
echo "=== ROOM STATE ==="
stat -c 'size=%s mtime=%y' data/room_state.json
sha256sum data/room_state.json
cat data/room_state.json; echo
echo "=== CONFIG ==="
grep -n 'http_timeout' config.yaml config.local.yaml 2>/dev/null | head -5
stat -c 'config.local.yaml size=%s mtime=%y' config.local.yaml 2>/dev/null
echo "=== RUN DIR ==="
echo "$RUN_DIR"
ls -la "$RUN_DIR/status.json" "$RUN_DIR/events.jsonl" 2>&1
echo "=== STATUS JSON ==="
python3 - "$RUN_DIR/status.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
def flat(o,p=''):
    out={}
    for k,v in o.items():
        key=f'{p}.{k}' if p else k
        if isinstance(v,dict): out.update(flat(v,key))
        else: out[key]=v
    return out
f=flat(d)
print('status_json=',json.dumps(d,ensure_ascii=False,sort_keys=True))
for k in ['ts','soul_ui_state','anchors','ui_lock','queue_size','party_id_current','party_id_target','foreground_app','qqmusic_ui_state','timers_running']:
    if k in f: print(f'{k}={f[k]!r}')
print('status_keys=',sorted(d.keys()))
PY
echo "=== EVENTS ANALYSIS ==="
python3 - "$RUN_DIR/events.jsonl" <<'PY'
import json,sys,collections
from datetime import datetime
fn=sys.argv[1]
tot=0; lvls=collections.Counter(); evs=collections.Counter()
ready=[]; snap_anchor=collections.Counter(); snap_other=0
we_events=[]; cmd_results=[]; screen=[]; recov=[]; timeouts=[]; artifacts=[]
raw_sigs={
 'NoneType':0,'does not support item assignment':0,'Error updating playback info cache':0,
 'Failed to get song info':0,'无法连接到 Appium 服务器':0,'Appium 会话诊断':0,
 'Cannot seat':0,'cannot find input box entry after one retry':0,
}
msg_lens=collections.Counter()
with open(fn,errors='replace') as f:
    for line in f:
        line=line.strip()
        if not line: continue
        for s in raw_sigs:
            if s in line: raw_sigs[s]+=1
        try: d=json.loads(line)
        except Exception: continue
        tot+=1
        lv=d.get('level'); ev=d.get('event'); ts=d.get('ts'); ctx=d.get('ctx') or {}
        lvls[lv]+=1; evs[ev]+=1
        if lv!='INFO': we_events.append((ts,lv,ev,json.dumps(ctx,ensure_ascii=False)[:200]))
        if ev=='state.ready': ready.append(ts)
        if ev=='state.snapshot':
            a=ctx.get('anchors')
            if isinstance(a,list): snap_anchor[tuple(sorted(a))]+=1
            else:
                snap_other+=1
                if snap_other<=1: print('SNAPSHOT_CTX_SAMPLE',json.dumps(ctx,ensure_ascii=False)[:300])
        if ev=='command.result':
            cmd_results.append((ts,ctx.get('prefix'),ctx.get('success'),str(ctx.get('response'))[:90],str(ctx.get('error'))[:60]))
        if ev=='message.dispatch.screen':
            screen.append((ts,ctx.get('sent'),ctx.get('message_len')))
            msg_lens[ctx.get('message_len')]+=1
        if ev in ('driver.reinit.start','driver.reinit.ok','driver.reinit.error','recovery.reinitialized','recovery.failed','recovery.retry','recovery.retry_failed','recovery.no_retry') or ev.startswith('driver.request_timeout'):
            recov.append((ts,lv,ev,json.dumps(ctx,ensure_ascii=False)[:300]))
        if ev.startswith('driver.request_timeout'):
            timeouts.append((ts,lv,json.dumps(ctx,ensure_ascii=False)[:300]))
        if ev in ('artifact.page_source','artifact.screenshot','agent.inject.received'):
            artifacts.append((ts,lv,ev,json.dumps(ctx,ensure_ascii=False)[:200]))
print('total',tot,'levels',dict(lvls))
key_events=['app.start','driver.init.start','driver.init.ok','driver.request_timeout',
 'driver.reinit.start','driver.reinit.ok','driver.reinit.error',
 'recovery.reinitialized','recovery.failed','recovery.retry','recovery.retry_failed','recovery.no_retry',
 'state.ready','state.snapshot','command.received','command.dispatch','command.result','command.retry',
 'queue.enqueue','queue.drain.start','queue.drain.end','message.dispatch.screen','message.dispatch.suppressed',
 'automation.post_party_create.signal','automation.post_party_create.fired',
 'artifact.page_source','artifact.screenshot','agent.inject.received']
for k in key_events: print('ev',k,'=',evs.get(k,0))
print('nonINFO=',len(we_events))
for x in we_events[:20]: print('  NONINFO',x)
print('recovery_events=',len(recov))
for x in recov: print('  RECOV',x)
print('request_timeout_events=',len(timeouts))
for x in timeouts: print('  TIMEOUT',x)
print('artifact_events=',len(artifacts))
for x in artifacts[:20]: print('  ARTIFACT',x)
print('raw_sig_hits=',raw_sigs)
if len(ready)>=2:
    ts=[datetime.fromisoformat(x) for x in ready]
    gaps=[( (b-a).total_seconds(), ready[i], ready[i+1]) for i,(a,b) in enumerate(zip(ts,ts[1:]))]
    maxg=max(g for g,_,_ in gaps)
    print('state.ready n=',len(ready),'first=',ready[0],'last=',ready[-1])
    print('ready_gap max=',maxg,'>30=',sum(1 for g,_,_ in gaps if g>30),'>90=',sum(1 for g,_,_ in gaps if g>90),'>300=',sum(1 for g,_,_ in gaps if g>300))
    big=sorted([x for x in gaps if x[0]>30],reverse=True)[:10]
    for g,a,b in big: print(f'  GAP {g:.1f}s {a}->{b}')
else:
    print('state.ready n=',len(ready))
print('snapshot_anchors=',{'+'.join(k) if k else 'EMPTY':v for k,v in snap_anchor.items()},'other=',snap_other)
print('command_results=',len(cmd_results),'ok=',sum(1 for x in cmd_results if x[2] is True),'fail=',sum(1 for x in cmd_results if x[2] is False))
for x in cmd_results: print('  CMD',x)
print('screen total=',len(screen),'sent_true=',sum(1 for x in screen if x[1] is True),'sent_false=',sum(1 for x in screen if x[1] is False))
for x in screen:
    if x[1] is False: print('  SCREEN_FALSE',x)
print('screen_msg_len_dist=',dict(msg_lens))
PY
echo "=== SNAP${SNAP}_END ==="
date '+%Y-%m-%d %H:%M:%S %Z'
} > "$OUT" 2>&1
touch "/tmp/run69_accept_snap${SNAP}.done"
