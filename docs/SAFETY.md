# Safety and Limitations

## API keys
Set `GEMINI_API_KEY` in a local `.env` file or the process environment. `.env.example` contains placeholders only. `.env`, virtual environments, caches, databases, and data directories are excluded by Git.

## Student data
DebugMind is a single-local-user application and stores only necessary code-learning information. Real and synthetic data are separated by `student_id` and `is_demo`. The Agent Control Center can erase real learning history; Demo Comparison can reset only demo history.

## Code execution
Student code runs in a child Python process with a timeout and a limited output capture. The child environment excludes Gemini credentials and other API environment variables. This is process isolation plus timeout protection, not a secure sandbox. It does not safely protect the host from malicious filesystem access, network activity, or system calls.

## Failures
Missing API keys, network errors, API errors, malformed responses, and timeouts use the Mentor's offline fallback. Syntax, runtime, wrong-answer, and timeout outcomes are handled as test results or diagnosis text.

## Known limitations
- The app is intended for local use.
- Python-only question execution is supported.
- Gemini calls require network access.
- Stored code is source code, so users should not submit secrets.
- Subprocess isolation should not be considered a security boundary.
