# Stage 1: Build React + Puck + rrweb frontend and standalone tracker.js
FROM node:22-slim AS web-builder

WORKDIR /web
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund || npm install --no-audit --no-fund
COPY web/ ./
RUN npm run build

# Stage 2: Python 3.13 + uv runtime serving FastAPI + built SPA
FROM python:3.13-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml README.md LICENSE .python-version ./
COPY app ./app
RUN uv sync --no-dev

COPY --from=web-builder /web/dist ./web/dist

RUN mkdir -p /app/data

ENV PORT=8107
ENV FORWARDED_ALLOW_IPS="127.0.0.1,::1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,fc00::/7"

EXPOSE 8107

CMD ["sh", "-c", "exec uv run uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8107}"]
