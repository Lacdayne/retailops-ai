# RetailOps AI · v0.3.0

**Which items at HN01 could sell out in seven days, and how many should the manager order?**

**[Try the interactive demo](https://lacdayne.github.io/retailops-ai/)** · [Watch the 4:30 walkthrough](https://lacdayne.github.io/retailops-ai/portfolio.mp4) · [Verification notes](docs/release-v3.md) · [Private HTTPS rehearsal](docs/private-demo.md) · [Weekly dashboard](docs/finance.png)

The latest version reconciles net sales by week and SKU, resolves policy dates and adds a support role limited to policy questions. It passed 107 labelled scenarios with deterministic planning and direct checks. The earlier real Gemini runs are linked below.

[Agent loop video · 1:24](docs/agent.mp4) · [Four Gemini turns](evaluations/loop-gemini.json) · [Watch the 2:42 walkthrough](docs/demo.mp4) · [Gemini calls and results](evaluations/demo-gemini.json) · [Independent MCP trace](evaluations/mcp.json) · [Run locally](#run-locally) · [Vietnamese guide](docs/huong-dan.md)

The agent remembers HN01 and BAG-BLK across turns. For a threshold of 10, it checks the 11 available units and stops. Change the threshold to 12 and it queries sales and the current policy before calculating a suggestion. [See the loop, recovery and limits](docs/agent-v2.md).

Four variants need attention. The recommendation is **52 units in 13 packs**. Two further variants need manual review. For BAG-BLK, 28 units sold in 14 days and 11 available bags give 5.5 days of cover. The store needs 11 more bags to reach its target of 22. Three packs of four give **12**.

![Vietnamese inventory dashboard showing the six flagged or unresolved variants and the BAG-BLK calculation](docs/demo.png)

All data and policies are synthetic. No connection to HAPAS systems. The public dashboard replays saved Gemini responses. It runs in the browser without credentials. The API and approval workflow run locally. The API uses a deterministic planner by default. [Report approval](docs/approval.mp4) defaults to MOCK. The optional Lark adapter requires a dedicated sandbox group, a reviewed draft and a separate live confirmation. Lark acknowledged [one approved sandbox report](evaluations/lark-sandbox.json) in a private test group. The recipient confirmed delivery. The app cannot create purchase orders. [Limits and measured outcomes](docs/evidence.md) · [Milestones](PROJECT_CHECKLIST.md)

**BigQuery verification.** An [uncached GoogleSQL query](evaluations/bigquery.json) over a synthetic snapshot matched PostgreSQL for all eight SKUs and 106 units, including two zero counts and one missing history. BigQuery reported zero billed bytes. [Method and scope](docs/evidence.md#bigquery-status)

## Explore the public demo

1. Open [Đề xuất nhập hàng](https://lacdayne.github.io/retailops-ai/) and select BAG-BLK. Compare the 11 available units with the target and the pack size. Filter by the items that need review or export a CSV.
2. In [Hỏi đáp](https://lacdayne.github.io/retailops-ai/#agent), select the recorded questions in order. Compare the decisions at thresholds 10 and 12 and open the MCP trace.
3. In **Báo cáo tuần**, switch between net revenue and units sold. **Duyệt báo cáo** shows a [recorded approval and rejection](https://lacdayne.github.io/retailops-ai/approval.mp4) using mock delivery.

The public build has no session form. Its content security policy blocks outbound API requests and form submissions. The static branch contains the dashboard and two captioned videos. To reproduce it after installing frontend dependencies, run `npm run --prefix frontend build:pages`. The packaging script checks the bundle and writes only the approved files to `frontend/dist-pages/`. GitHub Pages serves the root of `gh-pages` over HTTPS. The backend, local credentials, job IDs and approval ledger stay off the site.

## Run locally

Use Docker with Compose v2, Git, [uv](https://docs.astral.sh/uv/), Python 3.12 and Node 24. Start in a clean directory. First setup downloads container images, npm packages and a [pinned multilingual MiniLM model](scripts/model.py) with checksum verification. No API key is needed for replay, mock inference or tests.

```bash
git clone https://github.com/Lacdayne/retailops-ai.git
cd retailops-ai
python3 scripts/init_env.py
uv sync --frozen --python 3.12
uv run python -m scripts.model
npm ci --prefix frontend --no-audit --no-fund
npm run --prefix frontend build
docker compose build api
docker compose --profile setup run --rm setup
docker compose up -d --wait api
docker compose exec -T api python -m pytest -p no:cacheprovider -q
uv run --env-file .env python -m scripts.demo --port 8410
```

Use a dedicated Compose project. The setup command creates the schema, **resets the demo tables** and indexes local SOP documents. Run it only on this synthetic database. The API binds to loopback. PostgreSQL, Qdrant and MCP have no public ports. Rebuild the frontend and API image when changing the bundled evidence or source.

Open [the dashboard](http://127.0.0.1:8410) or [the API docs](http://127.0.0.1:8410/docs). For an offline copy, open `frontend/dist/index.html` from the build in a browser. It contains no API credentials. Use **Hỏi đáp** for recorded questions. The eight Gemini turns and one simulated recovery replay work offline. Open [the agent view](http://127.0.0.1:8410/#agent) to follow the new conversation. The public repository can be cloned over HTTPS without signing in.

For live local queries, click **Bản ghi demo** in the sidebar and enter only the generated demo role token from your own ignored `.env` file. A role represents one demo identity. The token stays in page memory. Reload to sign out. The context handle is stored separately in this tab. Use **Xóa bộ nhớ** to remove it. Never enter a provider key in this form.

| Identity | Scope |
| --- | --- |
| `MANAGER_TOKEN` | Query HN01, inspect order lines and financial reports, create drafts from verified requests, submit for review |
| `ANALYST_TOKEN` | Read HN01, the weekly dashboard and policy evidence |
| `SUPPORT_TOKEN` | Query store policies only. Optional for existing installations |
| `APPROVER_TOKEN` | Read policies and submitted reports, reject or approve, confirm delivery to a server-configured destination |

Run `docker compose down` to stop. Named volumes retain the demo ledger and data.

### Optional Gemini planner

Only the API server needs `GEMINI_API_KEY`. Supply it securely at runtime, then set `LLM_MODE=gemini` and `GEMINI_MODEL=gemini-3.1-flash-lite` for the API process. Recreate the API with `docker compose up -d --wait --force-recreate api`. This mode sends the question, tool schemas and compact observations from synthetic records to Google. Use only synthetic questions and check current free-tier availability first. A host-bound HTTP secret may require a host process instead of Compose. [Host workflow](docs/evidence.md#local-development)

Gemini proposes function calls. LangGraph routes the request through deterministic intent and permission checks. The executor verifies arguments and uses the original search query. PostgreSQL and Qdrant supply evidence. Python renders every number and the final bilingual text. A missing call, unreliable policy or invalid scope stops the affected recommendation. Successful and failed provider runs are retained separately.

```mermaid
flowchart LR
  UI[React or Swagger] --> API[FastAPI and role token]
  API --> G[LangGraph]
  API --> W[Role-gated financial summaries and order lines]
  W --> P
  G <--> L[Gemini or mock planner]
  G --> V[Check proposed calls]
  V --> C[MCP client]
  C --> M[Read-only stdio server]
  M --> P[(PostgreSQL views)]
  M --> Q[(Qdrant)]
  M --> O[Validate observations]
  O --> G
  G <--> S[(Scoped SQLite context)]
  G --> F[Evidence checks and Python math]
  F --> R[Preview with SOP]
  R -. Manager submits .-> A[SQLite approval ledger]
  A -. Approver confirms .-> D[Mock or opt-in Lark adapter]
```

## Review the evidence

- [60 dialog cases](evaluations/dialogs.json) · [47 baseline cases rerun](evaluations/v3-benchmark.json) · [14-week SQL audit](evaluations/finance-scale.json) · [Confirmed Lark test](evaluations/lark-sandbox.json)
- [Version 0.2](docs/agent-v2.md) · [Regression suite](evaluations/v2-benchmark.json) · [Missing-SKU recovery](evaluations/recovery.json) · [Sandbox preflight](evaluations/lark-preflight.json)
- [Three acceptance questions](data/benchmark/demo.json) and [Gemini results](evaluations/demo-gemini.json) — 3/3 on the original v0.1 recorded run, including a cold start. [A separate unsupported question](evaluations/missing.json) has no fabricated citation.
- [47 frozen cases](data/benchmark/v1.json) and [results](evaluations/benchmark.json) — 47/47 deterministic checks, including 26 API cases. These numbers describe this fixture only.
- [SQL](db/sales.sql) · [exact Python arithmetic](backend/app/rules.py) · [policy §3](data/documents/replenish.md) · [retrieval comparison](evaluations/retrieval.json) · [weekly SQL](db/weekly.sql)
- [Requirements and assumptions](docs/requirements.md) · [interview notes](docs/interview-vi.md) · [test and measurement protocol](docs/evidence.md)

This demo uses fixed dates, simple demand assumptions and one authorized store. It cannot forecast promotions, recover lost demand during stockouts or place orders. Credentials, generated databases and model weights are excluded from Git.
