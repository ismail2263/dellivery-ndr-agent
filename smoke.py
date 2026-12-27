"""Live check with a new sandbox key. Prints field names only, no customer data."""
import requests, tms
r = requests.post(tms.BASE + "/v1/sandbox/tenants", json={"name": "smoke"}, timeout=20)
print("tenant", r.status_code, list(r.json()))
key = next(v for k, v in r.json().items() if "key" in k)
t = tms.TMS(key)
d = t.call("GET", "/v1/ndr", params={"status": "open", "per_page": 2})
print("ndr list", list(d)); n = next(t.ndrs()); print("ndr", list(n), "customer", list(n["customer"]))
print("find by awb", bool(t.find(n["awb"])))
print("pincode", t.call("GET", "/v1/pincodes/" + n["address"]["pincode"]))
for i in range(2):
    a = t.write("reschedule", n["awb"], n["ndr_id"], {"date": __import__("agent").slot("tomorrow evening")[0] or __import__("agent").slot("day after tomorrow evening")[0], "slot": "evening"})
    print("write", i + 1, list(a))
s = t.call("GET", "/v1/shipments/" + n["awb"])
print("shipment", list(s), "timeline entries", len(s.get("timeline", [])))
