# Reproduction and evidence

The numeric tables below describe the original v0.1 baseline. See [v0.2 agent verification](agent-v2.md) for the current loop, scoped memory, recovery, Lark adapter and rerun results.

## What was exercised

All examples use a fictional HN01 store. A second store, HCM01, contains overlapping SKUs for isolation tests. The observed sales window starts on June 1 and ends just before June 15, 2026 in Asia/Ho_Chi_Minh. The inventory snapshot must match midnight exactly.

| Gemini 3.1 Flash Lite question | Duration | Reported total tokens | Result |
| --- | ---: | ---: | --- |
| Pack size | 14.887 s | 645 | 4 units per pack, SOP-INV-01 v1 §3 |
| BAG-BLK facts | 1.059 s | 742 | 28 sold, 14 physically present, 3 reserved, 11 available |
| Seven-day risk | 1.595 s | 825 | Four risks, 52 units, two unresolved variants |

The [three traces](../evaluations/demo-gemini.json) were captured at revision `c1aa530` with a host FastAPI process, subprocess MCP, PostgreSQL and Qdrant. One provider request per question. The first request includes cold initialization. Token cost is N/A because no dated price was applied. The free-tier project had no billing enabled. We kept [two timeouts and a 503 on Hydrogen](../evaluations/hydrogen-attempt.json) and [one success, one timeout and one 503 on Flash](../evaluations/flash-attempt.json). These are separate runs. The system returns an explicit unavailable status on provider failure. It never silently switches to mock mode.

The interactive client replays these results and an [additional unsupported question](../evaluations/missing.json). The captioned videos use browser screenshots collected during automated interactions. The approval sequence uses a local mock planner with actual demo SQL and vector queries. It contains no live Lark messages.

## Regression evidence

The [v1 dataset](../data/benchmark/v1.json) was frozen at `e6ddc6e` before tuning. The [development run](../evaluations/baseline.json) passed 32/34. The router had accepted a seven-day sales history and a short-form May date, then answered for the fixed June fortnight. Revision `9625912` blocks these before tool execution. [Regression tests](../tests/test_api.py) include both examples. The revised development split passes 34/34. The reserved split passes 13/13. [Full observation file](../evaluations/benchmark.json)

| Group | Passed | Measurement |
| --- | ---: | --- |
| Arithmetic and incomplete evidence | 15/15 | Exact expected fields, including T01b and four T08 variants |
| SQL and refund timing | 2/2 | Independent unit and money totals |
| Policy integrity | 4/4 | Absence, overlapping versions, altered text and injected instruction |
| API calls | 26/26 | Expected status, tool order, non-text arguments and source IDs |
| Abstention subset | 13/13 | No rows or citations when the request must stop |
| Numerical row subset | 8/8 | Expected SKU and selected values |
| Answer phrase subset | 7/7 | Reference phrase present |

The last three rows are subsets of the API cases. All 16 initial IDs are covered. API cases use a **deterministic mock** planner, authenticated FastAPI TestClient, actual stdio MCP, PostgreSQL and Qdrant. T15 injects a timeout before the stock invocation. Its trace lists only the preceding successful call. The trace suppresses the document query. A phrase check measures only the labeled text. These tests do not measure general model accuracy.

| Local sequential run | n | p50 ms | p95 ms |
| --- | ---: | ---: | ---: |
| End to end | 26 | 40.9 | 283.3 |
| Sales | 9 | 62.2 | 154.4 |
| Inventory | 8 | 45.6 | 90.9 |
| Documents | 11 | 43.2 | 2,484.8 |

Nearest-rank percentiles include cold start, local CPU, one request at a time, zero retries. The document p95 is its slowest call at n=11. Chat includes requests rejected without tools. No paid model tokens were used for these regressions.

## Retrieval

[Results for 12 answerable questions](../evaluations/retrieval.json) use the same three eligible sections per date. The exact ID, role, dates, approved metadata and content are checked separately before use. The mock dataset contains an inaccessible finance section. Historical and current replenishment texts change pack size from 6 to 4 on June 1. The offline ablation without date filtering selects the stale section for the current query. Tests add a future record and a conflicting version.

| Method | First choice correct | MRR@3 | Median ms |
| --- | ---: | ---: | ---: |
| Multilingual MiniLM int8 and Qdrant | 7/12 | 0.764 | 81.642 |
| BM25 over eligible local text | 11/12 | 0.958 | 0.592 |
| Weighted reciprocal rank fusion | 11/12 | 0.958 | 81.856 |

Only the embedding path includes Qdrant I/O. BM25 uses title boosting and bigrams. Fusion combines reciprocal ranks at k=60 with weights 1 and 2.25. For “Quy định nhập hàng theo lô”, dense retrieval ranked the correct source third. Fusion raised it to first. The English paraphrase “How many items in each replenishment pack?” still ranks the correct section second. BM25 alone matched fusion on this tiny corpus. The demo retains fusion to exercise vector retrieval. There is no evidence here for adding a more expensive reranker. Final policy selection checks the expected document within the full bounded candidate set.

## Weekly finance reconciliation

[SQL](../db/weekly.sql) aggregates sales and refunds separately before joining weeks. Sales are line quantity times integer VND price less one line discount. Refunds are recognized on their effective dates. Net revenue is discounted sales less refunds. AOV uses discounted sales divided by distinct completed orders, rounded to whole VND. Refund flow divides units refunded this week by units sold this week. It is a flow measure and can include prior orders.

| Week beginning | Orders | Units | Sales VND | Refund VND | Net VND | AOV VND |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| June 1 | 35 | 57 | 21,590,000 | 95,000 | 21,495,000 | 616,857 |
| June 8 | 35 | 49 | 16,100,000 | 0 | 16,100,000 | 460,000 |

