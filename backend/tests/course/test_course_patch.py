import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from course_patch import apply_edits, diff_edits, patch_explanation, patch_options  # noqa: E402

DAY = ROOT / "backend" / "content" / "courses" / "ielts_journey_v1" / "topics" / "day-06-speaking-part1.json"


def _raw() -> str:
    return DAY.read_bytes().decode("utf-8").replace("\r\n", "\n")


def test_a_patch_changes_only_the_one_string_and_keeps_the_hand_formatting():
    raw = _raw()
    day = json.loads(raw)
    g, v = day["question_groups"][0], day["question_groups"][0]["variants"][0]
    new_opts = [o + " (changed)" if o != v["answer"] else o for o in v["options"]]
    out = patch_explanation(patch_options(raw, g["id"], v["id"], new_opts), g["id"], v["id"], "A longer, clearer explanation.")
    changed = [(a, b) for a, b in zip(raw.splitlines(), out.splitlines()) if a != b]
    assert len(raw.splitlines()) == len(out.splitlines()) and len(changed) == 1  # one line of the file differs
    after = json.loads(out)
    assert after["question_groups"][0]["variants"][0]["options"] == new_opts
    assert after["question_groups"][0]["variants"][0]["explanation"] == "A longer, clearer explanation."
    after["question_groups"][0]["variants"][0].update(options=v["options"], explanation=v["explanation"])
    assert after == day  # nothing else changed


def test_apply_edits_refuses_to_write_when_the_result_is_not_the_intended_data():
    raw = _raw()
    day = json.loads(raw)
    g, v = day["question_groups"][0], day["question_groups"][0]["variants"][0]
    intended = json.loads(raw)
    intended["question_groups"][0]["variants"][0]["explanation"] = "What we meant to write here."
    assert apply_edits(raw, diff_edits(day, intended), intended) is not None
    assert apply_edits(raw, [("explanation", g["id"], v["id"], "Something else entirely.")], intended) is None


def test_diff_edits_lists_only_real_changes():
    day = json.loads(_raw())
    same = json.loads(_raw())
    assert diff_edits(day, same) == []
    same["question_groups"][1]["variants"][0]["explanation"] = "New."
    assert diff_edits(day, same) == [("explanation", same["question_groups"][1]["id"], same["question_groups"][1]["variants"][0]["id"], "New.")]
