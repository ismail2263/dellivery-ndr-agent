import agent
from tms import TMSError

class Fake:
    def __init__(s): s.writes = []
    def write(s, *a): s.writes.append(a)
    def serviceable(s, p): return p != "999999"

def conv(reason="CUSTOMER_NOT_REACHABLE"):
    return dict(awb="A", ndr_id="N", phone="9", reason=reason, lang="en", status="open", draft={}, pending=None)

def run(c, *msgs):
    f = Fake()
    for m in msgs: agent.reply(c, m, f, set())
    return f.writes

def test_no_write_before_confirm(): assert run(conv(), "today evening") == []
def test_reschedule_once():
    w = run(conv(), "today evening", "yes", "yes")
    assert len(w) <= 1
def test_stop():
    c = conv(); run(c, "STOP"); assert c["status"] == "opted_out"
def test_bad_pin():
    c = conv("ADDRESS_ISSUE"); run(c, "12 MG Road, near park, 999999"); assert c["pending"] is None
def test_address():
    w = run(conv("ADDRESS_ISSUE"), "12 MG Road, near park, 400013", "yes"); assert w[0][0] == "address"
def test_refusal_needs_confirm():
    c = conv("CUSTOMER_REFUSED"); assert run(c, "I never ordered this") == []; assert c["pending"][0] == "rto"
