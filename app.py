import hashlib, json, os, re, sqlite3, statistics, threading, time, uuid
from collections import defaultdict
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
import agent
from tms import TMS, TMSError

app = FastAPI()
db = sqlite3.connect(os.getenv("DB", "ndr.db"), check_same_thread=False)
db.execute("create table if not exists kv(k text primary key, v text)")
dblock, locks = threading.Lock(), defaultdict(threading.Lock)
REMIND = int(os.getenv("REMIND_SECONDS", "900"))

def get(k, d=None):
    with dblock: r = db.execute("select v from kv where k=?", (k,)).fetchone()
    return json.loads(r[0]) if r else d
def put(k, v):
    with dblock: db.execute("replace into kv values(?,?)", (k, json.dumps(v))); db.commit()
def convs():
    with dblock: rows = db.execute("select v from kv where k like 'c:%'").fetchall()
    return [json.loads(r[0]) for r in rows]
def mask(s): return re.sub(r"\d{6,}", "[number]", s)
def log(c, who, text): c["timeline"].append({"at": time.time(), "who": who, "text": text})

def start(n, key):
    cid = uuid.uuid5(uuid.NAMESPACE_URL, hashlib.sha256(key.encode()).hexdigest() + n["ndr_id"]).hex
    with locks[cid]:
        if c := get("c:" + cid): return c
        cu = n["customer"]
        c = dict(id=cid, awb=n["awb"], ndr_id=n["ndr_id"], brand=n["brand"], reason=n["reason_code"], phone=cu["phone"], city=(n.get("address") or {}).get("city", ""),
                 lang=cu.get("preferred_language") or "en", status="open", draft={}, pending=None, timeline=[], created=time.time(), last=time.time())
        log(c, "system", "NDR " + c["reason"])
        if cu["phone"] in get("optout", []): c["status"] = "opted_out"
        else:
            m = agent.T.get(c["lang"], agent.T["en"])
            log(c, "agent", m["hello"].format(brand=c["brand"], awb=c["awb"]) + m[agent.REASON.get(c["reason"], "later")])
        put("c:" + cid, c)
        if os.getenv("TMS_API_KEY") != key: keys[cid] = key
        return c
keys = {}   # eval tenants' keys, memory only
def client(cid): return TMS(keys.get(cid) or os.environ["TMS_API_KEY"])

def incoming(cid, text):
    with locks[cid]:
        c = get("c:" + cid)
        if not c: raise HTTPException(404)
        log(c, "customer", text); c["last"] = time.time()
        out = set(get("optout", []))
        if c["phone"] in out: replies = []
        else: replies = agent.reply(c, text, client(cid), out)
        put("optout", sorted(out))
        for r in replies: log(c, "agent", r)
        if c.get("outcome"): log(c, "system", "TMS written: " + c["outcome"])
        put("c:" + cid, c)
        return replies

def worker():
    nextpoll = 0
    while True:
        try:
            if os.getenv("AUTO_POLL") == "1" and time.time() > nextpoll:
                nextpoll = time.time() + 300
                for n in TMS(os.environ["TMS_API_KEY"]).ndrs(): start(n, os.environ["TMS_API_KEY"])
            for x in convs():
                with locks[x["id"]]:
                    c = get("c:" + x["id"])
                    if c["status"] != "open" or time.time() - c["last"] < REMIND: continue
                    if c.get("reminded"): c["status"] = "human"; log(c, "system", "No reply: sent to desk")
                    else:
                        c["reminded"] = True
                        m = agent.T.get(c["lang"], agent.T["en"])
                        log(c, "agent", m["hello"].format(brand=c["brand"], awb=c["awb"]) + m[agent.REASON.get(c["reason"], "later")])
                    c["last"] = time.time(); put("c:" + c["id"], c)
        except Exception as e: print("worker:", mask(str(e)))
        time.sleep(10)
threading.Thread(target=worker, daemon=True).start()

class Start(BaseModel): awb: str; tms_api_key: str
class Msg(BaseModel): text: str
def evalon():
    if os.getenv("EVAL_HOOKS") != "1": raise HTTPException(404)
def ops(x_ops_token: str = Header("")):
    if not os.getenv("OPS_TOKEN") or x_ops_token != os.environ["OPS_TOKEN"]: raise HTTPException(401)

@app.post("/api/eval/conversations", dependencies=[Depends(evalon)])
def eval_start(b: Start):
    try: n = TMS(b.tms_api_key).find(b.awb)
    except TMSError: raise HTTPException(502, "TMS unavailable")
    if not n: raise HTTPException(404, "No NDR for that AWB")
    c = start(n, b.tms_api_key); keys[c["id"]] = b.tms_api_key
    return {"conversation_id": c["id"], "messages": [{"text": e["text"]} for e in c["timeline"] if e["who"] == "agent"][:1]}

@app.post("/api/eval/conversations/{cid}/messages", dependencies=[Depends(evalon)])
def eval_msg(cid: str, b: Msg): return {"messages": [{"text": r} for r in incoming(cid, b.text)]}

@app.get("/api/ops/conversations", dependencies=[Depends(ops)])
def listing():
    cs = convs(); done = [c for c in cs if c["status"] == "resolved"]
    saved = [c for c in done if c["outcome"] != "rto"]
    contacted = sum(any(e["who"] == "agent" for e in c["timeline"]) for c in cs)
    return {"metrics": {"contacted": contacted, "resolved": len(done), "rescued_pct": round(100 * len(saved) / contacted, 1) if contacted else 0,
            "median_min": round(statistics.median([c["resolved_at"] - c["created"] for c in done]) / 60, 1) if done else 0},
            "items": [{**c, "phone": "******" + c["phone"][-4:]} for c in sorted(cs, key=lambda c: -c["last"])]}

@app.post("/api/ops/{cid}/takeover", dependencies=[Depends(ops)])
def takeover(cid: str):
    with locks[cid]:
        c = get("c:" + cid); c["status"] = "human"; c["pending"] = None; log(c, "system", "Human takeover"); put("c:" + cid, c)

@app.post("/api/ops/{cid}/send", dependencies=[Depends(ops)])
def send(cid: str, b: Msg):
    with locks[cid]:
        c = get("c:" + cid)
        if c["status"] != "human": raise HTTPException(409, "Take over first")
        log(c, "human", b.text); put("c:" + cid, c)

# Demo chat: the unguessable conversation id acts as the customer's link
@app.get("/api/chat/{cid}")
def history(cid: str):
    c = get("c:" + cid)
    if not c: raise HTTPException(404)
    return [e for e in c["timeline"] if e["who"] != "system"]
@app.post("/api/chat/{cid}")
def chat(cid: str, b: Msg): incoming(cid, b.text[:1000])

@app.get("/")
def home(): return FileResponse("static/index.html")