The order of two black bags has a 10,000 VND discount. Returning one bag refunds 95,000 VND. A later 100,000 VND refund falls after cutoff. [Two weeks](../evaluations/weekly.json) reconcile to 37,595,000 VND. Demand counts completed units. Returns already appear in stock.

## Local development

Start at the repository root. Use the README installation steps through model download and frontend build. This alternative stack publishes database ports only on loopback for host tests. Stop a previous stack before switching configurations.

```bash
docker compose -f compose.yaml -f compose.dev.yaml up -d --wait postgres qdrant
uv run --env-file .env python -m scripts.seed --reset-demo
uv run --env-file .env python -m backend.app.rag
uv run --env-file .env pytest -q
uv run --env-file .env python -m scripts.mcp_probe
uv run --env-file .env python -m scripts.weekly
uv run --env-file .env python -m scripts.benchmark
uv run --env-file .env python -m scripts.retrieval_eval
uv run --env-file .env python -m scripts.bigquery_check
uv run --env-file .env uvicorn backend.app.main:app --host 127.0.0.1 --port 8410
```

Keep `LLM_MODE=mock` during tests. To run a **separate** Gemini trial, supply the provider key to the host API process only, set the two model variables from the README and run the same server command. Run `uv run --env-file .env python -m scripts.demo` from a second terminal. The script writes evaluations/v2-demo-MODE.json separately from the original replay files. Stop the API with Ctrl+C. Stop the dev databases with `docker compose -f compose.yaml -f compose.dev.yaml down`.

The UI walkthrough uses a local Chromium executable, Python Playwright and FFmpeg. With the mock API on 8410 and a fresh demo report ledger, run the following from the project root. It exercises access switching, mock decisions, CSV download and widths of 390, 768, 1180 and 1440 pixels. It regenerates the screenshot and three annotated sequences.

```bash
uv run --with playwright --env-file .env python scripts/walkthrough.py
for name in demo agent approval portfolio; do
  ffmpeg -y -f concat -safe 0 -i runtime/video/$name.txt -vf 'fps=10,format=yuv420p' -c:v libx264 -threads 4 -crf 15 -preset veryfast -movflags +faststart docs/$name.mp4
done
```

## Safety and limits

- Role tokens are local demo identities. Each role shares a single identity across browser sessions. A production system would need per-user authentication and revocation. One API process retains at most 200 responses in memory with role-gated trace access. Clear by stopping the process. Docker stdout retention depends on the host logging configuration.
- Writes are isolated in a SQLite ledger. The recipient is fixed. Every draft binds content, source, destination, request ID and 15-minute expiry. Changes invalidate the fingerprint. A single transaction records the uncertain dispatch state before dispatch. Replays cannot send again. A timeout stays unresolved until manual reconciliation. Ledger records age out on subsequent access after about 30 days.
- The API does not enable cross-origin access. JSON POST requires a length of at most 8 KiB. A question has up to 500 characters. The single-process rate limit per role is 90 mock or 5 Gemini queries per minute. Version 0.2 permits up to four planning rounds and four read calls, including one correction. The Gemini budget is five calls per minute across roles in one process. Query validation is deliberately narrow and can miss unfamiliar phrasing. An ambiguous send is never retried. An explicit expired-token rejection allows one refresh with the same UUID.
- The vector corpus is bounded at 50 eligible sections. A changed document requires review of the manifest in source control before use. The finance report is an independent SQL exercise. No extra financial tools are exposed to Gemini.

## BigQuery status

**All eight SKU results matched PostgreSQL.** After the v0.3.0 release, the authenticated BigQuery connector ran the [GoogleSQL statement](../db/bigquery.sql) once against a synthetic PostgreSQL export. The [redacted receipt](../evaluations/bigquery.json) records the job statistics, exact SQL and input digests, and the eight returned rows. The project and original job ID stay outside the repository.

The four named parameters were `store`, `start_time`, `end_time` and `snapshot`. The JSON string contained eight catalog entries (SKU and eligibility) and 72 completed order lines (store, SKU, timestamp and integer quantity). The HN01 window started at midnight on June 1, 2026, and ended just before midnight starting June 15 in Vietnam. Two boundary controls fell outside it. The 70 remaining lines totaled 106 units. Both systems returned zero for CAP-BLU and SCARF-PNK and null for HAT-GRY because the new item lacked a full sales history.

The dry run estimated zero bytes. The read-only SELECT used a 10 MiB billing cap and disabled caching. Job metadata confirmed completion in 487 ms, no cache hit, no referenced tables, zero processed bytes and zero billed bytes. The estimated on-demand scan cost for this job was USD 0. All input came from parameters. The exercise created no persistent tables or partitions and did not test warehouse synchronization or table scan costs.

**Local verification.** With the seeded PostgreSQL demo running, `uv run --env-file .env pytest -q tests/test_bigquery.py` verifies the SQL and export digests, compares each saved value to PostgreSQL, and exercises budget refusal and mismatch handling. CI makes no BigQuery requests. The test checks the recorded output and cannot independently authenticate Google job metadata.

**Optional SDK path.** The Python runner was tested locally with simulated SDK responses. The live run used the connector. An authorized user with Application Default Credentials and permission to run jobs in a sandbox may run `uv run --with google-cloud-bigquery --env-file .env python -m scripts.bigquery_check --project PROJECT_ID --execute` after checking quotas and pricing. Without `--execute`, the runner writes only a local snapshot in `runtime/`. It rejects a missing or nonzero estimate before execution and records job IDs locally. Keep credentials and raw logs outside Git.
