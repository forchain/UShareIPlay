#!/usr/bin/env bash
# run71 #615 §6.2 destructive acceptance: controlled adb disconnect + watchdog timing.
# Authorized by issue #610 decision 5a. Always uses the exact configured serial.
# Never calls bare adb disconnect/kill-server/reconnect; never touches emulator-5554.
set -u
SERIAL="goldens-galaxy-note9.tail70818.ts.net:5555"
EMU="emulator-5554"
REPO="/home/tony/github.com/forchain/UShareIPlay"
OUT="/tmp/run71_accept_scenario.out"
cd "$REPO" || exit 1
: > "$OUT"
log() { echo "$(date '+%F %T.%3N %Z') $*" >> "$OUT"; }
NOW_EPOCH() { date +%s.%N; }
calc_delta() { awk -v a="$1" -v b="$2" 'BEGIN{printf "%.2f", b-a}'; }
phone_state() { echo "$1" | awk -v s="$SERIAL" '$1==s {print $2}'; }
emu_present() { echo "$1" | awk -v s="$EMU" '$1==s && $2!="" {f=1} END{exit !f}'; }
device_present() { echo "$1" | awk -v s="$SERIAL" '$1==s && $2=="device" {f=1} END{exit !f}'; }

log "SCENARIO_START epoch=$(NOW_EPOCH) host=$(hostname)"
CFG_LINE=$(sed -n '43p' config.local.yaml)
log "CONFIG_LOCAL_LINE43=$CFG_LINE"
BASE_ADB=$(timeout 10 adb devices -l 2>&1)
log "PRE_ADB_BEGIN"
echo "$BASE_ADB" >> "$OUT"
log "PRE_ADB_END"
if ! echo "$CFG_LINE" | grep -qF "$SERIAL"; then log "ABORT config line mismatch"; exit 2; fi
if ! emu_present "$BASE_ADB"; then log "ABORT emulator missing before test"; exit 2; fi
if ! device_present "$BASE_ADB"; then log "ABORT target phone not 'device' before test"; exit 2; fi
PHONE_COUNT=$(echo "$BASE_ADB" | awk -v e="$EMU" '$2=="device" && $1!=e {c++} END{print c+0}')
log "PRE_PHONE_TRANSPORT_COUNT=$PHONE_COUNT"
if [ "$PHONE_COUNT" -ne 1 ]; then log "ABORT phone transport count != 1"; exit 2; fi
T=$(NOW_EPOCH); EMU_PRE=$(timeout 10 adb -s "$EMU" shell echo ok 2>&1); RC=$?
log "EMU_PRE_PROBE rc=$RC out=$EMU_PRE ms=$(awk -v a="$T" -v b="$(NOW_EPOCH)" 'BEGIN{printf "%.0f",(b-a)*1000}')"

T0=$(date '+%F %T.%3N %Z'); EPOCH0=$(NOW_EPOCH)
log "T0=$T0 EPOCH0=$EPOCH0"
DISC=$(adb disconnect "$SERIAL" 2>&1); DISC_RC=$?
log "DISCONNECT_DONE rc=$DISC_RC out=$DISC at=$(date '+%F %T.%3N %Z') epoch=$(NOW_EPOCH)"
POST_DISC=$(timeout 10 adb devices -l 2>&1)
log "POST_DISC_ADB_BEGIN"
echo "$POST_DISC" >> "$OUT"
log "POST_DISC_ADB_END"

EMU_MISSING=0; EMU_PROBE_FAIL=0; EMU_PROBES=0
PREV_STATE="__unset__"
FOUND=0
for i in $(seq 1 200); do
  STEP_TS=$(date '+%F %T.%3N')
  ADB_OUT=$(timeout 5 adb devices -l 2>&1)
  if ! emu_present "$ADB_OUT"; then EMU_MISSING=$((EMU_MISSING+1)); log "EMU_MISSING i=$i at=$STEP_TS"; fi
  if [ $((i % 5)) -eq 1 ]; then
    EMU_PROBES=$((EMU_PROBES+1))
    if ! timeout 5 adb -s "$EMU" shell echo ok >/dev/null 2>&1; then
      EMU_PROBE_FAIL=$((EMU_PROBE_FAIL+1)); log "EMU_PROBE_FAIL i=$i at=$STEP_TS"
    fi
  fi
  ST_PHONE=$(phone_state "$ADB_OUT")
  if [ "$ST_PHONE" != "$PREV_STATE" ]; then
    log "PHONE_STATE_CHANGE i=$i state=${ST_PHONE:-absent} at=$STEP_TS"
    PREV_STATE="$ST_PHONE"
  fi
  if device_present "$ADB_OUT"; then
    ST=$(timeout 10 adb -s "$SERIAL" get-state 2>&1); RC_ST=$?
    PR=$(timeout 10 adb -s "$SERIAL" shell echo ok 2>&1); RC_PR=$?
    if [ "$RC_ST" -eq 0 ] && [ "$ST" = "device" ] && [ "$RC_PR" -eq 0 ]; then
      EPOCH1=$(NOW_EPOCH); T1=$(date '+%F %T.%3N %Z')
      DELTA=$(calc_delta "$EPOCH0" "$EPOCH1")
      log "T1=$T1 EPOCH1=$EPOCH1 DELTA_S=$DELTA GET_STATE=$ST PROBE_OUT=$PR PROBE_RC=$RC_PR"
      FOUND=1
      break
    else
      if [ $((i % 3)) -eq 1 ]; then
        log "APPEARED_NOT_READY i=$i state=$ST rc_state=$RC_ST probe_rc=$RC_PR at=$STEP_TS"
      fi
    fi
  fi
  sleep 1
done
log "POLL_FINISHED found=$FOUND emu_missing_count=$EMU_MISSING emu_probes=$EMU_PROBES emu_probe_fail=$EMU_PROBE_FAIL"
FINAL_ADB=$(timeout 10 adb devices -l 2>&1)
log "FINAL_ADB_BEGIN"
echo "$FINAL_ADB" >> "$OUT"
log "FINAL_ADB_END"
for S in "$EMU" "$SERIAL"; do
  T=$(NOW_EPOCH); O=$(timeout 10 adb -s "$S" shell echo ok 2>&1); RC=$?
  log "FINAL_PROBE[$S] rc=$RC out=$O ms=$(awk -v a="$T" -v b="$(NOW_EPOCH)" 'BEGIN{printf "%.0f",(b-a)*1000}')"
done
EPOCH_END=$(NOW_EPOCH)
if [ "$FOUND" -eq 1 ]; then
  log "SCENARIO_END status=RECOVERED total_s=$(calc_delta "$EPOCH0" "$EPOCH_END") epoch=$EPOCH_END"
else
  log "SCENARIO_END status=NO_RECOVERY_WITHIN_200S total_s=$(calc_delta "$EPOCH0" "$EPOCH_END") epoch=$EPOCH_END"
fi
