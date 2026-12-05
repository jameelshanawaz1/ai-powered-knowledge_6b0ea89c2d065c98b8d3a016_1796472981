import copy
import pytest
from src.llm import MockLLM
from src.validator import validate_quiz
from src.quiz_engine import (generate_quiz, generate_quizzes_for_topics, score_attempt,
                             generate_reinforcement_quiz, QuizGenerationError)

SRC = "The mean is the sum divided by count. The median is the middle value. Variance is squared deviation. The mode is most frequent."


def good():
    return MockLLM().generate_json("TASK: QUIZ\nTopic: T\nexactly 10 multiple-choice questions")


def test_mock_output_valid_and_exactly_10():
    assert validate_quiz(good()) == []
    q = generate_quiz(MockLLM(), "Statistics", source=SRC)
    assert len(q["questions"]) == 10 and all(len(x["options"]) == 4 for x in q["questions"])


@pytest.mark.parametrize("mutate,needle", [
    (lambda d: d["questions"].pop(), "exactly 10"),
    (lambda d: d["questions"][0].update(options=["a", "b", "c"]), "4 non-empty"),
    (lambda d: d["questions"][0].update(options=["a", "a", "b", "c"]), "distinct"),
    (lambda d: d["questions"][0].update(answer_index=4), "answer_index"),
    (lambda d: d["questions"][1].update(question=d["questions"][0]["question"]), "duplicate"),
    (lambda d: d["questions"][0].update(explanation=""), "explanation"),
    (lambda d: d["questions"][0]["options"].__setitem__(1, "All of the above"), "above"),
    (lambda d: [q.update(answer_index=0) for q in d["questions"]], "same position"),
])
def test_validator_catches(mutate, needle):
    d = copy.deepcopy(good()); mutate(d)
    assert any(needle in e for e in validate_quiz(d))


def test_repair_loop():
    class Flaky:
        n = 0
        def generate_json(self, p, system=None):
            Flaky.n += 1
            d = good()
            if Flaky.n == 1: d["questions"] = d["questions"][:7]
            return d
    q = generate_quiz(Flaky(), "T")
    assert q["attempts_needed"] == 2 and len(q["questions"]) == 10


def test_gives_up_and_isolates():
    class Bad:
        def generate_json(self, p, system=None): return {"questions": []}
    with pytest.raises(QuizGenerationError):
        generate_quiz(Bad(), "T")
    class OneBad:
        def generate_json(self, p, system=None):
            return {"questions": []} if "Topic: Bad" in p else MockLLM().generate_json(p)
    res = generate_quizzes_for_topics(OneBad(), ["Good", "Bad"])
    assert len(res["quizzes"]) == 1 and res["errors"][0]["topic"] == "Bad"


def test_input_validation():
    with pytest.raises(ValueError): generate_quiz(MockLLM(), "  ")
    with pytest.raises(ValueError): generate_quiz(MockLLM(), "T", difficulty="insane")


def test_scoring():
    quiz = generate_quiz(MockLLM(), "T")
    perfect = score_attempt(quiz, [q["answer_index"] for q in quiz["questions"]])
    assert perfect["score_percent"] == 100 and perfect["level"] == "strong" and not perfect["missed"]
    blank = score_attempt(quiz, [None] * 10)
    assert blank["correct"] == 0 and len(blank["missed"]) == 10 and blank["level"] == "needs reinforcement"
    with pytest.raises(ValueError): score_attempt(quiz, [0] * 9)
    with pytest.raises(ValueError): score_attempt(quiz, [7] * 10)


def test_reinforcement_targets_missed():
    quiz = generate_quiz(MockLLM(), "T")
    res = score_attempt(quiz, [None] * 10)
    seen = {}
    class Spy:
        def generate_json(self, p, system=None): seen["p"] = p; return MockLLM().generate_json(p)
    rq = generate_quiz.__globals__["generate_reinforcement_quiz"](Spy(), quiz, res)
    assert len(rq["questions"]) == 10 and rq["reinforces"] == quiz["quiz_id"]
    assert quiz["questions"][0]["question"] in seen["p"]
    full = score_attempt(quiz, [q["answer_index"] for q in quiz["questions"]])
    assert generate_reinforcement_quiz(MockLLM(), quiz, full) is None
