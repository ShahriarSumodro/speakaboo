# Book → App Content Pipeline

Goal: take a licensed 300-page book, turn it into paraphrased lessons with **2–3 question variants per question**,
and ship it as JSON. Serving that JSON costs **zero AI calls**. AI is only used (a) once, offline, to build the content,
and (b) live for marking speaking/writing and optional "explain differently".

## The format the app reads
```
backend/content/courses/<course_id>/
  course.json                 id, title, chapters[]
  topics/<topic_id>.json      blocks[] (rule/example/mistake/tip) + question_groups[] (3 variants each)
```
Validated by `backend/engine/course_store.py`. See `backend/content/courses/ielts_foundation_sample/` for a complete example.
Check any time with `python scripts/validate_content.py`.

## 5 steps (about 1–2 hours of your attention per book; the AI does the heavy lifting)
1. **Get text out of the PDF** — `pip install pymupdf`, then  
   `python pipeline/extract_pdf.py book1.pdf --out work/book1`  
   Scanned (picture-only) PDFs: run `ocrmypdf` first. Tell me if yours is scanned.
2. **Plan topics (the one manual step)** — `python pipeline/plan_topics.py init work/book1` writes `toc.json` from the PDF bookmarks.
   Open it, fix titles / page ranges / `skill`. One topic ≈ 2–8 book pages. Then `python pipeline/plan_topics.py chunk work/book1`.
3. **Generate** — start small and read it:  
   `python pipeline/generate.py work/book1 --course-id ielts_book1 --course-title "IELTS Book 1" --limit 3`  
   For each chunk the AI paraphrases the lesson, turns every book question into a group of 3 variants
   (a = paraphrase, b/c = new passage + same idea), then **blind-answers its own questions** and drops any variant whose key it disagrees with.
   Text sharing 8+ consecutive words with the book is rejected automatically.
4. **Validate** — `python scripts/validate_content.py` (exit code 1 if anything is invalid).
5. **Human review** — open the topic JSON (or Content Studio at `/studio`), fix anything odd, and only then set
   `"review_status": "teacher_checked"`. The app shows "Draft" for anything not reviewed.

## What to send me
Best → worst:
1. **The `work/<book>/` folder** after steps 1–2 (`pages.jsonl`, `toc.json`, `chunks/`). I can run steps 3–5 and fix problems.
2. The PDF itself plus a typed list of chapters with page numbers.
3. Pasted text of one chapter (good for tuning the prompts before doing the whole book).
Do **one chapter first**; the prompt in `backend/engine/content_generation.py` is easy to tune once we see real output.

## Practical advice
- **Quality model:** the default is whatever `LLM_MODEL` is in `.env` (Groq/qwen). For a 300-page book consider a stronger model for generation only
  (the brain is swappable in the AI Plug Room). Cost is tiny compared with what it saves.
- **Free-tier limits:** `generate.py` pauses 20 s between topics; a 300-page book (~80 topics) takes under an hour.
- **Listening books:** you need the audio script text; run `scripts/build_listening_audio.py` to make audio once.
- **Copyright:** you said you hold the rights. Paraphrasing is still enforced by the copy-guard so the app doesn't ship the book's exact wording, and `source_ref` keeps the page reference for your own audit.
- **More variants later:** raise variants per group by re-running with `--force` on weak topics, or hand-write extra variants in the JSON.


## No book yet? Original starter content
`python pipeline/seed_original.py work/core` writes 30 short topic briefs (our own words, general IELTS technique), then run
`pipeline/generate.py ... --course-id ielts_core_v1` and `pipeline/seed_original.py work/core --finish ielts_core_v1`.
The result is `ai_checked` (answer keys blind-checked by the AI) or `draft`; only a human sets `teacher_checked`.
