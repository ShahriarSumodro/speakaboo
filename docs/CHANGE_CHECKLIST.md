# Speakaboo — Change Checklist

Before committing any change:
- [ ] Does it obey layer boundaries? (`engine`/`models`/`repositories`/`providers` do not import `routes`; the app's `src/api`/`src/lib` do not import UI code)
- [ ] Are there zero mocks in non-test product code? (Mocks only in `tests/` or gated by `TEST_MODE=true`)
- [ ] Are all exceptions logged or surfaced? (No `except: pass` or `catch (_) {}`)
- [ ] If you added/changed a backend route or `ApiService` method, did you run `scripts/check_docs.py`?
- [ ] Did you add/update tests for the new or fixed behavior?
- [ ] Does `powershell -ExecutionPolicy Bypass -File scripts/verify_all.ps1` pass?
