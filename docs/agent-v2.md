# RetailOps AI 0.2.0 · Evidence and operating limits

[Watch the 84-second walkthrough](agent.mp4) · [Inspect the four Gemini turns](../evaluations/loop-gemini.json) · [Inspect a simulated failure](../evaluations/recovery.json)

![The assistant remembered HN01 and BAG-BLK and evaluated the new stock threshold](agent.png)

## What the planner does

The [LangGraph loop](../backend/app/agent.py) routes a request, plans one action, validates it, reads through MCP and assesses the result. It returns to planning while a validated goal still needs evidence. For each round Gemini sees the question, available read-only function schemas, allowed arguments, numeric observations or document counts, and any corrective feedback. The executor checks the proposal independently. Only one action is executed per round. No policy text, arbitrary tool instructions, client token or Lark credentials are included in feedback.

The [strategy](../backend/app/strategy.py) defines supported goals, required evidence, the stock predicate and stopping rules. An explicit comparison can select two known SKUs. The backend reads the authorized HN01 catalog, checks completeness, then scopes the result to the two requested SKUs. A question with two codes and no explicit comparison requests clarification. Conditional replenishment supports one SKU and a strict “available below N” predicate. Gemini can choose the next eligible tool. The workflow constrains which actions can run and validates the numbers independently. This is a domain-specific agent with bounded autonomy.

## Recorded conversation

The first trial [timed out after 38 seconds](../evaluations/loop-timeout.json). The successful rerun used a 90-second provider timeout and the same four scripted questions. A complete chat request has a 155-second ceiling. The observation times exclude intentional pauses between turns for the free-tier budget.

| Turn | Verified decision | MCP reads | Time | Total tokens |
| --- | --- | ---: | ---: | ---: |
| 1 | HN01 BAG-BLK sold 28 units and has 11 available | 2 | 1.449 s | 1,108 |
| 2 | Recall store and SKU. 11 ≥ 10, stop before sales and policy | 1 | 0.661 s | 437 |
| 3 | Recall both again. 11 < 12, obtain sales and current policy, suggest 12 | 3 | 34.617 s | 1,511 |
| 4 | Compare BAG-RED with BAG-BLK. Both need 12 units, with 3 versus 5.5 days of cover | 3 | 2.129 s | 1,885 |

Four observed turns with Gemini 3.1 Flash Lite, nine planning calls and 4,941 reported tokens. Price estimate N/A. These counts do not measure performance beyond this fixture. In the third turn, the threshold controls whether to investigate. The final quantity follows from 11 units missing and packs of four, independently of the threshold.

## Conversation memory

Send `{"question":"HN01 đã bán bao nhiêu BAG-BLK?"}` to `POST /api/v1/chat` with a local role token. Reuse the returned `conversation_id` in the next request. A successful turn stores only validated store, SKU or pair, intent and threshold in SQLite. The next turn re-reads business data. Possession of the opaque handle and the original role is required. The ledger stores the handle digest. Versions prevent concurrent writers from silently overwriting context. The inactivity window is seven days, with expired rows removed on access. A failed or denied question does not advance memory.

The UI keeps the handle in tab session storage by role. The role token stays in memory. A reload requires re-authentication. Use **Xóa bộ nhớ** or `POST /api/v1/conversations/forget` with `{"conversation_id":"…"}` to discard context. This does not delete the separate report ledger or historical operational traces. The web history is temporary. This is structured task memory, with a limited vocabulary for follow-ups. User accounts, long conversation transcripts and arbitrary personal profiles are outside scope.

## Recovery and control

