#!/bin/bash
# run33 recovery-smoke snapshot probe (executed read-only on remote w1:p9)
set -u
TAG="${1:-SNAP}"
REPO=/home/tony/github.com/forchain/UShareIPlay
LOGDIR=/home/tony/github.com/forchain/logs
LOG="$LOGDIR/UShareIPlay.log"
CHAT="$LOGDIR/chat.log"
cd "$REPO" || exit 1
echo "=== ACCEPTANCE SNAPSHOT $TAG ==="
date '+%Y-%m-%d %H:%M:%S %Z'
echo "EPOCH=$(date +%s)"
echo "MACHINE=$(hostname)  USER=$(whoami)"
echo "UPTIME=$(uptime -p 2>/dev/null || uptime)"
echo "HEAD=$(git rev-parse HEAD) | $(git log -1 --pretty=%s)"
echo "GS_BEGIN"; git status --short; echo "GS_END"
echo "PROCS_BEGIN"
ps -eo pid,lstart,etime,cmd | grep -E 'bash \./run\.sh|uv run ushareiplay|bin/ushareiplay' | grep -v grep
echo "PROCS_END"
echo "APPIUM_PROC_BEGIN"
ps -eo pid,lstart,etime,cmd | grep -E 'appium\.sh|node .*appium' | grep -v grep
echo "APPIUM_PROC_END"
APPC=$(curl -s -o /tmp/acc_appium_status_$TAG.json -w '%{http_code}' --max-time 10 http://127.0.0.1:4723/status)
echo "APPC=$APPC"
echo "APPIUM_BODY_BEGIN"; cat /tmp/acc_appium_status_$TAG.json 2>/dev/null; echo; echo "APPIUM_BODY_END"
echo "ADB_BEGIN"; adb devices; echo "ADB_END"
echo "ADB_PROBE_BEGIN"
for s in emulator-5554 goldens-galaxy-note9.tail70818.ts.net:5555; do
  out=$(timeout 20 adb -s "$s" shell getprop ro.build.version.release 2>&1); rc=$?
  echo "SERIAL=$s RC=$rc REL=$(printf '%s' "$out" | tr -d '\r ')"
done
echo "ADB_PROBE_END"
echo "PORT4723_BEGIN"; (ss -ltn 2>/dev/null | grep ':4723' || echo 'no-listener-4723'); echo "PORT4723_END"
echo "LOGSTAT_BEGIN"
stat -c 'mtime=%y size=%s file=%n' "$LOG"
echo "NOW_EPOCH=$(date +%s) MTIME_EPOCH=$(stat -c %Y "$LOG") LOG_AGE_SEC=$(( $(date +%s) - $(stat -c %Y "$LOG") ))"
echo "LOGSTAT_END"
echo "CHATSTAT_BEGIN"
stat -c 'mtime=%y size=%s file=%n' "$CHAT"
echo "CHAT_NOW_EPOCH=$(date +%s) CHAT_MTIME_EPOCH=$(stat -c %Y "$CHAT") CHAT_AGE_SEC=$(( $(date +%s) - $(stat -c %Y "$CHAT") ))"
echo "CHAT_TAIL_BEGIN"; tail -n 5 "$CHAT"; echo "CHAT_TAIL_END"
echo "CHATSTAT_END"
echo "FIXCODE_BEGIN"
grep -rn 'rejected": True' src 2>/dev/null | head
grep -rn 'not result.get("rejected")' src 2>/dev/null | head
echo "FIXCODE_END"
echo "LOGFILE_HEADS_BEGIN"
ls -la --time-style=long-iso "$LOGDIR"/UShareIPlay*.log 2>/dev/null | tail -n 6
echo "LOGFILE_HEADS_END"
echo "=== ANALYSIS ==="
LOG="$LOG" python3 /tmp/acc_analyze.py
echo "=== SNAPSHOT $TAG END ==="
