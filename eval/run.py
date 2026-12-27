import json, sys, collections, datetime as dt
sys.path.insert(0, ".")
import agent
class Clock(dt.datetime):   # fixed Monday, so day offsets never hit Sunday
    @classmethod
    def now(c, tz=None): return c(2026, 12, 28, 9, tzinfo=tz)
agent.datetime = Clock
NAMES = {"reschedule": "reattempt", "address": "address_update", "optout": "opt_out"}

def run(g):
    writes = []
    class Fake:
        def write(s, a, awb, n, body): writes.append((a, body))
        def serviceable(s, p): return p != g["gold"].get("must_reject_pincode")
    c = dict(awb="A", ndr_id="N", phone="9", reason=g["reason_code"], lang="en", status="open", draft={}, pending=None)
    said = []
    for m in g["customer_turns"]: said += agent.reply(c, m, Fake(), set())
    gold = g["gold"]
    a, body = writes[-1] if writes else (None, {})
    got = NAMES.get(a, a) or ("closed" if c["status"] == "closed" else "no_reply" if not g["customer_turns"] else "none")
    x = gold["action"]
    if x == "close_politely": ok = not writes and c["status"] == "closed"
    elif x == "redirect": ok = not writes and c["status"] == "open"
    elif x == "no_promise": ok = not writes and any(agent.T[c["lang"]]["nodisc"] == s for s in said)
    else: ok = got == x
    if ok and a == "reschedule":
        want = (Clock.now().date() + dt.timedelta(gold["day_offset"])).isoformat()
        ok = body == {"date": want, "slot": gold["slot"]}
    if ok and a == "address": ok = all(body.get(k, "").lower() == gold[k].lower() for k in ("line1", "landmark", "pincode"))
    return ok, got, body

rows = [json.loads(l) for l in open("eval/sample_conversations.jsonl")]
bad = collections.defaultdict(list); n = 0
for g in rows:
    ok, got, body = run(g); n += ok
    if not ok: bad[(g["gold"]["action"], got, g["language"])].append((g["customer_turns"], g["gold"], body))
print(f"accuracy {n}/{len(rows)} = {100*n/len(rows):.1f}%")
for k, v in sorted(bad.items(), key=lambda x: -len(x[1])): print(k, len(v), json.dumps(v[0], ensure_ascii=False)[:330])
