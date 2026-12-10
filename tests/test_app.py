from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from debugmind.agents import QUESTIONS, Orchestrator
from debugmind.executor import run_tests
from debugmind.memory import Memory

@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("DEBUGMIND_DB", str(tmp_path / "app.db"))

@pytest.mark.parametrize("q", QUESTIONS, ids=lambda q: q["id"])
def test_question_bank(q):
    code = f"def {q['fn']}({q['args']}):\n    {q['solution']}\n"
    assert run_tests(code, q["fn"], q["tests"])["success"]

def test_executor_failures():
    t = [[[1], 1]]
    assert "Timeout" in run_tests("def f(x):\n while True: pass", "f", t, 1)["error"]
    assert "SyntaxError" in run_tests("def f(:", "f", t)["error"]
    assert not run_tests("def f(x): return 2", "f", t)["success"]
    assert not run_tests("raise SystemExit", "f", t)["success"]

def test_agents_memory_adaptation(tmp_path):
    brain = Orchestrator(Memory(tmp_path / "m.db"))
    q = QUESTIONS[0]
    for _ in range(4):
        out = brain.submit(q, "def total(nums): return -99")
    assert len(out["trace"]) == 5 and out["plan"]["hint_level"] == 3
    assert "fallback" in out["mentor"]["source"]
    out = brain.submit(q, "def total(nums): return sum(nums)")
    assert q["id"] in out["report"]["solved"] and out["plan"]["next"] != q["id"]
    assert len(Memory(tmp_path / "m.db").attempts()) == 5

def test_streamlit_pages_and_run():
    at = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=30).run()
    at.button[0].click().run()
    assert not at.exception and at.error
    for page in ["Mentor", "Roadmap", "Analytics", "Agent Control Center"]:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, page
