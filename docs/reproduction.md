# Clean clone verification

A fresh authenticated clone of [cebecbd](https://github.com/Lacdayne/retailops-ai/commit/cebecbd2ce18f675ded2e3229fafd944d858c512) was checked on Linux with Python 3.12.14, uv 0.13.9, Node 24, Docker Compose, PostgreSQL 16 and Qdrant 1.15.5. The first local clone at `9625912` exposed a missing Docker test fixture. Explicitly including `evaluations/demo-mock.json` resolved the ten setup errors.

The clean run used an isolated project and loopback port 8419 to avoid the existing demo. Network credentials were empty for the model. The managed build supplied a proxy trust certificate as a temporary BuildKit mount, omitted on a network using normal public certificates.

```bash
export COMPOSE_PROJECT_NAME=retailops-clean LLM_MODE=mock GEMINI_API_KEY="" API_PORT=8419
git clone https://github.com/Lacdayne/retailops-ai.git clone-clean
cd clone-clean
python3 scripts/init_env.py
uv sync --frozen --python 3.12
uv run python -m scripts.model
npm ci --prefix frontend --no-fund --no-audit
npm run --prefix frontend build
docker build --secret id=proxy_ca,src="$CODEX_PROXY_CERT" -t retailops-local .
docker compose --profile setup run --rm setup
docker compose up -d --wait api
docker compose exec -T api python -m pytest -q
uv run --env-file .env python -m scripts.demo --port 8419
curl -fsS http://127.0.0.1:8419/ | wc -c
docker compose down
```

| Check | Observed result |
| --- | --- |
| Verified downloads | Pinned tokenizer and model SHA-256 matched |
| Seed and ingest | Two stores, eight SKUs per store, five indexed sections |
| Health | All three containers healthy |
| In-container tests | 61 passed in 20.23 seconds. The unprivileged user could not write the pytest cache in /app. The README disables that cache. |
| Policy · mock | Passed in 5,561.3 ms including cold start |
| Stock · mock | Passed in 63.0 ms |
| Risk · mock | Passed in 96.8 ms |
| HTTP root | 708,529-byte self-contained HTML |
| Shutdown | Project containers and networks stopped and removed |

The [actual Gemini results](../evaluations/demo-gemini.json) were captured separately. GitHub Actions exercises the mock path and frontend build without a Gemini key.
