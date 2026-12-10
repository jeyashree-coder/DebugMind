# DebugMind AI Agent
A Python debugging tutor: write code, run real test cases, get adaptive hints.

## Windows setup
1. Install Python 3.10 or newer (tick "Add Python to PATH").
2. Extract the ZIP and double-click `start.bat`.

Manual: `python -m venv .venv`, `.venv\Scripts\activate`, `pip install -r requirements.txt`, `python -m streamlit run app.py`


## Tests
`python -m pytest -q`

## Limitations
- Code execution has a timeout but is **not a sandbox**: run only code you trust, never host publicly.
- Single local user; 8 questions; Python only; mentor chat is not saved.
