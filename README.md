# Dellivery NDR rescue
    pip install -r requirements.txt
    TMS_API_KEY=... OPS_TOKEN=choose-one AUTO_POLL=1 EVAL_HOOKS=1 uvicorn app:app
Sandbox key: POST /v1/sandbox/tenants. Tests: `pytest -q`.
**Before submitting:** run `python smoke.py` to check the live sandbox.
Run one worker process only (locks and rate limiter are in memory).

## Eval
`python eval/run.py` runs the 300 sample conversations. The rules were tuned on these same samples, so hidden conversations will score lower.
Model cost per rescue: ₹0 (no LLM). Hosting and message fees are not included.
