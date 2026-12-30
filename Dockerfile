FROM python:3.12-slim AS python-base
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_SYSTEM_CERTS=true PYTHONDONTWRITEBYTECODE=1 PATH="/app/.venv/bin:$PATH" OPENBLAS_NUM_THREADS=1
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=proxy_ca \
    if [ -s /run/secrets/proxy_ca ]; then export SSL_CERT_FILE=/run/secrets/proxy_ca; fi && \
    uv sync --frozen --no-cache --no-install-project
RUN useradd --create-home retail && mkdir runtime && chown retail:retail runtime
COPY --chown=retail:retail . .
USER retail
CMD ["uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8410"]
RUN test -s /app/frontend/dist/index.html
