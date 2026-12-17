FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev

COPY src/ ./src/

EXPOSE 8080

CMD ["uv", "run", "uvicorn", "src.web.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