- A missing single catalog row triggers one targeted read. Only an exact HN01 row matching the missing SKU can complete the set. Duplicate, mixed-store, truncated, expired or conflicting evidence cannot produce an unchecked recommendation.
- The [recovery recording](../evaluations/recovery.json) uses a deterministic planner and a controlled fault injected after the first stock read. The app requests BAG-BLK alone, then validates all eight rows. The tests also cover invalid proposed arguments, rejected foreign stores, one timeout retry, stale writes, expiry and a failed second attempt.
- Each turn has at most four planning rounds, four reads and one correction. The server limits Gemini to five calls in a rolling minute per process. An exhausted budget returns HTTP 429. One model request allows up to 650 output tokens. Use synthetic data only. The app has no background delivery job.
- [The 47-case regression set](../evaluations/v2-benchmark.json) uses mock planning. The induced T15 timeout consumes one allowed retry before stopping. The [four Gemini turns](../evaluations/loop-gemini.json) and local tests are separate evidence.

## Lark integration

The sandbox bot feature and tenant scope `im:message:send_as_bot` are enabled. The [read-only preflight](../evaluations/lark-preflight.json) obtained a tenant token and fetched bot information. No message was sent during that check. [Protocol tests](../tests/test_lark.py) use a local HTTP transport. They cover payload encoding, duplicate submissions, a rejected token, missing confirmation, timeouts, wrong recipients and malformed acknowledgments.

A [separate live test](../evaluations/lark-sandbox.json) verified the v0.2.0 adapter in a private Lark test company. The deterministic planner retrieved synthetic HN01 sales, inventory and policy data. The six-SKU message matched the approved UTF-8 preview byte for byte. The owner matched the sole tester. The private group contained one user and one bot immediately before dispatch.

The in-process FastAPI client used the manager and approver roles to submit and approve the draft, then confirmed a single live delivery through the real Lark API. The ledger recorded `unknown` before the network call and `sent` upon receiving code 0 and a message ID. The redacted receipt includes a digest of that ID. This verifies acceptance by Lark. The recipient independently confirmed delivery. The app did not query read status. Temporary permissions for identity checks, chat creation and group verification were removed. The live configuration ended with the test process. Any future message needs its own approval.

Default Compose has no Lark credentials. The optional `compose.lark.yaml` override is for a specifically authorized sandbox group. The server must receive `LARK_APP_ID`, `LARK_APP_SECRET` and an allowlisted `LARK_CHAT_ID`. The bot must belong to that group. Do not paste tokens in chat, frontend code or Git. For a local host process, set `LARK_DELIVERY_MODE=live` only after configuring the three variables. For an authorized Compose deployment, use `docker compose -f compose.yaml -f compose.lark.yaml up -d --wait api`. Verify the tenant with `uv run --env-file .env python -m scripts.lark_check`. The check does not send a message.

The manager prepares the verified draft and submits it. The approver inspects the exact message, destination, 15-minute expiry and SHA-256 fingerprint. Approving alone does not dispatch. A separate interactive confirmation is required for live delivery. Chat and the planner cannot invoke this code. The ledger commits the uncertain state before dispatch. A confirmed Lark response needs code zero and a message ID. An ambiguous timeout remains unknown, blocking retries. An explicit invalid-token rejection permits one refresh with the same UUID. Any change of app, destination, content or mode invalidates the draft. To disable live mode, recreate the API with the default Compose file. No purchase order is created.

## Reproduction

Start the [local development services](evidence.md#local-development) and run the following from the repository root.

```bash
uv run --env-file .env pytest -q
uv run --env-file .env python -m scripts.benchmark
uv run --env-file .env python -m scripts.loop_demo
uv run --env-file .env python -m scripts.recovery_demo
```

For a separate provider trial, supply a server-side Gemini key and verify the project's free allowance before running `LLM_MODE=gemini GEMINI_MODEL=gemini-3.1-flash-lite uv run --env-file .env python -m scripts.loop_demo`. The script waits between call batches and saves a sanitized local result under `runtime/`. The new observations never replace the reviewed Gemini replay in the frontend.

## Local release checks

The v0.2.0 Docker image passed 81 tests. [All three original demo questions](../evaluations/v2-demo-mock.json) passed using the mock planner. The client walkthrough also verified switching roles, the stock threshold, a page reload with re-authentication, memory deletion, mock rejection, mock acceptance, four viewport widths and CSV export. The tests use isolated temporary databases and mock HTTP for outbound Lark calls.
