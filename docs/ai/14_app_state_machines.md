# Spec 14: App State Machines (`app/src/auth/index.tsx`, `app/app/practice/talk.tsx`)

## Purpose
Manages authentication/connectivity (`AuthProvider`) and turn lifecycle (`ConversationProvider`).

## Rules & Invariants
1. `AuthProvider` (`status`: `loading` -> `signedOut` | `ready`):
   - On start it loads the saved token, then `GET /api/auth/profile` + `/me`. If the server cannot confirm it, the learner is signed out (never silently kept in a broken state).
   - A guest signs in with a random `device_id` (`/api/auth/device`). `signUp` sends that `device_id` so the guest's progress becomes the account.
   - On any 401 the API client calls `onUnauthorized`: guests quietly re-register with their device id and the request is retried once; account holders are sent to the sign-in screen.
2. Free talk (`practice/talk.tsx`): pick a partner -> `/conversation/start` -> each turn records audio, posts it to `/conversation/turn`, shows the transcript + correction, then plays the reply (server audio, or the device voice as fallback so it is never silent).
