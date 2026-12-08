# The Speakaboo 90-Day IELTS Book: Plan

Status: **all 90 days are written** (Days 1–14 reviewed by the owner; Days 15–90 written on the owner's instruction "generate the whole 90 days"). Days 15–90 are `draft` until their answer keys are blind-checked (`scripts/check_answer_keys.py`); only a human sets `teacher_checked`.
Source: only lessons Speakaboo writes itself (the 30 `ielts_core_v1` topics, upgraded, plus new ones). No third-party book text.

## 1. The goal

A learner who finishes the 90 days should feel they have **read and finished a whole book**, not used an app for a while.
That means:
- a clear start, middle and end (Parts and Chapters, like a printed book);
- every day is one "page" that follows from the last one and points to the next;
- the learner ends with something they keep: their own **notebook** of 90 rule cards, written in plain words with Bangla;
- the last day closes the book: final mock, the band trend since Day 1, and a "Book complete" certificate.

## 2. The learning psychology behind it

| Principle | What it means here |
|---|---|
| One new idea per day | Each day teaches exactly one thing. Cognitive load stays low; the day takes 25–30 minutes. |
| Early wins | Week 1 is designed for about 80% correct answers. Confidence first, difficulty later. |
| Worked example, then guided, then independent | Every lesson shows a model, then a half-done task, then the learner's own task. |
| Spaced recall | Each day opens with 3 quick questions from 1, 3 and 7 days earlier (unseen question variants). |
| Interleaving | Each week rotates through all four skills. Day 6 of every week mixes them around one theme. |
| Three ways to explain | Every lesson exists as a step-by-step rule, a real-life scenario and a wrong-vs-right contrast. The app learns which works for each learner. |
| Visible progress | Pages read, chapters closed, and a band trend at every checkpoint. |
| Curiosity hook | Each day ends with one line about tomorrow, so the learner wants to turn the page. |
| No guilt for missed days | The plan counts pages, not calendar days. A missed day does not break the book; the learner continues from their page. |
| A familiar cast | Speakaboo's characters (Rafi, Tania, Professor Anika, Examiner Tariq) appear in the scenario explanations, so the book feels like one story. Rafi is also preparing for IELTS and moves through the book with the learner. |

## 3. How one day works (one "page")

Matches the app's existing daily loop (Recall → Learn → Practise → Produce → Fix → Reflect).

| Step | Minutes | What happens | AI cost |
|---|---|---|---|
| Recall | 3 | 3 questions from days N-1, N-3, N-7 | none |
| Learn | 8 | The lesson, in the learner's best style; "Explain differently" switches style | none |
| Practise | 8 | 4–6 auto-marked questions (one variant per question group) | none |
| Produce | 5 | One short speaking or writing task | 1 AI mark (fits the free daily quota) |
| Fix | 1 | The one mistake to fix tomorrow | none |
| Reflect | 1 | Confidence 1–5, today's notebook card, tomorrow's hook | none |

Checkpoint days (every Day 7) take about 20 minutes. Mock days in the last week take 60–90 minutes and are announced a week ahead.

## 4. The whole book: 6 Parts, 12 Chapters, Exam Week

Every chapter is one week with the same rhythm:
**Day 1 Listening · Day 2 Reading · Day 3 Writing · Day 4 Speaking · Day 5 Language · Day 6 Mixed · Day 7 Checkpoint.**
(Week 1 is the exception: it is the orientation week.)

| Part | Chapter | Days | Listening | Reading | Writing | Speaking | Language |
|---|---|---|---|---|---|---|---|
| 1 Foundations | 1 Know the exam | 1–7 | Hearing paraphrased answers | Skim, then scan | Task 1 vs Task 2, first sentence | Part 1: answer, reason, example | Paraphrasing (Day 2) |
| | 2 Accuracy basics | 8–14 | Spelling, numbers, plurals | True / False / Not Given | Task 1 overview | Part 2: tell a story | Tenses for time |
| 2 Accuracy | 3 Details that score | 15–21 | Form and table completion | Sentence completion | Task 1: describing change | Part 1 topics: home, work, study | Subject-verb agreement |
| | 4 Seeing the shape | 22–28 | Maps and plans | Matching headings | Task 1: comparisons | Word stress and chunking | Articles |
| 3 Range | 5 Saying more | 29–35 | Multiple-choice distractors | Multiple-choice traps | Task 1: pie charts and tables | Part 2: people and places | Collocations |
| | 6 Structure and flow | 36–42 | Lectures and signposts | Matching information | Task 1: processes and maps | When you are stuck | Complex sentences |
| 4 Ideas and argument | 7 Having an opinion | 43–49 | Discussions (Section 3) | Yes / No / Not Given | Task 2: essay types | Part 3: developing ideas | Conditionals for opinions |
| | 8 Building an argument | 50–56 | Following an argument | Summary completion | Task 2: body paragraphs | Part 3: then vs now | Linking without overdoing it |
| 5 Speed and stamina | 9 Against the clock | 57–63 | Sections 1–2 timed | Passage 1 timed | Task 2: intro and conclusion in time | Full Part 2 with 1-minute prep | Topic words: education, work |
| | 10 Full sections | 64–70 | Sections 3–4 timed | Passages 2–3 timed | Task 1 in 20 minutes | Full speaking test | Topic words: environment, technology |
| 6 Mastery | 11 Your weakness week | 71–77 | Chosen from the learner's mistakes (grammar, vocabulary, coherence or task), with a full timed Task 2 | | | | |
| | 12 From 6 to 7 | 78–84 | Precise words, accurate complex grammar, deeper task answers, natural speech | | | | |
| Finale | Exam Week | 85–90 | 85 mock: Listening and Reading · 86 mock: Writing and Speaking · 87 fix the mock mistakes · 88 exam-day plan · 89 light review of the notebook · 90 **Book complete** | | | | |

Checkpoint days: 7, 14, 21, … 84. The end of each Part (Days 14, 28, 42, 56, 70) is a bigger checkpoint with a short mock and a band trend snapshot.

### Content needed for the whole book
- About 60 lesson days. Reuse about 25 of the 30 `ielts_core_v1` topics (upgraded to three styles and 3+ question groups); write about 35 new ones.
- 12 mixed days (one theme across four skills each), 12 checkpoints (built from earlier questions' unseen variants, so no new writing needed), 6 exam-week days.
- Listening days need audio made once with `scripts/build_listening_audio.py`.
- Everything ships as `ai_checked` or `draft`. Only a human sets `teacher_checked`.

## 5. Which 14 days first: Days 1–14 (Part 1)

Recommended over any later stretch because:
- every new learner reads these first, so they decide Day-1 and Day-7 retention;
- they show the full weekly rhythm twice, with two checkpoints, so the owner can judge the whole design;
- they cover all four skills and end at a natural milestone ("Part 1 complete").

## 6. Days 1–14, as built (Part 1: Foundations)

**Built** in `backend/content/courses/ielts_journey_v1/` (one JSON file per day). Owner change on 2026-12-08: the introduction gets **two full classes** (Days 1 and 2), and each day is a full class, like an offline class of 35–45 minutes.

### How every class runs (the app's Class screen)
1. **Welcome**: the day, the title (English and Bangla), the minutes, and "By the end of this class you can ...".
2. **Warm-up**: a think-first question with a reveal.
3. **Lesson**: three versions to choose from: *Step by step*, *Real-life story* (with Rafi, Tania, Professor Anika and Examiner Tariq), and *Wrong vs right*. There is a Bangla on/off switch and **Listen to this lesson**, which reads it aloud on the phone.
4. **Worked example**: a model answer and why it works, step by step.
5. **Try it with help**: three guided items, each with a hint and an answer to check.
6. **Key words**: flip cards with a Bangla meaning.
7. **Practice**: 5 or more marked question groups, 3 variants each. Listening items are read aloud on the phone, and the script is shown only after answering.
8. **Your turn**: speak (record, then transcribe) or write, then a self-check list and a model answer. Full Speaking answers on Days 2, 6, 12 and 14 can get an AI band estimate, using 1 daily mark.
9. **Recap**: the notebook card (English and Bangla) and tomorrow's hook.

### The 14 days

| Day | Chapter | Kind | Class | Your turn |
|---|---|---|---|---|
| 1 | 1 Know the exam | lesson | How IELTS works: the map of the exam | Speak: why you take IELTS (self-check) |
| 2 | 1 | lesson | How IELTS is scored, and your 90-day plan | Speak Part 1: your starting point (AI band estimate) |
| 3 | 1 | lesson | Paraphrasing: the master skill | Write: paraphrase two exam questions |
| 4 | 1 | lesson | Listening: catching the answer in other words | Speak: a voicemail with a correction |
| 5 | 1 | lesson | Reading: skim first, then scan | Write: the main idea in one sentence |
| 6 | 1 | lesson | Speaking Part 1: answer, reason, example | Speak Part 1: three questions (AI band estimate) |
| 7 | 1 | checkpoint | Checkpoint 1: 10 groups on Days 1–6, chapter summary | Write: reflection |
| 8 | 2 Accuracy basics | lesson | Writing: two tasks, and your first sentence | Write: a Task 1 and a Task 2 introduction |
| 9 | 2 | lesson | Listening: spelling, numbers and plurals | Speak: spell your name, address and number |
| 10 | 2 | lesson | Reading: True, False or Not Given | Write: explain an NG and a FALSE answer |
| 11 | 2 | lesson | Writing: the Task 1 overview | Write: an overview for river-route data |
| 12 | 2 | lesson | Speaking Part 2: telling a two-minute story | Speak Part 2: a journey (1 min prep, AI band estimate) |
| 13 | 2 | mixed | Tenses for time, practised on Transport in Dhaka across all four skills | Write: your commute in four tenses |
| 14 | 2 | checkpoint | Checkpoint 2: Part 1 complete (mini mock + 12-line summary) | Speak Part 2: a place you like (AI band estimate) |

Totals: 14 classes, 85 question groups, 255 variants, 3 teaching styles for every lesson day, 14 notebook cards.

### Answer-key check (2026-12-08)
A second AI answered every question without seeing the key. It agreed on all of Days 1, 3–6 and 8–13 (marked `ai_checked`). On Days 2, 7 and 14 it disagreed 5 times. Each time the key is right and the checking AI was wrong: it did not know the IELTS rounding rule (.25 rounds up to .5, .75 rounds up to the next band) and it thought Listening is played twice. Those 3 days stay `draft` until a person reviews them. Only a human sets `teacher_checked`.

## 7. What changes in the app (to build after approval)

- **Course:** a new course `ielts_90_v1`: 12 chapters plus Exam Week, in book order.
- **Roadmap file:** `roadmap.json` lists each day: its kind (lesson, mixed, checkpoint, mock), its topic, which earlier days to recall from, the produce task and the hook. The roadmap endpoint reads this file when it exists. Courses without a roadmap file keep the current one-topic-a-day plan.
- **Topic additions:** `can_do`, `notebook_card` (rule plus Bangla line) and `hook`.
- **Screens:** the roadmap shows Parts and Chapters, "page N of 90", chapter opener and closer pages, and the notebook.

## 8. Decisions for the owner

1. Overall shape (6 Parts, weekly rhythm, Exam Week): **approved** (2026-12-08).
2. Days 1–14 content: **built; waiting for owner review** (open the app: Today → Start Day 1).
3. Free vs paid: **approved** (2026-12-08). Part 1 (Days 1–14) is free; the IELTS Pass is offered at "Part 1 complete" on Day 14.


## 9. Days 15–90, as built

Every lesson day has the same class shape as Days 1–14 (warm-up, three teaching styles, worked example, guided help, key words, practice, your turn, recap). Lesson and mixed days have 6 question groups of 3 variants; checkpoints have 8 to 10 groups. Days 15 to 90 need the IELTS Pass.

| Chapter | Days | Mon–Sun rhythm (L, R, W, S, Language, Mixed, Checkpoint) |
|---|---|---|
| 3 Details that score | 15–21 | Form and table completion · Sentence completion · Task 1 describing change · Part 1 home/work/study · Subject-verb agreement · Mixed: Health · Checkpoint 3 |
| 4 Seeing the shape | 22–28 | Maps and plans · Matching headings · Task 1 comparisons · Word stress and chunking · Articles · Mixed: Cities and housing · Checkpoint 4 (Part 2 ends) |
| 5 Saying more | 29–35 | MCQ distractors · MCQ traps · Pie charts and tables · Part 2 people and places · Collocations · Mixed: Travel · Checkpoint 5 |
| 6 Structure and flow | 36–42 | Lectures and signposts · Matching information · Processes and maps · When you are stuck · Complex sentences · Mixed: Media · Checkpoint 6 (Part 3 ends) |
| 7 Having an opinion | 43–49 | Discussions (Section 3) · Yes/No/Not Given · Task 2 essay types · Part 3 developing ideas · Conditionals · Mixed: Family and society · Checkpoint 7 |
| 8 Building an argument | 50–56 | Following an argument · Summary completion · Body paragraphs · Then vs now · Linking without overdoing it · Mixed: Money · Checkpoint 8 (Part 4 ends) |
| 9 Against the clock | 57–63 | Sections 1–2 timed · Passage 1 timed · Intro and conclusion in time · Full Part 2 · Education and work words · Mixed: Education and work · Checkpoint 9 |
| 10 Full sections | 64–70 | Sections 3–4 timed · Passages 2–3 timed · Task 1 in 20 minutes · Full Speaking test · Environment and technology words · Mixed · Checkpoint 10 (Part 5 ends) |
| 11 Your weakness week | 71–77 | Diagnose errors · Grammar repair · Vocabulary repair · General Training letters · Coherence and task repair · Fluency and pronunciation repair (for Bangla speakers) · Checkpoint 11 |
| 12 From 6 to 7 | 78–84 | Precise vocabulary · Accurate complex grammar · Deeper Task 2 ideas · Natural speech · Hard Reading types · Fast Listening and accents · Checkpoint 12 |
| 13 Exam Week | 85–90 | Mock 1 (Listening, Reading) · Mock 2 (Writing, Speaking) · Fix your mock mistakes · Exam-day plan · Light notebook review · **Book complete** |

Totals: 90 classes, about 1,760 question variants, 90 notebook cards. Several lessons say "use Practice → Mocks / Speaking" for the full-length timed tests that the AI marks.
