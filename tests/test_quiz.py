import json

import pytest

from pipeline.quiz import build_quiz_prompt, parse_quiz

GOOD = {
    "questions": [
        {
            "question": "Python mein loop kis keyword se shuru hota hai?",
            "options": ["for", "loop", "repeat", "cycle"],
            "answer_index": 0,
            "explanation": "for ya while loops hain.",
        }
    ]
}


def test_parse_plain_json():
    quiz = parse_quiz(json.dumps(GOOD), "Python loops")
    assert quiz.topic == "Python loops"
    assert quiz.questions[0].options[0] == "for"


def test_parse_json_inside_code_fence():
    text = "Ye lo quiz:\n```json\n" + json.dumps(GOOD) + "\n```"
    assert len(parse_quiz(text, "x").questions) == 1


def test_parse_rejects_wrong_option_count():
    bad = {"questions": [{"question": "Sawal?", "options": ["a", "b"], "answer_index": 0}]}
    with pytest.raises(ValueError):
        parse_quiz(json.dumps(bad), "x")


def test_parse_rejects_bad_answer_index():
    bad = {"questions": [{"question": "Sawal?", "options": ["a", "b", "c", "d"], "answer_index": 7}]}
    with pytest.raises(ValueError):
        parse_quiz(json.dumps(bad), "x")


def test_parse_rejects_non_json():
    with pytest.raises(ValueError):
        parse_quiz("Mujhe quiz nahi banana", "x")


def test_prompt_mentions_topic_and_count():
    p = build_quiz_prompt("Photosynthesis", "Beginner", 5)
    assert "Photosynthesis" in p and "5 MCQs" in p