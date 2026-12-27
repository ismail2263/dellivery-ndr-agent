"""TMS client: rate limit, retries, pagination, idempotent writes."""
import hashlib, json, random, threading, time, os, requests

BASE = os.getenv("TMS_BASE", "https://d2fx6o52qv8n2b.cloudfront.net")
PATHS = {"ndr": "/v1/ndr", "pincode": "/v1/pincodes/{pin}", "reschedule": "/v1/shipments/{awb}/reattempt",
         "address": "/v1/shipments/{awb}/address", "prepaid": "/v1/shipments/{awb}/payment-mode",
         "rto": "/v1/shipments/{awb}/rto", "optout": "/v1/shipments/{awb}/opt-out"}
_hits, _lock = {}, threading.Lock()

class TMSError(Exception):
    def __init__(s, status, msg): super().__init__(f"{status}: {msg}"); s.status = status

def throttle(key, limit=28, window=60):
    while True:
        with _lock:
            q = _hits.setdefault(key, []); now = time.time()
            q[:] = [t for t in q if now - t < window]
            if len(q) < limit: q.append(now); return
            wait = window - (now - q[0])
        time.sleep(wait)

class TMS:
    def __init__(s, key): s.key = key

    def call(s, method, path, body=None, idem=None, params=None, tries=5):
        h = {"Authorization": "Bearer " + s.key}
        if idem: h["Idempotency-Key"] = idem   # same key on every retry
        last = None
        for i in range(tries):
            throttle(s.key)
            try:
                r = requests.request(method, BASE + path, json=body, params=params, headers=h, timeout=10)
                if r.status_code < 400: return r.json() if r.content else {}
                last = TMSError(r.status_code, r.text[:200])
                if r.status_code != 429 and r.status_code < 500: raise last
                delay = float(r.headers.get("Retry-After") or 2 ** i)
            except requests.RequestException as e:
                last, delay = TMSError(0, type(e).__name__), 2 ** i
            if i < tries - 1: time.sleep(min(delay, 30) + random.random())
        raise last

    def page(s, params):
        d = s.call("GET", PATHS["ndr"], params=params)
        if isinstance(d, list): return d, None
        rows = next((d[k] for k in ("data", "items", "events", "ndrs", "results") if isinstance(d.get(k), list)), None)
        if rows is None: raise TMSError(200, "unknown NDR list shape: " + ",".join(d))
        return rows, d.get("next_page")

    def ndrs(s):
        page = 1
        while page:
            rows, page = s.page({"status": "open", "page": page, "per_page": 50})
            yield from rows

    def find(s, awb):
        return next((n for n in s.page({"awb": awb})[0] if n["awb"] == awb), None)

    def serviceable(s, pin):
        try: d = s.call("GET", PATHS["pincode"].format(pin=pin))
        except TMSError as e:
            if e.status == 404: return False
            raise
        return bool(d.get("serviceable", True))

    def write(s, action, awb, ndr_id, body):
        raw = json.dumps([action, awb, ndr_id, body], sort_keys=True)
        return s.call("POST", PATHS[action].format(awb=awb), body, hashlib.sha256(raw.encode()).hexdigest())
