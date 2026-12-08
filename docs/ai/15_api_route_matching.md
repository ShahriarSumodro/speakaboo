# Spec 15: App API Client Route Matching (`app/src/api/`)

## Purpose
Ensures every HTTP endpoint called by the app's API client matches a real route and schema on FastAPI `backend/routes/*.py`.

## Rules & Invariants
1. Every `/api/...` path written in `app/src/api/*.ts` must exist in `backend/routes/*.py` (checked by `scripts/check_docs.py`; `${...}` parts count as path parameters, query strings are added with `qs()` so paths stay checkable).
2. All calls go through `client.json / form / bytes` so the bearer token, the single 401 retry and readable error messages are the same everywhere.
