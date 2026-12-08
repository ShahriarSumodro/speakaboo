# Spec 15: App API Client Route Matching (`app/lib/core/api/`)

## Purpose
Ensures every HTTP endpoint called by Flutter `ApiService` matches a real route and schema on FastAPI `backend/routes/*.py`.

## Rules & Invariants
1. Every URL constructed in `ApiService` must exist in `backend/routes/*.py` with matching HTTP method and path parameter placement.
2. `ApiService` is one class in `api_service.dart` (HTTP plumbing, auth retry); each area's calls live in a `part` file as an extension (`course_api.dart`, `ielts_api.dart`, ...). `scripts/check_docs.py` checks every URL in all of them.
