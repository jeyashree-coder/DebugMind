# Session 1 to Session 5 Demonstration

## Sample scenario
Use the clearly labelled `vlinder-demo` synthetic student. The seeded history includes repeated wrong answers and simpler-explanation feedback, but no real student history is modified.

## Steps
1. Start the app: `python -m streamlit run app.py`.
2. Open **Demo Comparison**.
3. Select **Create / refresh demo history**.
4. Review Session 1: beginner-friendly difficulty, hint level 1, balanced/simpler baseline.
5. Review the stored feedback and session attempts.
6. Review Session 5: targeted difficulty and simpler or concrete explanation style based on the synthetic ratings.
7. Select **Reset demo data** to remove only synthetic rows.

## Feedback walkthrough
1. Open **Workspace** and run a solution.
2. Choose a mentor rating and optionally enter an improvement comment.
3. Select **Save feedback**.
4. Open **Feedback** to verify persistent storage.
5. Open **Roadmap** or run another attempt to observe the strategy's stored-feedback evidence.

## Evidence to capture
- Session number and stored attempt count
- Feedback ratings and comments
- Hint level
- Difficulty
- Explanation style
- Weak topics
- Strategy learning reason
- Evidence that demo rows are separate from real rows
