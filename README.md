# DebugMind - AI-Powered Adaptive Coding Mentor

DebugMind is a local, Python-only coding tutor built with Streamlit, SQLite, AST analysis, subprocess test execution, and optional Google Gemini assistance. It preserves a real local student's practice history and uses stored attempts, feedback, mastery, and session number to adapt guidance.

## Problem
Learners can receive generic coding hints even after repeating the same mistake or requesting simpler explanations. DebugMind connects five agents to diagnose code, evaluate mastery, choose an adaptive strategy, and deliver an explanation.

## Features
- Python code workspace with real test cases and timeout handling
- Code Analyzer, Bug Diagnoser, Progress Evaluator, Learning Strategist, and Mentor agents
- Persistent SQLite sessions, attempts, feedback, preferences, and topic mastery
- Feedback ratings and optional improvement comments
- Student profile and adaptive dashboard
- Separate synthetic demo history for a reproducible Session 1 to Session 5 comparison
- Offline rule-based mentor fallback when Gemini is unavailable

## Technology
- Python 3.10+
- Streamlit
- SQLite
- pandas
- Google Gemini REST API (optional)
- pytest

## Architecture
The Streamlit interface sends code to the central `Orchestrator`. It runs the five existing agents, stores the attempt in SQLite, records the mentor response, and returns a structured learning plan.

## Windows setup
1. Install Python 3.10 or newer and select **Add Python to PATH**.
2. Extract the project.
3. Double-click `start.bat`.
4. Open the URL shown by Streamlit (normally `http://localhost:8501`).

Manual setup:
```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
python -m streamlit run app.py
```

## Gemini configuration
Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. The application works without Gemini through its offline fallback. Do not commit `.env`.

## Tests
```powershell
python -m pytest -q
```

Tests use temporary SQLite databases and set Gemini credentials to empty. They do not require a network or API key.

## Feedback-based personalization
After a mentor response in the Workspace, choose Helpful, Partially Helpful, Not Helpful, or Need a Simpler Explanation and optionally explain what to improve. Feedback is linked to the attempt, question, and session. Repeated simpler requests change the preferred explanation style and cap hints at smaller steps. Helpful feedback preserves the successful style, while negative or unhelpful feedback selects a more concrete alternative. The Learning Strategist returns the selected difficulty, hint level, explanation style, weak topics, and stored personalization evidence.

## Session 1 versus Session 5
Session 1 has no history and uses a beginner-friendly baseline. Later sessions use mastery, recent failures, successful solves, stored feedback, and preferred style. Synthetic demo history can be created under **Demo Comparison**. The demo is tagged `is_demo=1`, while real history remains separate.

## Demonstration
1. Open **Demo Comparison**.
2. Select **Create / refresh demo history**.
3. Compare Session 1 and Session 5 in the displayed metrics and stored feedback evidence.
4. Use **Reset demo data** to delete only synthetic rows.

## Data and safety
DebugMind stores only question IDs, code, test outcomes, error categories, sessions, feedback, and preferences. Delete real history from **Agent Control Center**; reset demo history only from **Demo Comparison**. Subprocess execution uses a timeout and strips API credentials from the child environment, but it is not a secure sandbox. Run only trusted code and do not expose the app publicly.
