# Production image (Railway). Unlike Dockerfile.dev, the code is copied in, not mounted.
FROM python:3.15-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/

# Compile to bytecode at build time (faster first requests); use this image's Python.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app
# Dependencies first, in their own layer: a code change doesn't reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY app app

ENV PATH="/app/.venv/bin:$PATH"
# Run as an unprivileged user, not root.
USER nobody
# Railway says which port to listen on in $PORT. 0.0.0.0 is IPv4, which Railway's private network
# has in environments created since October 2025 (older ones were IPv6 only).
CMD ["sh", "-c", "fastapi run app/main.py --host 0.0.0.0 --port ${PORT:-8000}"]
