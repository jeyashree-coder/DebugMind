import ast, json
from pathlib import Path
from . import gemini
from .executor import run_tests

QUESTIONS = json.loads(Path(__file__).with_name("questions.json").read_text(encoding="utf-8"))

class AnalyzerAgent:
    name = "Code analyzer"
    def run(self, code, fn):
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return {"issues": [f"Syntax error on line {e.lineno}: {e.msg}"]}
        funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        issues = []
        if fn not in funcs:
            issues.append(f"Define a function named {fn}.")
        elif not any(isinstance(n, (ast.Return, ast.Yield)) for n in ast.walk(funcs[fn])):
            issues.append("The function never returns a value.")
        if any(isinstance(n, ast.ExceptHandler) and n.type is None for n in ast.walk(tree)):
            issues.append("A bare except hides real errors.")
        return {"issues": issues}

class DiagnosisAgent:
    name = "Bug diagnoser"
    def run(self, result):
        if result["success"]:
            return {"type": "None", "detail": "All tests pass."}
        failed = next((r for r in result["results"] if not r["passed"]), {})
        error = result["error"] or failed.get("error", "")
        if error:
            return {"type": error.split(":")[0][:40], "detail": error}
        return {"type": "WrongAnswer", "detail": f"Input {failed['args']}: expected {failed['expected']!r}, got {failed['got']!r}."}

class EvaluatorAgent:
    name = "Progress evaluator"
    def run(self, attempts):
        mastery = {}
        for topic in dict.fromkeys(q["topic"] for q in QUESTIONS):
            best = [max((a["passed"] / a["total"] for a in attempts if a["qid"] == q["id"]), default=0)
                    for q in QUESTIONS if q["topic"] == topic]
            mastery[topic] = round(100 * sum(best) / len(best))
        return {"mastery": mastery, "solved": sorted({a["qid"] for a in attempts if a["success"]}),
                "attempts": len(attempts)}

