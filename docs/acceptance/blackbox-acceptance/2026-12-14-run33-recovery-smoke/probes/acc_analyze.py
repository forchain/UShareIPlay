import os, re
from collections import Counter

LOG = os.environ.get("LOG", "/home/tony/github.com/forchain/logs/UShareIPlay.log")
PAT = re.compile(r'^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\]')

recs = []
with open(LOG, encoding='utf-8', errors='replace') as f:
    for line in f:
        m = PAT.match(line)
        if m:
            recs.append((m.group(1), m.group(2), line.rstrip('\n')))


def level_counts(rs):
    c = Counter(l for _, l, _ in rs)
    tb = sum(1 for _, _, ln in rs if 'Traceback (most recent call last)' in ln)
    return c, tb


c, tb = level_counts(recs)
print("TOTAL_RECS=%d D=%d I=%d W=%d E=%d C=%d TB=%d" % (
    len(recs), c.get('D', 0), c.get('I', 0), c.get('W', 0), c.get('E', 0), c.get('C', 0), tb))

CUT = "12-14 10:10:04"
rec = [r for r in recs if r[0] >= CUT]
c2, tb2 = level_counts(rec)
print("RECOVERY(cut=%s) n=%d D=%d I=%d W=%d E=%d C=%d TB=%d" % (
    CUT, len(rec), c2.get('D', 0), c2.get('I', 0), c2.get('W', 0), c2.get('E', 0), c2.get('C', 0), tb2))
print("RECOVERY_FIRST=%s" % (rec[0][0] if rec else '-'))
print("RECOVERY_LAST=%s" % (rec[-1][0] if rec else '-'))


def hits(rs, patstr, iregex=False):
    rx = re.compile(patstr, re.I if iregex else 0)
    return [r for r in rs if rx.search(r[2])]


CHECKS = [
    ('APPLICATION_STOPPED_OR_PAUSED', 'Application stopped|paused by !stop|toggle_paused'),
    ('RETRYING_1_1', r"retrying \(1/1\)"),
    ('PLAYBACK_REJECTED_GUARD', "Playback rejected by song protection"),
    ('PLAYBACK_STARTED', "Playback started"),
    ('SEND_PLAYING_MESSAGE', "send_playing_message"),
    ('EXECUTE_COMMAND_MESSAGES', "execute_command_messages"),
    ('COMMANDS_PROCESSED', "commands processed"),
    ('SEAT_OR_ROOM_FLOW', "_handle_occupied_seat|check_seats_on_entry|ensure_synced|rescan|Rescan|User entered|User returned|User left|update_online_users"),
    ('AGENT_SPOOL', "agent_spool"),
    ('SILENT_SUPPRESS', "Silent command suppressed"),
]
for label, p in CHECKS:
    h = hits(rec, p)
    print("PAT %s count=%d" % (label, len(h)))
    for x in h[:8]:
        print("   %s [%s] %s" % (x[0], x[1], x[2][:170]))

print("ALLFILE_RETRYING=%d" % len(hits(recs, r"retrying \(1/1\)")))
print("ALLFILE_REJECTED_GUARD=%d" % len(hits(recs, "Playback rejected by song protection")))
print("RECOVERY_HEAD_BEGIN")
for r in rec[:6]:
    print(r[0] + " [" + r[1] + "] " + r[2][:200])
print("RECOVERY_HEAD_END")
print("RECOVERY_TAIL_BEGIN")
for r in rec[-6:]:
    print(r[0] + " [" + r[1] + "] " + r[2][:200])
print("RECOVERY_TAIL_END")
