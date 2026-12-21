#!/usr/bin/env bash
set -u
LOGS=/home/tony/github.com/forchain/logs
MAINLOG="$LOGS/UShareIPlay.log"
OUT=/tmp/run67_smoke_ctx.out
{
echo "=== CONTEXT PROBE TS ==="
date '+%Y-%m-%d %H:%M:%S %Z'
python3 - "$MAINLOG" <<'PY'
import re,sys
lines=open(sys.argv[1],errors='replace').read().splitlines()
att=[]
for i,l in enumerate(lines,1):
    if 'attempt 1' in l: att.append((i,l))
print('attempt1_total',len(att),'non_send_message',sum(1 for _,l in att if 'send_message' not in l))
for i,l in att: print(f'  ATT {i} {l[:220]}')
welines=[]
for i,l in enumerate(lines,1):
    if re.search(r'\[([WE])\]',l): welines.append((i,l))
def ts(l):
    m=re.match(r'(\d\d-\d\d \d\d:\d\d:\d\d)',l)
    return m.group(1) if m else None
print('WE_total',len(welines))
for i,l in welines: print(f'  WE {i} {ts(l)} {l[:220]}')
for idx,l in welines:
    print(f'--- CONTEXT around line {idx} ({ts(l)}) ---')
    for j in range(max(1,idx-5), min(len(lines),idx+6)+1):
        print(f'  {j} {lines[j-1][:220]}')
PY
echo "=== CTX_END ==="
} > "$OUT" 2>&1
touch /tmp/run67_smoke_ctx.done
