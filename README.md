# RetailOps AI

**Which items at HN01 could sell out in seven days, and how many should the manager order?**

[Watch the 2:42 walkthrough](docs/demo.mp4) · [Gemini calls and results](evaluations/demo-gemini.json) · [Independent MCP trace](evaluations/mcp.json) · [Run locally](#run-locally) · [Vietnamese guide](docs/huong-dan.md)

Four variants need attention. The recommendation is **52 units in 13 packs**. Two further variants need manual review. For BAG-BLK, 28 units sold in 14 days and 11 available bags give 5.5 days of cover. The store needs 11 more bags to reach its target of 22. Three packs of four give **12**.

![Vietnamese inventory dashboard showing the six flagged or unresolved variants and the BAG-BLK calculation](docs/demo.png)

All data and policies are synthetic. No connection to HAPAS systems. This private portfolio runs locally. The standalone UI replays saved Gemini responses. The API uses a deterministic planner by default. [Report approval](docs/approval.mp4) uses a **MOCK** recipient exclusively. The code has no purchase order or Lark messaging endpoint. [Limits and measured outcomes](docs/evidence.md) · [Milestones](PROJECT_CHECKLIST.md)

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

Open [the dashboard](http://127.0.0.1:8410) or [the API docs](http://127.0.0.1:8410/docs). For an offline copy, open `frontend/dist/index.html` from the build in a browser. It contains no API credentials. Use **Hỏi đáp** for recorded questions. The four replays work independently of a server. The private repo requires access to clone.

For live local queries, click **Bản ghi demo** in the sidebar and enter only the generated demo role token from your own ignored `.env` file. A role represents one demo identity. The token stays in page memory. Reload to sign out. Never enter a provider key in this form.

| Identity | Scope |
| --- | --- |
| `MANAGER_TOKEN` | Query HN01, create drafts from verified requests, submit for review |
| `ANALYST_TOKEN` | Read HN01 and policy evidence |
| `APPROVER_TOKEN` | Read policies and submitted reports, reject or approve, confirm a simulated dispatch |

Run `docker compose down` to stop. Named volumes retain the demo ledger and data.

### Optional Gemini planner

Only the API server needs `GEMINI_API_KEY`. Supply it securely at runtime, then set `LLM_MODE=gemini` and `GEMINI_MODEL=gemini-3.1-flash-lite` for the API process. Recreate the API with `docker compose up -d --wait --force-recreate api`. This mode sends the question and tool schemas to Google. Use only synthetic questions and check current free-tier availability first. A host-bound HTTP secret may require a host process instead of Compose. [Host workflow](docs/evidence.md#local-development)

Gemini proposes function calls. LangGraph routes the request through deterministic intent and permission checks. The executor verifies arguments and uses the original search query. PostgreSQL and Qdrant supply evidence. Python renders every number and the final bilingual text. A missing call, unreliable policy or invalid scope stops the affected recommendation. Successful and failed provider runs are retained separately.

```mermaid
flowchart LR
  UI[React or Swagger] --> API[FastAPI and role token]
  API --> G[LangGraph]
  G <--> L[Gemini or mock planner]
  G --> V[Check proposed calls]
  V --> C[MCP client]
  C --> M[Read-only stdio server]
  M --> P[(PostgreSQL views)]
  M --> Q[(Qdrant)]
  G --> F[Evidence checks and Python math]
  F --> R[Preview with SOP]
  R -. Manager submits .-> A[SQLite approval ledger]
  A -. Approver confirms .-> D[Mock receipt only]
```

## Review the evidence

- [Three acceptance questions](data/benchmark/demo.json) and [Gemini results](evaluations/demo-gemini.json) — 3/3 on the recorded run, including a cold start. [A separate unsupported question](evaluations/missing.json) has no fabricated citation.
- [47 frozen cases](data/benchmark/v1.json) and [results](evaluations/benchmark.json) — 47/47 deterministic checks, including 26 API cases. These numbers describe this fixture only.
- [SQL](db/sales.sql) · [exact Python arithmetic](backend/app/rules.py) · [policy §3](data/documents/replenish.md) · [retrieval comparison](evaluations/retrieval.json) · [weekly SQL](db/weekly.sql)
- [Requirements and assumptions](docs/requirements.md) · [interview notes](docs/interview-vi.md) · [test and measurement protocol](docs/evidence.md)

This demo uses fixed dates, simple demand assumptions and one authorized store. It cannot forecast promotions, recover lost demand during stockouts or place orders. Credentials, generated databases and model weights are excluded from Git.
