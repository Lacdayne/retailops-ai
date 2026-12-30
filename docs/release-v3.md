# RetailOps AI 0.3.0 · Verification notes

[Full walkthrough, 4:30](portfolio.mp4) · [Finance screen](finance.png) · [Interview guide in Vietnamese](portfolio-vi.md) · [Private HTTPS run](private-demo.md)

## Which period did the manager ask about?

On revision `d62cc06`, the question about pack size on **31/5/2026** silently used the June snapshot. That returned four units per pack. The May rule requires six. The date parser now handles one-digit days and months and validates the date before retrieval. An ambiguous date prompts clarification. Invalid dates and unsupported periods stop before any tool call. The router also rejects ambiguous thresholds such as 11.5 units or two competing conditions. It recognizes a question about a replenishment pack as a policy request.

The [60 labels](../data/benchmark/dialogs.psv) were fixed before tuning. Compare [development failures](../evaluations/dialogs-before.json) with [the full rerun](../evaluations/dialogs.json) by ID. The development subset improved from 34/44 to 44/44. The other 16 cases passed on their separate first run. This is a small hand-labelled regression suite. The split was fixed in source, visible to the developer and excluded from the first run. It is not an independent field evaluation.

| Sample | Passed | Checks |
| --- | ---: | --- |
| [Original suite](../evaluations/v3-benchmark.json) | 47/47 | 26 API cases and 21 arithmetic, database and trust checks |
| Policy dialogs | 16/16 | Document and effective day, exact pack size where labelled |
| Scope and ambiguity | 16/16 | Expected denial, abstention or clarification before reads |
| Quantity and comparison | 14/14 | Exact requested rows in order, single-read stopping and source selection |
| Follow-ups | 14/14 | A prior turn, conversation continuity and expected final result |
| Total | 107/107 | Deterministic planning or direct checks, synthetic data |

The 60 dialog cases check status, tool order, non-text arguments, row projections and source IDs. Source dates are checked in 22 cases, literal answer excerpts in 17 and abstentions in 28. These subsets overlap. The labels use S for sales, I for inventory, D for documents, an asterisk for the whole HN01 catalog and a dash for an absent expectation. Row tuples encode SKU and quantity or SKU, sales and availability. A missing quantity must be explicitly null and marked for review. The suite does not grade every word of a response.

| Time in milliseconds | Samples | p50 | p95 |
| --- | ---: | ---: | ---: |
| New dialog, final turn | 60 | 48.8 | 912.4 |
| Sales call | 18 | 38.2 | 116.1 |
| Inventory call | 22 | 42.6 | 195.1 |
| Document call | 23 | 58.5 | 4,851.8 |

Run at `66f3fef` on Linux, Python 3.12, one sequential FastAPI TestClient, stdio MCP, PostgreSQL 16 and Qdrant 1.15.5. Nearest-rank percentiles include startup of the local document encoder, exclude setup turns and can vary with CPU contention. Most requests do not read documents. The new scenarios used zero replans. One transient timeout was simulated in the original suite. No Gemini tokens were consumed by either suite. The [four real Gemini turns](../evaluations/loop-gemini.json) were recorded separately for 0.2.0. No new provider performance claim is made.

The earlier [12-query retrieval comparison](../evaluations/retrieval.json) scored dense 7/12, BM25 11/12 and hybrid 11/12 at rank one. A correct final citation and a top-ranked passage are different checks. The agent validates the relevant section among eligible candidates. [Lifecycle tests](../tests/test_retrieval.py) now add a future version to an isolated index, require all three search methods to exclude it before its start date and check abstention when two versions overlap.

## Finance and permissions

The weekly screen uses [two weekly totals](../db/weekly.sql) and [an independent SKU grouping](../db/products.sql) from one repeatable-read snapshot. The API checks units sold, discounted sales, units refunded, refunds and net revenue before rendering. The two totals match at **37,595,000 VND**, with 70 completed orders and 106 units. Net sales fell by 5,395,000 VND in week two. Refund flow is 1/106, or 0.943%. Revenue recognizes the refund when it happens. AOV uses discounted sales before refunds divided by completed orders. No customer details are returned.

| Read endpoint | Permitted role | Fields |
| --- | --- | --- |
| GET /api/v1/finance/weekly | Manager, analyst | Fixed HN01 weeks, totals, refund denominator, SKU ranking |
| GET /api/v1/finance/orders/{order_id} | Manager | Completed HN01 lines within the window, discount, refunds through cutoff |

The finance helpers run through authenticated HTTP endpoints. The planner still has exactly three read-only MCP tools. A support role can ask about store policies without access to sales, inventory, approvals or financial details. The bundled HTML is a replay of fictional data and contains no role tokens.

A separate [scale check](../evaluations/finance-scale.json) covered 2,940 orders from 601 fictional customer IDs, 100 SKUs, three stores and 14 weeks. It includes 172 cancellations and 213 refund events, 13 after cutoff. PostgreSQL and a separate Python ledger agreed on all 42 store-week and 300 store-SKU aggregates. The experiment supplies generated events as CTEs inside read-only queries. It does not modify the HN01 demo or measure production throughput.

## Reproduce the checks

Start the [development databases](evidence.md#local-development) with the synthetic fixtures and pinned model. Use a mock planner. Run from the repository root.

```bash
uv run ruff check .
uv run --env-file .env pytest -q
uv run --env-file .env python -m scripts.benchmark
uv run --env-file .env python -m scripts.dialogs
uv run --env-file .env python -m scripts.scale_check
uv run --env-file .env python -m scripts.weekly
uv run --env-file .env python -m scripts.bigquery_check
```

103 Python tests passed. Browser checks exercised mock approval and rejection, sorting by revenue and units, row expansion, role changes, the API and offline views at widths of 390, 768, 1180 and 1440 pixels. The [private HTTPS rehearsal](../evaluations/private-smoke.json) passed 13 checks. Its local certificate and role tokens stay out of source control.

The [one live Lark test](../evaluations/lark-sandbox.json) preceded this release. The recipient confirmed delivery. All later approval walkthroughs used mock delivery. At the v0.3.0 tag, BigQuery coverage comprised a local export and simulated budget and response tests.

**After the tag.** A [live BigQuery comparison](evidence.md#bigquery-status) matched PostgreSQL for all eight SKUs and 106 units, with zero bytes billed. The [redacted results](../evaluations/bigquery.json) and their local replay test were added to main. The [read-only dashboard](https://lacdayne.github.io/retailops-ai/) and source are now public. The API and live integrations remain outside the public deployment. No purchase order or application was submitted.
