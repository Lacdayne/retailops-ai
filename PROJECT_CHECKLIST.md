# RetailOps milestones

The engineering demo uses synthetic data. The repository and evidence are private. Publication, CV submission and live external messaging are separate decisions.

| Milestone | State | Evidence |
| --- | --- | --- |
| Sprint 0 · Scope and environment | Verified | [Decision](docs/requirements.md), [questions](data/benchmark/demo.json), [CI](.github/workflows/ci.yml) |
| Sprint 1 · Reporting | Verified | [Sales view query](db/sales.sql), [exact arithmetic](backend/app/rules.py), [tests](tests/test_rules.py) |
| Sprint 2 · MCP and retrieval | Verified | [Discovery and access denial](evaluations/mcp.json), [policy](data/documents/replenish.md) |
| Sprint 3 · Agent demo | Verified locally and in a fresh private clone | [Gemini](evaluations/demo-gemini.json), [mock](evaluations/demo-mock.json), [walkthrough](docs/demo.mp4), [clean run](docs/reproduction.md) |
| Sprint 4 · Approval | Mock walkthrough, optional live adapter | [Approval and rejection](docs/approval.mp4), [state tests](tests/test_approval.py) |
| Sprint 5 · Evaluation and finance | Verified on fixed examples | [47 cases](evaluations/benchmark.json), [weekly reconciliation](evaluations/weekly.json) |
| Sprint 6 · Retrieval comparison | Verified on 12 labeled questions | [Rankings and date ablation](evaluations/retrieval.json) |
| Sprint 7 · Interface and monitoring | Local demo scope | [React UI](frontend/src/main.tsx), [screenshot](docs/demo.png), [browser checks](scripts/walkthrough.py) |
| Sprint 8 · BigQuery | Local export and budget guards tested | [Query](db/bigquery.sql), [runner](scripts/bigquery_check.py), [offline tests](tests/test_bigquery.py) |

## Agent upgrade · v0.2.0

[Four real Gemini turns](evaluations/loop-gemini.json) · [Conditional tool loop and seven-day memory](docs/agent-v2.md) · [Targeted correction](evaluations/recovery.json) · [Latest regression results](evaluations/v2-benchmark.json) · [Video](docs/agent.mp4)

## Open items

- Decide how to share the portfolio. Verify reviewer access in a signed-out browser before adding the link to a CV. No public release or external submission yet.
- The Lark test bot and send-as-app scope are configured. Live delivery still needs an authorized group and explicit approval of a real dispatch.
- BigQuery requires authorized ADC and an approved sandbox project for an actual comparison. No job ID, live reconciliation or hosted service exists.
- A production rollout would need individual identities, stronger isolation, data retention configuration and larger temporal evaluation sets. The 47-case fixture and 12 retrieval questions do not establish real-world accuracy.

[Guide in Vietnamese](docs/huong-dan.md) · [Technical results](docs/evidence.md) · [Interview notes](docs/interview-vi.md)
