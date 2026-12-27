# Discovery note
**Users:** NDR desk (40 people, Fatima), ops head (Ritu), COD customers, couriers, brands.
**Today:** desk calls from a spreadsheet, reaches about 35%, often after the courier has marked RTO.
**Targets (4 weeks):** RTO 31% to below 24%; re-attempt success above 70%; median resolve under 2 h; first contact within 30 min; cost per rescue under ₹10.
**Scope:** poll NDR feed, chat in English/Hinglish/Hindi/Tamil, reschedule, address + pincode check, prepaid switch, RTO, opt-out, one reminder, desk takeover.
**Non-scope:** real WhatsApp, voice, refunds/discounts, per-brand config.
**Trade-off:** rule-based replies, not an LLM: no PII leaves, no invented promises, near-zero model cost; weaker on free-form text, so unclear chats go to the desk after 3 tries.
**Risks:** double booking (idempotency key, one write per chat); lost write response (retry same key); TMS down (hand to desk, never claim success); wrong intent (confirm before every TMS write except opt-out).
**Week 1:** contact time, reply rate, confirm rate, re-attempt success, desk takeover rate, wrong-reschedule complaints.
