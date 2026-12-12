# Open Landing Builder — Agent Instructions

This repository ships with a full operator skill in **`SKILL.md`**. Always read `SKILL.md` before running commands or calling the API.

## Quick Start for Coding Agents (Claude Code / Cursor / Antigravity)

1. **Read `SKILL.md`** for exact REST endpoints, `.env` keys, and operator workflows.
2. **Boot the app** with `./start.sh` (defaults to `http://localhost:8107`).
3. **Verify health** via `curl -s http://localhost:8107/api/health` and confirm `"status": "ok"`.
4. **Automate via the local API** (`POST /api/pages`, `POST /api/pages/{id}/publish`, `POST /api/experiments`, `GET /api/experiments/{id}/stats`, `POST /api/utm/build`, `PUT /api/settings`) instead of editing SQLite directly.
5. **Never hardcode secrets** in tracked files — persist API tokens only through `.env` or `PUT /api/settings`. Use `read_orders` scope only for Shopify attribution.
