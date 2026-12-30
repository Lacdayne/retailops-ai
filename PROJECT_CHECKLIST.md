# RetailOps milestones

The engineering demo uses synthetic data. The source and [read-only demo](https://lacdayne.github.io/retailops-ai/) are public. Only redacted evidence is included. The authenticated backend remains local.

| Milestone | State | Evidence |
| --- | --- | --- |
| Sprint 0 · Scope and environment | Verified | [Decision](docs/requirements.md), [questions](data/benchmark/demo.json), [CI](.github/workflows/ci.yml) |
| Sprint 1 · Reporting | Verified | [Sales view query](db/sales.sql), [exact arithmetic](backend/app/rules.py), [tests](tests/test_rules.py) |
| Sprint 2 · MCP and retrieval | Verified | [Discovery and access denial](evaluations/mcp.json), [policy](data/documents/replenish.md) |
| Sprint 3 · Agent demo | Verified locally and in a fresh private clone | [Gemini](evaluations/demo-gemini.json), [mock](evaluations/demo-mock.json), [walkthrough](docs/demo.mp4), [clean run](docs/reproduction.md) |
| Sprint 4 · Approval | One live sandbox message acknowledged | [Redacted receipt](evaluations/lark-sandbox.json), [mock approval and rejection](docs/approval.mp4), [state tests](tests/test_approval.py) |
| Sprint 5 · Evaluation and finance | 107 scenarios, 2,940-order scale check | [Original](evaluations/v3-benchmark.json), [dialogs](evaluations/dialogs.json), [finance](evaluations/finance.json), [scale](evaluations/finance-scale.json) |
| Sprint 6 · Retrieval comparison | Verified on 12 labeled questions | [Rankings and date ablation](evaluations/retrieval.json) |
| Sprint 7 · Interface and monitoring | Four roles, four viewport widths | [Finance](docs/finance.png),  [React UI](frontend/src/main.tsx), [screenshot](docs/demo.png), [browser checks](scripts/walkthrough.py) |
| Sprint 8 · Private deployment | 13 HTTPS checks on Codex Cloud, loopback only | [Smoke](evaluations/private-smoke.json), [stop and rollback](docs/private-demo.md) |
| Sprint 8 · BigQuery | Live query matched 8/8 SKUs and 106 units, 0 bytes billed | [Redacted receipt](evaluations/bigquery.json), [Query](db/bigquery.sql), [runner](scripts/bigquery_check.py), [local replay](tests/test_bigquery.py) |

## Public portfolio

[GitHub Pages](https://lacdayne.github.io/retailops-ai/) · [Deployment](https://github.com/Lacdayne/retailops-ai/actions/runs/52768775881) · [Public build checks](frontend/pages.mjs)

The dashboard, approval video and walkthrough were fetched without authentication and matched the deployed files byte for byte.

## Version 0.3.0

[Walkthrough](docs/portfolio.mp4) · [Measured results](docs/release-v3.md) · [Interview and CV material](docs/portfolio-vi.md)

## Agent upgrade · v0.2.0

[Four real Gemini turns](evaluations/loop-gemini.json) · [Conditional tool loop and seven-day memory](docs/agent-v2.md) · [Targeted correction](evaluations/recovery.json) · [Latest regression results](evaluations/v2-benchmark.json) · [Video](docs/agent.mp4)

## Open items

- Check the final PDF links and personal details before submitting a CV. No application has been sent.
- A production rollout would need individual identities, stronger isolation, data retention configuration and larger temporal evaluation sets. The 107 labelled cases and 12 retrieval questions do not establish real-world accuracy.

[Guide in Vietnamese](docs/huong-dan.md) · [Technical results](docs/evidence.md) · [Interview notes](docs/interview-vi.md)
