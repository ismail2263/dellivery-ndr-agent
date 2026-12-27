# Architecture
```mermaid
flowchart LR
  TMS[(TMS sandbox)] -->|poll NDR feed| APP[FastAPI app / orchestrator]
  APP --> AG[Rule-based agent]
  AG <--> CH[Web chat and eval hooks]
  AG -->|write with Idempotency-Key| TMS
  APP <--> DB[(SQLite)]
  OPS[Ops console] <--> APP
```
`app.py` API, reminder and poll worker. `agent.py` language, intent, conversation state. `tms.py` rate limit, retries, paging, writes.

## Data model
SQLite table `kv(k, v JSON)`.
- `c:<id>`: awb, ndr_id, brand, reason, phone, city, lang, status (open, resolved, human, closed, opted_out), draft, pending, outcome, timestamps, timeline[]
- `optout`: list of phone numbers

## Safety and reliability
- Each TMS write except opt-out needs a customer YES.
- The idempotency key is a hash of action, AWB, NDR id and body, so a retry after a lost response is not booked twice.
- If a write or pincode check still fails, the chat goes to the desk and success is not claimed.
- One reminder, then handover.

## Trade-offs
- Rules, not an LLM: no PII leaves the server and no invented promises, but weaker on unusual wording.
- Polling, not webhooks: the webhook drops events.
- SQLite and in-memory locks: simple, single process only.
- One token for the desk: no per-user accounts.
