# RetailOps AI

**Which items in HN01 will run out within seven days, and how much should we order?**
This portfolio uses synthetic fashion retail data. For the worked example, 28 sales in
14 days and 11 available bags imply 5.5 days of cover. The target is 22 units. Rounding
the shortage to packs of four gives a recommendation of **12**.

[Decision and assumptions](docs/requirements.md) · [Demo cases](data/benchmark/demo.json) · [Progress](PROJECT_CHECKLIST.md)

```mermaid
flowchart LR
 UI[Swagger] --> API[FastAPI] --> G[LangGraph]
 G <--> L[Gemini or labeled mock]
 G --> C[MCP client] --> T[3 read-only tools]
 T --> P[(PostgreSQL)]
 T --> V[(Qdrant)]
 G --> E[Validate evidence] --> F[Python math] --> R[Report preview]
```

## First check

Use Python 3.12 and uv. Run `uv sync --frozen`, then `uv run pytest` and `uv run ruff check .`.
The initial check validates the fixture. Planned demo, traces, model runs and evaluation
results will be linked here once verified. No purchase order or messaging integration is active.
