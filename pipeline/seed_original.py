"""Create the work folder for an ORIGINAL (not book-derived) starter course from short topic briefs.

Each brief is written by us (general IELTS technique, no third-party text), so there is nothing to copy.
It feeds the normal generator (pipeline/generate.py), which writes lesson blocks + question variants and
blind-checks its own answer keys (review_status becomes `ai_checked`; only a human sets `teacher_checked`).

Usage:
  python pipeline/seed_original.py work/core            # writes toc.json + chunks/
  python pipeline/generate.py work/core --course-id ielts_core_v1 --course-title "IELTS Core Skills" --limit 3
  python pipeline/seed_original.py work/core --finish ielts_core_v1   # tags focus + source_ref on generated topics
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

CHAPTERS = {
    "ch1-reading": "Reading skills",
    "ch2-listening": "Listening skills",
    "ch3-writing": "Writing skills",
    "ch4-speaking": "Speaking skills",
    "ch5-language": "Grammar and vocabulary for IELTS",
}

# (topic_id, chapter, skill, title, focus tags, brief)
TOPICS = [
    ("matching-headings", "ch1-reading", "reading", "Matching Headings", [],
     "Teach how to match paragraph headings: read the first and last sentences, find the paragraph's main idea (not a detail), "
     "beware headings that mention words from the paragraph but a different idea. Questions: choose the best heading for a short paragraph (mcq)."),
    ("sentence-completion", "ch1-reading", "reading", "Sentence Completion", [],
     "Teach sentence completion: word limit rules (NO MORE THAN TWO WORDS), copy spelling exactly from the passage, check grammar fits the gap, "
     "answers follow passage order. Questions: fill the gap from a short passage (fill)."),
    ("mcq-traps-reading", "ch1-reading", "reading", "Multiple Choice Traps", [],
     "Teach multiple choice reading traps: options that repeat passage words but change the meaning, extreme words (always, never, all), "
     "options true in the passage but not answering the question. Questions: pick the correct option for a short passage (mcq)."),
    ("matching-information", "ch1-reading", "reading", "Matching Information to Paragraphs", [],
     "Teach matching information: the statement is a paraphrase, not the same words; the same paragraph letter may be used twice or not at all; "
     "scan for ideas not keywords. Questions: which paragraph contains the information (mcq with options A, B, C)."),
    ("summary-completion", "ch1-reading", "reading", "Summary Completion", [],
     "Teach summary completion: predict the part of speech for each gap, find the section of text the summary covers, paraphrase awareness. "
     "Questions: fill a gap in a short summary from a short passage (fill)."),
    ("scanning-numbers-names", "ch1-reading", "reading", "Scanning for Names, Dates and Numbers", [],
     "Teach scanning for capital letters, dates and numbers, and checking the words around them so you do not pick a distracting number. "
     "Questions: find the date or figure in a short passage (fill, mcq)."),
    ("note-completion-listening", "ch2-listening", "listening", "Note Completion in Listening", [],
     "Teach note completion: read the notes before the audio, predict the type of word, expect spelling of names and numbers to be checked, "
     "listen for correction phrases. Questions: short transcript-style passage with a gap (fill)."),
    ("distractors-listening", "ch2-listening", "listening", "Distractors and Self-Correction", [],
     "Teach how speakers change their mind ('Actually, make it Thursday', 'No, wait'): the final answer is what counts. "
     "Questions: short dialogue passage; choose the final decision (mcq)."),
    ("map-labelling", "ch2-listening", "listening", "Map and Plan Labelling", [],
     "Teach map labelling: find the starting point, direction words (opposite, next to, behind, on the left), follow the speaker in order. "
     "Questions: a described route in text; choose the correct location (mcq)."),
    ("signpost-language", "ch2-listening", "listening", "Signpost Language in Lectures", [],
     "Teach signpost phrases (firstly, however, in contrast, to sum up) that tell you an answer is coming or the speaker is changing direction. "
     "Questions: identify what a signpost phrase tells the listener (mcq)."),
    ("spelling-and-numbers", "ch2-listening", "listening", "Spelling, Numbers and Plurals", [],
     "Teach common listening answer mistakes: letter names (E vs I), 15 vs 50, singular vs plural, missing -s. "
     "Questions: choose the correct written form after a short spoken-style transcript (mcq, fill)."),
    ("task1-overview", "ch3-writing", "writing", "Task 1: Writing the Overview", ["task", "coherence"],
     "Teach the Task 1 overview sentence: state the main trend or biggest difference without numbers, place it after the introduction, "
     "never copy the question. Questions: choose the best overview for a described chart (mcq)."),
    ("task1-comparison-language", "ch3-writing", "writing", "Task 1: Language of Comparison and Change", ["vocabulary"],
     "Teach Task 1 language: rose sharply, fell slightly, remained stable, twice as high as, the highest proportion. Correct prepositions "
     "(increased from X to Y, an increase of Z). Questions: choose or complete the correct phrase (mcq, fill)."),
    ("task2-paragraph-structure", "ch3-writing", "writing", "Task 2: Body Paragraph Structure", ["coherence", "task"],
     "Teach the PEEL body paragraph: Point, Explain, Example, Link. One main idea per paragraph. "
     "Questions: choose the sentence that best completes a paragraph, or identify the missing part (mcq)."),
    ("task2-essay-types", "ch3-writing", "writing", "Task 2: Recognising the Essay Type", ["task"],
     "Teach the four Task 2 question types (opinion, discussion, problem-solution, two-part) and what each demands, "
     "so the answer addresses every part of the question. Questions: identify the essay type from a question (mcq)."),
    ("cohesive-devices", "ch3-writing", "writing", "Linking Ideas Without Overusing Connectors", ["coherence"],
     "Teach cohesion: reference words (this, these, such), logical connectors used accurately (however, therefore), and avoiding mechanical "
     "overuse of 'Firstly, Secondly'. Questions: choose the best link for a pair of sentences (mcq, fill)."),
    ("paraphrasing-skills", "ch3-writing", "writing", "Paraphrasing the Question", ["vocabulary"],
     "Teach paraphrasing: synonyms, changing word class, changing structure, keeping meaning exactly; avoid changing key terms that have no synonym. "
     "Questions: choose the best paraphrase of a sentence (mcq)."),
    ("part1-extend-answers", "ch4-speaking", "speaking", "Part 1: Extending Short Answers", ["coherence"],
     "Teach Part 1: answer directly, then add a reason or example in 2-3 sentences. Avoid one-word answers and avoid memorised scripts. "
     "Questions: choose the best extended answer (mcq)."),
    ("part2-story-structure", "ch4-speaking", "speaking", "Part 2: Telling the Story", ["coherence"],
     "Teach Part 2 structure: use the cue card bullets as a skeleton, use past tenses for stories, speak for the full time, add feelings and a conclusion. "
     "Questions: order or choose the best next sentence in a talk (mcq)."),
    ("part3-develop-ideas", "ch4-speaking", "speaking", "Part 3: Developing Abstract Ideas", ["coherence", "vocabulary"],
     "Teach Part 3: give an opinion, give a reason, compare past/present or groups of people, speculate ('might', 'would'). "
     "Questions: choose the most developed answer (mcq)."),
    ("fillers-and-self-correction", "ch4-speaking", "speaking", "Natural Fillers and Self-Correction", ["coherence"],
     "Teach natural ways to buy time ('That's an interesting question', 'Let me think') and to self-correct without panic; "
     "avoid overusing 'um' and silent pauses. Questions: choose the most natural phrase for a situation (mcq)."),
    ("when-you-are-stuck", "ch4-speaking", "speaking", "What to Do When You Don't Know a Word", ["vocabulary"],
     "Teach circumlocution: describe the word ('the thing you use to...'), use a general word plus detail, keep going rather than stop. "
     "Questions: choose the best way to describe a forgotten word (mcq)."),
    ("tenses-for-task1", "ch5-language", "grammar", "Tenses for Describing Data", ["grammar"],
     "Teach tense choice in Task 1: past simple for past years, present perfect for change up to now, future forms for predictions, "
     "present simple for a map or process. Questions: choose or fill the correct tense (mcq, fill)."),
    ("articles-a-an-the", "ch5-language", "grammar", "Articles: a, an, the or nothing", ["grammar"],
     "Teach articles: first mention vs known thing, uncountable and plural general nouns take no article, the + superlative, the + unique things. "
     "Questions: choose the correct article for a gap (mcq, fill)."),
    ("prepositions-time-place", "ch5-language", "grammar", "Prepositions of Time and Place", ["grammar"],
     "Teach in/on/at for time and place, plus dependent prepositions (depend on, interested in, different from, responsible for). "
     "Questions: choose the correct preposition (mcq, fill)."),
    ("subject-verb-agreement", "ch5-language", "grammar", "Subject-Verb Agreement", ["grammar"],
     "Teach agreement: singular/plural subjects, 'a number of' vs 'the number of', uncountable nouns, subjects separated from the verb by a phrase. "
     "Questions: choose the correct verb form (mcq, fill)."),
    ("complex-sentences", "ch5-language", "grammar", "Building Complex Sentences", ["grammar"],
     "Teach complex sentences: although / while / whereas, relative clauses (who, which, where), and -ing clauses, with correct punctuation; "
     "avoid comma splices. Questions: choose the correct combined sentence (mcq)."),
    ("conditionals", "ch5-language", "grammar", "Conditionals for Opinions and Speculation", ["grammar"],
     "Teach first, second and third conditionals and when each is natural in IELTS Speaking Part 3 and Writing Task 2. "
     "Questions: choose or fill the correct verb forms (mcq, fill)."),
    ("collocations", "ch5-language", "vocabulary", "Collocations That Sound Natural", ["vocabulary"],
     "Teach common collocations (make a decision, do research, heavy traffic, raise awareness, pose a threat); wrong collocations are a common "
     "Lexical Resource error. Questions: choose the natural word partner (mcq, fill)."),
    ("topic-vocabulary-environment", "ch5-language", "vocabulary", "Topic Vocabulary: Environment and Technology", ["vocabulary"],
     "Teach accurate topic vocabulary (renewable energy, carbon emissions, deforestation, artificial intelligence, automation) with correct word forms "
     "and without forcing rare words. Questions: choose the word that fits the sentence (mcq, fill)."),
]


def seed(work: Path) -> None:
    (work / "chunks").mkdir(parents=True, exist_ok=True)
    toc = []
    for tid, ch, skill, title, _focus, brief in TOPICS:
        toc.append({
            "topic_id": tid, "chapter_id": ch, "chapter_title": CHAPTERS[ch], "title": title,
            "skill": skill, "start_page": 0, "end_page": 0,
        })
        (work / "chunks" / f"{tid}.txt").write_text(
            f"Write an ORIGINAL IELTS lesson titled '{title}'. Use your own examples and wording.\n{brief}\n"
            "Target learners: Bangladeshi adults aiming for IELTS band 6-7.5. Include 3-4 lesson blocks (rule, example, mistake, tip) "
            "and 2-3 question groups with 3 variants each.\n",
            encoding="utf-8",
        )
    (work / "toc.json").write_text(json.dumps(toc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(toc)} topic briefs to {work}")


def finish(course_id: str) -> None:
    from backend.engine.course_store import COURSES_ROOT

    focus = {t[0]: t[4] for t in TOPICS}
    topics_dir = COURSES_ROOT / course_id / "topics"
    patched = 0
    for path in sorted(topics_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        data["focus"] = focus.get(data["id"], [])
        data["source_ref"] = "original-brief"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        patched += 1
    course_file = COURSES_ROOT / course_id / "course.json"
    course = json.loads(course_file.read_text(encoding="utf-8"))
    course["license_note"] = "Original lessons written for Speakaboo (AI-drafted, AI answer-checked; not yet teacher-checked)."
    course["chapters"] = [
        {"id": cid, "title": title, "title_bn": "", "order": i + 1} for i, (cid, title) in enumerate(CHAPTERS.items())
    ]
    course_file.write_text(json.dumps(course, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"patched {patched} topics in {course_id}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("work")
    ap.add_argument("--finish", metavar="COURSE_ID")
    a = ap.parse_args()
    finish(a.finish) if a.finish else seed(Path(a.work))
