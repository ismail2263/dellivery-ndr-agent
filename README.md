# Dellivery NDR rescue agent

## Setup
    pip install -r requirements.txt
    TMS_API_KEY=... OPS_TOKEN=... AUTO_POLL=1 EVAL_HOOKS=1 uvicorn app:app
Tests: `pytest -q`. Eval: `python eval/run.py`. Sandbox check: `python smoke.py`.

## .env example
    TMS_API_KEY=tms_your_sandbox_key
    OPS_TOKEN=choose-a-token
    AUTO_POLL=1
    EVAL_HOOKS=1
    REMIND_SECONDS=900

## Test login (sandbox data only)
Open the live link and enter ops token `demo-dellivery-2026`.

## Feature status
| Item | Status |
|---|---|
| M1 Discovery note | Done (`docs/discovery.md`) |
| M2 TMS client: retries, rate limit, pagination, idempotency | Done |
| M3 Conversation agent | Done, rule-based |
| M4 Write-back and timeline | Done |
| M5 Ops console | Basic; customer chat is on the same screen |
| M6 Safety | Done: no LLM, no discounts, STOP opt-out |
| G1 Eval and cost | Done; model cost ₹0, hosting and messaging not counted |
| G2 Per-brand config | Not done |
| Bonus: pincode serviceability check | Done |
| Bonus: Hindi and Tamil script replies | Done |
| Bonus: voice call | Not done |

## Limits
- The 300/300 eval score is on the samples the rules were tuned on. Unseen messages will score lower.
- Free hosting loses chat history on restart. Run one worker only.

## AI usage log
Claude (Anthropic) wrote the code, tests, eval harness and documents from the problem statement, sandbox docs and pilot pack, and fixed failures found by the eval.
I ran it against the sandbox, tested a reschedule in the console, and set up the repository and deployment.