class StrategyAgent:
    name = "Learning strategist"
    def run(self, report, attempts, feedback=None, preferences=None, session_number=1):
        feedback = feedback or []
        preferences = preferences or {"preferred_style": "balanced", "experience_level": "beginner"}
        streak = 0
        for a in reversed(attempts):
            if a["success"]:
                break
            streak += 1
        ratings = [f["rating"] for f in feedback]
        simpler_requests = ratings.count("Need a Simpler Explanation")
        not_helpful = ratings.count("Not Helpful")
        helpful = ratings.count("Helpful")
        preferred = preferences["preferred_style"]
        if simpler_requests >= 1:
            preferred = "simpler"
        elif not_helpful > helpful:
            preferred = "concrete"
        elif helpful > 0:
            preferred = "balanced"

        todo = [q for q in QUESTIONS if q["id"] not in report["solved"]]
        if not todo:
            return {"next": None, "hint_level": 1, "roadmap": [],
                    "difficulty": "Review", "explanation_style": preferred,
                    "weak_topics": [], "personalization_evidence": ratings,
                    "reason": "Every question is solved.",
                    "recommended_question": None}
        todo.sort(key=lambda q: (report["mastery"][q["topic"]], q["level"]))
        if streak >= 3:
            todo.sort(key=lambda q: q["level"])
        weak = sorted(report["mastery"], key=report["mastery"].get)[:3]
        weak = [topic for topic in weak if report["mastery"][topic] < 75]
        if session_number <= 1:
            difficulty = "Beginner"
            hint_level = min(3, 1 + streak // 2)
            why = "This is session 1, so the system establishes a beginner-friendly baseline and responds to repeated misses."
        elif session_number >= 5 and (simpler_requests or not_helpful):
            difficulty = "Targeted"
            hint_level = 1
            why = "Accumulated feedback requested simpler, more concrete guidance; the next task targets a weak topic."
        else:
            difficulty = "Challenging" if report["attempts"] >= 6 and streak == 0 else "Adaptive"
            hint_level = min(3, 1 + streak // 2)
            why = "The strategy uses recent success/failure streaks and topic mastery."
        if simpler_requests:
            hint_level = min(hint_level, 1)
            why += f" {simpler_requests} 'Need a Simpler Explanation' feedback item(s) prefer smaller hints."
        evidence = {
            "session_number": session_number,
            "feedback_ratings": ratings[-5:],
            "consecutive_failures": streak,
            "topic_mastery": report["mastery"],
        }
        selected = todo[0]
        return {"next": selected["id"], "recommended_question": selected["id"],
                "hint_level": hint_level, "roadmap": [q["id"] for q in todo],
                "difficulty": difficulty, "explanation_style": preferred,
                "learning_reason": why, "weak_topics": weak,
                "personalization_evidence": evidence, "reason": why}

class MentorAgent:
    name = "Mentor"
    TIPS = {"SyntaxError": "Check colons, brackets and indentation on the reported line.",
            "NameError": "A name is used before it exists. Check spelling and scope.",
            "TypeError": "Check the types you combine and the number of arguments.",
            "IndexError": "Check your loop bounds and the empty-input case.",
            "KeyError": "Test membership first or use dict.get.",
            "TimeoutError": "Look for a loop that never ends or repeated recomputation.",
            "WrongAnswer": "Trace the failing input by hand and compare each step.",
            "None": "Solved. Now work out its time complexity."}

    def run(self, question, code, diagnosis, level, ask_text="", explanation_style="balanced"):
        style = ["a gentle conceptual hint", "a specific hint naming the faulty step", "a step-by-step outline"][level - 1]
        if explanation_style == "simpler":
            style = "a very simple, short hint using plain language, smaller steps, and no unnecessary jargon"
        elif explanation_style == "concrete":
            style = "a concrete hint with a tiny example and a different explanation strategy"
        text, why = gemini.ask(
            f"You are a patient Python mentor. Give {style}. Do not write the full solution. Under 150 words.\n"
            f"Task: {question['prompt']}\nCode:\n{code[:4000]}\nDiagnosis: {diagnosis}\nStudent asks: {ask_text}")
        if text:
            return {"text": text, "source": "Gemini"}
        tip = self.TIPS.get(diagnosis["type"], "Start with the smallest input and check what your function returns.")
        if level > 1 and diagnosis["type"] != "None":
            tip += " " + diagnosis["detail"]
        return {"text": tip, "source": f"Offline rule-based fallback ({why})"}

class Orchestrator:
    def __init__(self, memory):
        self.memory = memory
        self.analyzer, self.diagnoser, self.evaluator = AnalyzerAgent(), DiagnosisAgent(), EvaluatorAgent()
        self.strategist, self.mentor = StrategyAgent(), MentorAgent()
        self.student_id = "local"
        self.session = memory.active_session(self.student_id, False)
        self.is_demo = False

    def use_session(self, session=None, student_id="local", is_demo=False):
        self.student_id = student_id
        self.is_demo = is_demo
        self.session = session or self.memory.active_session(student_id, is_demo)

    def status(self):
        attempts = self.memory.attempts(self.student_id, self.is_demo)
        report = self.evaluator.run(attempts)
        feedback = self.memory.feedback(self.student_id, self.is_demo)
        prefs = self.memory.preferences(self.student_id)
        number = self.session["session_number"] if self.session else 1
        return report, self.strategist.run(report, attempts, feedback, prefs, number)

    def submit(self, q, code):
        trace = []
        def log(agent, out):
            trace.append({"agent": agent.name, "output": out})
            return out
        log(self.analyzer, self.analyzer.run(code, q["fn"]))
        result = run_tests(code, q["fn"], q["tests"])
        diag = log(self.diagnoser, self.diagnoser.run(result))
        attempt_id = self.memory.add(
            q, result, diag["type"], code, self.session["id"],
            self.student_id, self.is_demo,
        )
        attempts = self.memory.attempts(self.student_id, self.is_demo)
        report = log(self.evaluator, self.evaluator.run(attempts))
        feedback = self.memory.feedback(self.student_id, self.is_demo)
        prefs = self.memory.preferences(self.student_id)
        number = self.session["session_number"] if self.session else 1
        plan = log(self.strategist, self.strategist.run(report, attempts, feedback, prefs, number))
        mentor = log(self.mentor, self.mentor.run(
            q, code, diag, plan["hint_level"], explanation_style=plan["explanation_style"]
        ))
        return {"attempt_id": attempt_id, "result": result, "diagnosis": diag,
                "report": report, "plan": plan, "mentor": mentor, "trace": trace,
                "session": self.session}
