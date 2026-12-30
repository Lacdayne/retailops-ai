# RetailOps AI

[Interactive demo](https://lacdayne.github.io/retailops-ai/) · [Video · 4 min 30 s](https://lacdayne.github.io/retailops-ai/portfolio.mp4) · [Architecture](docs/architecture.md)

**Which products could sell out this week, and how much should the store order?** RetailOps AI combines sales, available stock and the purchasing policy in effect on the review date. The dashboard shows the calculation behind each recommendation.

The demo uses a fictional store in Hanoi. It replays recorded Gemini conversations in Vietnamese. You can filter products, inspect the tool calls and export a CSV without signing in. The local app supports new questions and a separate approval workflow.

![HN01 inventory report showing the recommended quantity and pack calculation for BAG-BLK](docs/media/demo.png)

## Why order 12 black bags?

HN01 sold 28 black bags in 14 days. Of the 14 left in stock, three are reserved. The 11 available bags cover **5.5 days** at the current rate, below the seven-day alert threshold.

The [purchasing policy](data/documents/replenish.md) covers three days for delivery and seven until the next review, plus two spare units. That makes a target of 22 bags. The store needs 11 more, and the supplier ships packs of four. The [calculation](backend/app/rules.py) rounds the order to **three packs**.

In [Hỏi đáp](https://lacdayne.github.io/retailops-ai/#agent), compare the second and third questions. At a threshold of 10 the agent stops after checking stock. At 12 it also reads sales and policy before recommending a quantity. The [recorded conversation](evaluations/loop-gemini.json) includes the arguments and results of each call.

## Run locally

Use a fresh checkout with Docker Compose v2, Python 3.12, [uv](https://docs.astral.sh/uv/) and Node.js 24. The default planner and delivery adapter are simulated. No provider key is required. Setup resets the synthetic tables in this Compose project.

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
```

Open the [dashboard](http://127.0.0.1:8410) or [FastAPI docs](http://127.0.0.1:8410/docs). For a new question, select **Bản ghi demo** and enter the generated `MANAGER_TOKEN` from your local `.env`. Keep provider keys on the server.

```bash
docker compose exec -T api python -m pytest -p no:cacheprovider -q
docker compose down
```

## Evaluation

| Check | Result on synthetic data |
| --- | --- |
| [47 regression cases](evaluations/v3-benchmark.json) and [60 dialogue cases](evaluations/dialogs.json) | 107 passed with deterministic planning or direct checks. Live Gemini runs were measured separately. |
| [Policy retrieval](evaluations/retrieval.json) | The right passage ranked first for 11 of 12 questions with both BM25 and hybrid search, and 7 with dense search. |
| [Sales reconciliation](evaluations/bigquery.json) | PostgreSQL and BigQuery agreed on all eight SKUs and 106 units. |
| [Weekly revenue](evaluations/finance-scale.json) | Independent Python and SQL totals matched for all 42 store-weeks across 2,940 orders. |

The example assumes steady demand. Promotions, inbound shipments and missed sales during stockouts can change the quantity a buyer needs. The app cannot place purchase orders.
