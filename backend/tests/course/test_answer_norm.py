from backend.engine.answer_norm import answers_match, normalize_answer
from backend.engine.course.course_store import Variant, grade_variant


def test_how_a_correct_answer_is_typed_does_not_matter():
    # all seen in simulated learners: a full stop after the answer lost the mark
    for typed in ["decision", "Decision", "DECISION.", "  decision ", "decision!", '"decision"', "decision,"]:
        assert answers_match(typed, ["decision"]), typed
    assert answers_match("5.5.", ["5.5"]) and answers_match("Band 7.5", ["band 7.5"])
    assert answers_match("don't", ["dont"]) and answers_match("dont", ["don’t"])
    assert answers_match("well known", ["well-known"]) and answers_match("well-known", ["well known"])
    assert answers_match("10:30.", ["10:30"]) and answers_match("1/2", ["1/2"])


def test_numbers_match_as_numbers():
    assert answers_match("7", ["7.0"]) and answers_match("6.50", ["6.5"]) and answers_match("7.0", ["7"])
    assert answers_match("40%", ["40 %"]) and answers_match("40.0%", ["40%"])
    assert not answers_match("7.5", ["7.0"]) and not answers_match("40", ["40%"]) and not answers_match("seven", ["7"])


def test_a_wrong_answer_is_still_wrong():
    assert not answers_match("", ["decision"])
    assert not answers_match("decisions", ["decision"])
    assert not answers_match("55", ["5.5"])  # the point inside a number is part of it
    assert not answers_match("the decision", ["decision"])
    assert normalize_answer("5.5") == "5.5" and normalize_answer("a. b") == "a b"


def test_course_fill_in_grading_uses_the_shared_rule():
    v = Variant(id="a", stem="Write the noun form of: safe", answer="safety", accepted=["safe-ty"], explanation="The noun form of safe is safety.")
    assert grade_variant("fill", v, "Safety.") and grade_variant("fill", v, " SAFETY ")
    assert not grade_variant("fill", v, "safe")
