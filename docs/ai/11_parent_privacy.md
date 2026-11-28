# Spec 11: Privacy & Data Portability (`backend/routes/privacy.py`)

## Purpose
Provides learner privacy policy, data export, and full user data purge for 16+ learners. (Child/parent dashboard routes retired in Speakaboo v4 without deleting stored DB rows.)

## Rules & Invariants
1. `/api/privacy/export/{user_id}` and `DELETE /api/privacy/user/{user_id}` require `get_current_user_id` AND `verify_user_access(current_user_id, user_id)`.
2. `export_user_data` explicitly sets `raw_audio_stored: False` and exports user, profile, progress, vocabulary, summary, and safety flags.
3. `delete_user_account_and_data` purges all user-scoped tables via `repo.delete_user_data(user_id)`.
