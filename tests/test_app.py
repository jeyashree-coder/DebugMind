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
    for page in ["Mentor", "Roadmap", "Analytics", "Feedback", "Student Profile",
                 "Demo Comparison", "Agent Control Center"]:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, page


def test_feedback_persistence_and_adaptation(tmp_path):
    m = Memory(tmp_path / "feedback.db")
    session = m.active_session()
    q = QUESTIONS[0]
    run = {"passed": 0, "total": len(q["tests"]), "success": False}
    aid = m.add(q, run, "WrongAnswer", "def total(nums): return -1",
                session["id"], "local", False)
    m.add_feedback(aid, q["id"], session["id"], "Need a Simpler Explanation",
                    "Please give smaller steps")
    rows = m.feedback("local", False)
    assert len(rows) == 1
    assert rows[0]["qid"] == q["id"] and rows[0]["session_id"] == session["id"]
    brain = Orchestrator(m)
    report, plan = brain.status()
    assert plan["explanation_style"] == "simpler"
    assert plan["hint_level"] == 1


def test_session_progression_and_persistence(tmp_path):
    m = Memory(tmp_path / "sessions.db")
    first = m.ensure_session("local", False)
    m.end_session(first["id"])
    second = m.ensure_session("local", False)
    assert first["session_number"] == 1
    assert second["session_number"] == 2
    assert len(m.sessions("local", False)) == 2
    assert Memory(tmp_path / "sessions.db").sessions("local", False)


def test_demo_is_isolated(tmp_path):
    m = Memory(tmp_path / "demo.db")
    real = m.ensure_session("local", False)
    m.seed_demo(QUESTIONS)
    assert m.attempts("local", False) == []
    assert len(m.attempts("vlinder-demo", True)) >= 10
    assert len(m.sessions("vlinder-demo", True)) == 5
    assert len(m.feedback("vlinder-demo", True)) >= 3
    m.reset_demo()
    assert m.attempts("vlinder-demo", True) == []
    assert m.sessions("local", False)[0]["id"] == real["id"]


def test_session_1_and_5_adapt_from_stored_data(tmp_path):
    m = Memory(tmp_path / "adapt.db")
    m.seed_demo(QUESTIONS)
    demo_attempts = m.attempts("vlinder-demo", True)
    demo_feedback = m.feedback("vlinder-demo", True)
    brain = Orchestrator(m)
    s1_report = brain.evaluator.run([demo_attempts[0]])
    s1 = brain.strategist.run(s1_report, [demo_attempts[0]],
                              [], {"preferred_style": "balanced"}, 1)
    s5_report = brain.evaluator.run(demo_attempts)
    s5 = brain.strategist.run(s5_report, demo_attempts, demo_feedback,
                              {"preferred_style": "simpler"}, 5)
    assert s1["hint_level"] != s5["hint_level"] or s1["explanation_style"] != s5["explanation_style"]
    assert s5["personalization_evidence"]["feedback_ratings"]


def test_safe_database_migration(tmp_path):
    path = tmp_path / "legacy.db"
    import sqlite3
    with sqlite3.connect(path) as c:
        c.execute("""CREATE TABLE attempts(id INTEGER PRIMARY KEY, qid TEXT, topic TEXT,
                     passed INT, total INT, success INT, error_type TEXT, code TEXT,
                     created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("INSERT INTO attempts(qid,topic,passed,total,success,error_type,code)"
                  " VALUES('sum','Basics',1,3,0,'WrongAnswer','legacy')")
    m = Memory(path)
    assert len(m.attempts()) == 1
    assert m.attempts()[0]["qid"] == "sum"
    cols = [r[1] for r in sqlite3.connect(path).execute("PRAGMA table_info(attempts)").fetchall()]
    assert {"session_id", "student_id", "is_demo"} <= set(cols)


def test_gemini_missing_key_falls_back(monkeypatch):
    from debugmind import gemini
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    text, reason = gemini.ask("test")
    assert text is None and reason == "no API key"
