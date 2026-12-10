# Architecture

## Agent diagram
```mermaid
flowchart LR
  UI[Streamlit workspace] --> O[Central Orchestrator]
  O --> A[Code Analyzer]
  O --> E[Code Executor]
  E --> D[Bug Diagnoser]
  D --> DB[(SQLite memory)]
  DB --> P[Progress Evaluator]
  P --> S[Learning Strategist]
  DB --> S
  S --> M[Mentor]
  M --> Gemini[Optional Gemini API]
  Gemini -. failure .-> M
  M --> UI
  UI --> FB[Feedback]
  FB --> DB
  DB --> S
```

## Responsibilities
- **Code Analyzer:** parses AST and reports syntax, missing function, missing return, or bare except issues.
- **Bug Diagnoser:** identifies test mismatch or runtime error.
- **Progress Evaluator:** calculates topic mastery and solved/attempt counts.
- **Learning Strategist:** reads topic mastery, failures, successes, feedback, preferences, hint history, and session number.
- **Mentor:** creates an adaptive hint and uses Gemini when configured, otherwise an offline rule-based response.
- **Orchestrator:** coordinates agents and persists attempts.

## Database design
- `attempts`: question, topic, pass counts, success, error category, code, timestamp, session, student, and demo flag.
- `sessions`: student, session number, start/end timestamps, and demo flag.
- `feedback`: attempt, question, session, rating, optional comment, timestamp, student, and demo flag.
- `learning_preferences`: preferred explanation style and experience level.

## Memory flow
The app opens or creates the current session. On submission, SQLite receives the attempt before the latest plan is computed. Existing databases are migrated by adding missing attempt columns; old records remain in place.

## Feedback flow
The Workspace links feedback controls to one returned `attempt_id` and its session. Ratings and comments are inserted into SQLite. The Learning Strategist reloads them before generating the next plan.

## Session adaptation
Session 1 uses a beginner-friendly baseline. Later sessions consider consecutive failures, solved questions, topic mastery, repeated simpler-explanation requests, negative feedback, and helpful feedback. Session 5 may become targeted and concrete only when stored feedback supports that change.
