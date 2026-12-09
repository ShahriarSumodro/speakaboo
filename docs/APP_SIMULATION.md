# Twenty learners use the whole app (2026-12-09)

`scripts/simulate_app.py` plays 20 different learners (`scripts/sim/app_learners.json`: the 15 from the voice simulations plus 5 more: someone who
misses days, a schoolteacher, a learner on a 1 GB data plan, a low-vision learner, a tutor) through the real API: all 90 days in order, listening,
reading, shadowing, vocabulary, mocks, progress. It uses no AI and no Groq quota; one learner takes about 10 seconds.

    python scripts/simulate_app.py --only a01          # one learner (reports in scripts/sim/out/app/)
    python scripts/simulate_app.py                     # all 20
    python scripts/sim/cluster_app.py                  # which problems are shared by how many learners
    powershell -File scripts/sim/restart_backend.ps1   # dev backend in owner testing mode, logging to scripts/sim/out/

Each learner has a level, a reading speed, a typing style ("careful", "sloppy", "fast") and how they answer (honestly, or by always picking the
longest option). Beyond the journey, a **lens** per learner (`scripts/sim/lenses.py`) measures what that person cares about from the real content,
screens or API: readability for beginners, taps before the first question, Bangla coverage, wording that talks down, accessibility, data size, the
streak, whether finishing a class is rewarded, whether their writing is kept. A finding has a code, so when one learner's problem is fixed the next
learner either no longer hits it or shows a new one (`cluster_app.py` counts learners per code).

## What it found and what was done
| Found | Fix |
|---|---|
| A correct answer typed with a full stop ("decision.", "5.5.") was marked wrong; three copies of the rule had drifted (course, listening, reading) | One shared rule, `engine/answer_norm.py`; `7` = `7.0`, `40 %` = `40%` |
| Finishing a class earned 0 XP and no streak, while one shadowing sentence earned 60 XP | XP once per question, +50 per finished class, streak counts; shadowing XP limited to 2 attempts per script per day |
| The 378 flashcard words of the course never reached the learner's word list; the list showed only the newest 100 | Finishing a class saves its words to Words to review; list shows all, with meaning, search and paging |
| No review of earlier days | Daily review (`GET /api/course/{id}/review`, `engine/course/review.py`) |
| Classes advertised at 63 h in total; counted from their content they are 25 h | `engine/course/timing.py` + `scripts/recompute_minutes.py`; a test fails when the advertised minutes drift |
| Onboarding asked only "Which IELTS?" (3 of 20 learners are not taking IELTS) | Onboarding asks what English is for and the learner's level; non-exam learners have no IELTS tab and a Practice hub led by speaking |
| 43 classes end with a writing task that was never marked or saved | Draft kept on the phone; `POST /api/course/check-writing` gives feedback (never a band) |
| 3 shadowing scripts; 4 speaking sets | 26 shadowing scripts (by level, a suggested one each day), 8 speaking sets |
| Shadowing endpoints trusted a `user_id` in the body and, for audio, needed no sign-in | Signed-in learner only |
| `delete_user_data` kept the learner's whole `course_answers` history | Deleted; a test scans every table for a deleted learner's rows |
| Rate limit counted per network address (many Bangladeshi users share one) and never forgot an address | Counted per signed-in learner (`engine/account/rate_limit.py`) |
| 33 classes where the longest multiple-choice option is the right one (picking it scores ~54%) | `scripts/lengthen_options.py` (AI + blind check); a ratchet test lets the count only go down |
| 1,114 of 1,758 answer explanations are under 6 words | `scripts/enrich_explanations.py` |
| Screen reader: unlabelled flip cards, steps, checklist; right/wrong by colour alone | Roles, labels, states; tick/cross on the progress dots and the options |
| Class screen: nothing said what a class earned; 8 taps before the first question | Recap shows XP, streak and words added; "Skip to practice"; recap offers more questions, daily review and "say it out loud with Theo/Zappo" about the class |

## Still open (needs the free AI quota, or authoring)
- `scripts/improve_content.ps1` runs the two AI content jobs one after the other. They are slow on the free tier (each class waits out per-minute limits)
  and the daily token allowance ran out after a few classes, so **33 classes still have guessable options and ~1,100 explanations are still thin**.
  Run it overnight; it resumes where it stopped. Lower `LONGEST_OPTION_CLASSES_STILL_TO_FIX` in `backend/tests/course/test_course.py` as classes are fixed.
- Listening: 4 tests. Mocks: 4 per track (Listening and Speaking are shared by Academic and General Training, as in the real exam). Word loops: 2 sets.
  These need new authored content (and, for listening, recorded audio via `scripts/build_listening_audio.py`).
- The course is an IELTS course. There is no everyday-English or job-interview course for learners who are not taking IELTS; they get Talk, Shadowing,
  Words and the daily review, and the IELTS course stays reachable from Practice.
- The learners' qualitative opinions (a reviewer reading real lessons) were not run: they need the AI quota. The measured findings above come from real use of the API.
