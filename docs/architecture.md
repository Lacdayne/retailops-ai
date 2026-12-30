# Architecture

The local service answers questions about a single store, HN01. The [public dashboard](https://lacdayne.github.io/retailops-ai/) runs entirely in the browser using recorded responses. Its [build](../frontend/pages.mjs) excludes the login form and API client and blocks network requests from scripts.

```mermaid
flowchart LR
    UI[React] --> API[FastAPI]
    API --> G[LangGraph]
    G <--> L[Gemini or mock planner]
    G --> V[Validate role and arguments]
    V --> M[Read-only MCP server]
    M --> DB[(PostgreSQL)]
    M --> R[(Qdrant)]
    M --> E[Validate evidence]
    E --> G
    G --> P[Python replenishment rules]
    P --> UI
    API --> A[Report approval]
    A --> S[(SQLite ledger)]
    A --> D[Mock delivery or Lark]
```

## How a question becomes a recommendation

1. [FastAPI](../backend/app/main.py) checks the role. The [graph](../backend/app/agent.py) resolves the store, product and review date. Follow-up questions can reuse validated fields from the same conversation for seven days.
2. The planner proposes one read at a time. The [client](../backend/app/tools.py) validates the arguments before calling the [MCP server](../mcp_server/server.py) over stdio. The three tools read completed sales, inventory and policy sections. A turn allows four planning rounds, four reads and one correction.
3. The [strategy](../backend/app/strategy.py) checks the returned rows. In the [simulated recovery](../evaluations/recovery.json), a missing stock row triggers a second read for BAG-BLK alone. A duplicate row, conflicting scope or unresolved gap stops the calculation.
4. [Python](../backend/app/rules.py) computes cover and order sizes with exact fractions. The model cannot override the quantity or submit an order.

### Time boundaries

The [sales query](../db/sales.sql) counts completed units from June 1 through June 14, 2026 in Vietnam. The [inventory query](../db/stock.sql) reads the snapshot at midnight on June 15. A new listing such as HAT-GRY has incomplete history and returns null. CAP-BLU had 14 complete days with zero sales. A zero balance with no sales requires manual review because the product may have been unavailable.

[Policy retrieval](../backend/app/rag.py) checks access and effective dates before combining dense and BM25 ranks. The agent verifies the approved section against the [manifest](../data/approved.json). A query for May 31 once fell back to the June policy and returned a pack size of four instead of six. Case D01 in the [initial run](../evaluations/dialogs-before.json) and [rerun](../evaluations/dialogs.json) records the fix.

### Revenue and returns

The [weekly report](../db/weekly.sql) counts discounts at sale time and refunds on the refund date. The API cross-checks totals against a [separate SKU grouping](../db/products.sql) from the same database snapshot. For BAG-BLK, 2,790,000 VND in sales less a 95,000 VND refund gives 2,695,000 VND in net revenue. Replenishment still uses units sold because returns already affect the stock snapshot.

The [BigQuery comparison](../db/bigquery.sql) passed a synthetic JSON snapshot as a parameter. Of 72 order lines, 70 fell in the requested window. The uncached query referenced no stored tables and billed zero bytes. The [integration test](../tests/test_bigquery.py) checks the recorded rows against PostgreSQL without calling Google. The optional [SDK runner](../scripts/bigquery_check.py) requires an explicit execution flag, a zero-byte dry run and a 10 MiB billing cap.

## Access and delivery

| Local role | Permissions |
| --- | --- |
| Manager | Read HN01, inspect order lines, draft and submit reports |
| Analyst | Read store summaries, policies and weekly financials |
| Support | Look up policies |
| Approver | Review, reject or approve a report and confirm delivery |

The [approval ledger](../backend/app/approval.py) binds the exact message, recipient and 15-minute expiry. The approver must separately confirm delivery. A network timeout leaves the result unknown and blocks another send. The [sandbox receipt](../evaluations/lark-sandbox.json) documents one confirmed delivery. The [video](https://lacdayne.github.io/retailops-ai/approval.mp4) uses mock delivery.

The default Compose stack exposes only the loopback API. Each role shares a demo identity. Production use would need individual authentication and revocation. The [HTTPS test](../evaluations/private-smoke.json) used a loopback listener and a pinned, self-signed certificate.

## Running the checks

The [CI workflow](../.github/workflows/ci.yml) starts PostgreSQL and Qdrant, seeds the synthetic store and runs the MCP probe, benchmarks and both frontend builds. The dialogue set includes 44 development cases and 16 held out during tuning. The results measure these fixtures only.

For a local test with Gemini, supply `GEMINI_API_KEY` to the API server, set `LLM_MODE=gemini` and choose an available function-calling model via `GEMINI_MODEL`. Recreate the API container. Google receives the question, tool definitions and selected observations. Check quotas first and use synthetic input. Lark is configured separately through the [sandbox override](../compose.lark.yaml) with a server-selected test group.

After installing the frontend dependencies, `npm run --prefix frontend build:pages` produces the static files in `frontend/dist-pages/`. GitHub Pages serves the root of the `gh-pages` branch. The default local build keeps the API client.
