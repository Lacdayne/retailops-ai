# Private HTTPS rehearsal

This deployment targets a dedicated Linux Cloud computer. It uses the same Docker image as the local app with a self-signed certificate pinned by the test client. Only the host can reach the TLS listener. No public URL, managed hosting, external model, Lark dispatch or billing change is needed. The replay HTML contains synthetic data and can be viewed without a token. The API requires a demo identity to query or approve anything.

## Start

Prepare the pinned model, Python dependencies and frontend as described in the README. Use Docker Compose 2.24.4 or newer, OpenSSL and a directory owned by UID 1000 to match the unprivileged container user. Run from the repository root with the four role variables and two database password variables unset in the shell. Use a new project name for a new database. The setup step resets that project's synthetic tables.

```bash
mkdir -p runtime/private
(
  cd runtime/private
  umask 077
  python3 ../../scripts/init_env.py
  openssl req -x509 -newkey rsa:2048 -nodes -keyout server.key -out server.crt \
    -days 7 -subj /CN=localhost -addext 'subjectAltName=IP:127.0.0.1,DNS:localhost'
)
docker build -t retailops-demo:0.3.0 .
private_stack() {
  docker compose -p retailops-v03 --env-file runtime/private/.env \
    -f compose.yaml -f compose.private.yaml "$@"
}
private_stack --profile setup run --rm setup
private_stack up -d --no-build --wait api
uv run python -m scripts.private_smoke
private_stack ps
```

The smoke test verifies the certificate using only the public certificate file and checks the local build against the served HTML. The [results](../evaluations/private-smoke.json) also cover anonymous access, forbidden roles, cross-store access, the May pack size, weekly totals and a six-row risk report. It never submits or delivers a draft. A fresh certificate is needed after seven days. Recreate the API after renewing it. Do not share the private key, local role tokens or SQLite files.

## Scope and limits

- Docker publishes the API only on 127.0.0.1 port 8443. PostgreSQL and Qdrant have no host mapping. The MCP server uses stdio. The API uses a read-only root filesystem and a writable ledger volume.
- Compose requests two CPUs, 3 GiB and 192 processes for the API. The database and vector store each request 448 MiB. Host enforcement depends on the Docker runtime. Container logs rotate at 4 MiB with two files per service. The report ledger prunes records after 30 days and conversation slots expire after seven days on subsequent access.
- This is a temporary private exercise on an existing computer. It has no automatic restarts or recurring jobs. The host's own usage policies still apply. Demo roles represent individual test credentials, unsuitable for shared production identities.
- The smoke run is separate from the earlier one-off authorized Lark test. Only mock planner and mock delivery are enabled here. No deployment to the user's Google project was performed.

## Stop or roll back

Use `private_stack down` to stop the rehearsal while preserving its named volumes. Stop an older instance before binding the same port. Record the existing image ID with `docker image inspect retailops-demo:0.3.0 --format '{{.Id}}'` before replacing it. Retain it with a distinct local tag such as `retailops-demo:previous`. To revert a compatible API image, use `DEMO_IMAGE=retailops-demo:previous private_stack up -d --no-build --wait api`, restore the matching frontend build and rerun the smoke test. For schema changes, use a separate Compose project and retain the previous volumes. Never reseed an existing ledger or database as a rollback.
