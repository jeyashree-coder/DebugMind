import html
import os

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from debugmind import gemini
from debugmind.agents import QUESTIONS, Orchestrator
from debugmind.memory import Memory

gemini.load_env()
st.set_page_config(page_title="DebugMind | Learning Studio", page_icon="🧠", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --ink: #17243b;
        --muted: #71809a;
        --teal: #0f9b8e;
        --line: #e5ebf3;
        --paper: #f5f7fb;
    }
    html, body, [class*="css"] { font-family: Inter, ui-sans-serif, system-ui, sans-serif; }
    .stApp { background: var(--paper); color: var(--ink); }
    [data-testid="stHeader"] { background: rgba(245,247,251,.92); }
    [data-testid="stAppViewContainer"] .main .block-container {
        max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem;
    }
    [data-testid="stSidebar"] {
        background: #101a2b; border-right: 1px solid rgba(255,255,255,.07);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color: #d7e0ef; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label { color: #d7e0ef; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover { color: white; }
    .brand {
        display: flex; align-items: center; gap: 12px; padding: 8px 4px 26px;
        color: #f8fafc; font-weight: 750; letter-spacing: -.03em; font-size: 1.1rem;
    }
    .brand-mark {
        display: grid; place-items: center; width: 38px; height: 38px; border-radius: 12px;
        color: white; font-size: 17px;
        background: linear-gradient(140deg, #21c5ad, #4378f5);
        box-shadow: 0 8px 22px rgba(27,185,169,.25);
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] > div { gap: 7px; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        padding: 10px 12px; border-radius: 10px; transition: background .18s ease;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
        background: rgba(55, 207, 183, .14); color: #72e0ce;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        border-top: 1px solid rgba(255,255,255,.1); margin-top: 1.4rem; padding-top: 1rem;
        color: #92a2ba;
    }
    .page-kicker {
        text-transform: uppercase; letter-spacing: .16em; font-size: .68rem;
        color: var(--teal); font-weight: 800; margin: 0 0 8px;
    }
    .page-title {
        color: var(--ink); font-size: clamp(2rem, 3.2vw, 2.8rem);
        line-height: 1.08; letter-spacing: -.055em; font-weight: 780; margin: 0;
    }
    .page-subtitle { color: var(--muted); font-size: 1rem; margin: 10px 0 0; }
    .hero-shell { margin: 0 0 1.5rem; }
    .challenge-card, .info-card, .agent-card {
        background: white; border: 1px solid var(--line); border-radius: 16px;
        padding: 18px 20px; box-shadow: 0 8px 28px rgba(24,43,76,.035);
    }
    .challenge-card { margin: 4px 0 18px; }
    .eyebrow {
        color: #8492a8; font-size: .68rem; text-transform: uppercase;
        letter-spacing: .13em; font-weight: 800; margin-bottom: 7px;
    }
    .challenge-title { color: var(--ink); font-size: 1.08rem; font-weight: 700; }
    .challenge-prompt { color: #63728b; margin-top: 5px; }
    .pill {
        display: inline-flex; align-items: center; padding: 5px 9px; margin: 9px 6px 0 0;
        border: 1px solid #dfeeea; border-radius: 999px; background: #f0faf7;
        color: #147c70; font-size: .72rem; font-weight: 700;
    }
    [data-testid="stMetric"] {
        background: white; border: 1px solid var(--line); border-radius: 14px;
        padding: 16px 18px; box-shadow: 0 8px 28px rgba(24,43,76,.035);
    }
    [data-testid="stMetricLabel"] { color: var(--muted); }
    [data-testid="stMetricValue"] { color: var(--ink); letter-spacing: -.04em; }
    [data-testid="stTextArea"] textarea {
        font-family: "Cascadia Code", Consolas, monospace !important;
        line-height: 1.55; border-radius: 12px; background: #101a2b; color: #e3edf8;
        border: 1px solid #273750;
    }
    [data-testid="stTextArea"] label, [data-testid="stTextInput"] label,
    [data-testid="stSelectbox"] label { color: #41516a; font-weight: 650; }
    [data-testid="stTextInput"] input, [data-testid="stSelectbox"] [role="combobox"] {
        border-radius: 10px;
    }
    .stButton > button {
        border-radius: 10px; min-height: 42px; font-weight: 700;
        transition: transform .18s ease, box-shadow .18s ease;
    }
    .stButton > button:hover { transform: translateY(-1px); box-shadow: 0 8px 18px rgba(15,155,142,.15); }
    [data-testid="stSubheader"] { color: var(--ink); letter-spacing: -.025em; }
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border: 1px solid var(--line); border-radius: 12px; overflow: hidden;
    }
    .roadmap-row {
        display: flex; align-items: center; gap: 15px; background: white;
        border: 1px solid var(--line); border-radius: 14px; padding: 15px 18px;
        margin: 9px 0; box-shadow: 0 5px 18px rgba(24,43,76,.025);
    }
    .roadmap-number {
        display: grid; place-items: center; flex: 0 0 34px; height: 34px;
        border-radius: 10px; background: #eaf8f5; color: #0d8c7d; font-weight: 800;
    }
    .roadmap-name { color: var(--ink); font-weight: 700; }
    .roadmap-detail { color: var(--muted); font-size: .85rem; margin-top: 2px; }
    .agent-card { padding: 15px 18px; margin: 8px 0; }
    .agent-name { color: var(--ink); font-weight: 750; }
    .agent-label { color: #8592a7; font-size: .72rem; text-transform: uppercase; letter-spacing: .1em; }
    @media (max-width: 800px) {
        [data-testid="stAppViewContainer"] .main .block-container { padding: 1.2rem 1rem 2rem; }
        .hero-shell { margin-bottom: 1rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

memory = Memory(os.getenv("DEBUGMIND_DB") or "data/debugmind.db")
brain = Orchestrator(memory)
report, plan = brain.status()
by_id = {q["id"]: q for q in QUESTIONS}

st.sidebar.markdown(
    '<div class="brand"><span class="brand-mark">&lt;/&gt;</span>'
    '<span>DebugMind<span style="display:block;color:#8fa3bd;font-size:.7rem;'
    'font-weight:550;letter-spacing:.08em;margin-top:2px">LEARNING STUDIO</span></span></div>',
    unsafe_allow_html=True,
)
page = st.sidebar.radio(
    "DebugMind",
    ["Workspace", "Mentor", "Roadmap", "Analytics", "Feedback",
     "Student Profile", "Demo Comparison", "Agent Control Center"],
    label_visibility="collapsed",
)
st.sidebar.caption(
    "Gemini connected" if os.getenv("GEMINI_API_KEY") else "Offline fallback mode: no Gemini key"
)


def render_header(title, subtitle):
    left, right = st.columns([1.5, 0.85], gap="large", vertical_alignment="center")
    with left:
        st.markdown(
            f'<div class="hero-shell"><div class="page-kicker">DebugMind / Learning studio</div>'
            f'<h1 class="page-title">{html.escape(title)}</h1>'
            f'<p class="page-subtitle">{html.escape(subtitle)}</p></div>',
            unsafe_allow_html=True,
        )
    with right:
        components.html(
            """
            <div class="lab">
              <div class="lab-top"><span class="lab-dot"></span><span>LIVE DEBUG SESSION</span>
                <span class="lab-time" id="lab-time"></span></div>
              <div class="lab-code"><span class="kw">def</span> <span class="fn">find_the_bug</span>():<br>
                &nbsp;&nbsp;<span class="kw">while</span> <span class="var">curiosity</span>:<br>
                &nbsp;&nbsp;&nbsp;&nbsp;<span class="kw">return</span> <span class="str">"keep learning"</span><span class="cursor"></span>
              </div>
              <div class="lab-bottom"><span class="pulse"></span> agents standing by
                <span class="bars"><i></i><i></i><i></i><i></i><i></i></span></div>
            </div>
            <style>
              * { box-sizing: border-box; }
              body { margin: 0; background: transparent; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }
              .lab { height: 164px; padding: 17px 19px; border-radius: 16px; overflow: hidden;
                color: #dce8f8; background: radial-gradient(ellipse at 100% 0%, #1a5363 0%, transparent 52%),
                linear-gradient(135deg,#101a2b,#172b43); border: 1px solid rgba(160,205,222,.18);
                box-shadow: 0 16px 34px rgba(21,46,71,.16); }
              .lab-top,.lab-bottom { display:flex; align-items:center; gap:8px; color:#98afc4;
                font-size:9px; font-weight:750; letter-spacing:.12em; }
              .lab-time { margin-left:auto; color:#7f9bb2; font-variant-numeric:tabular-nums; }
              .lab-dot,.pulse { width:7px; height:7px; border-radius:50%; background:#4de0ba;
                box-shadow:0 0 11px rgba(77,224,186,.8); }
              .lab-code { padding:13px 0 10px; font: 11px/1.65 "Cascadia Code",Consolas,monospace; color:#e4edf5; }
              .kw { color:#74d7c3; } .fn { color:#91b8ff; } .var { color:#f6cb7e; } .str { color:#b6df9d; }
              .cursor { display:inline-block; width:6px; height:12px; margin-left:3px; vertical-align:-2px;
                background:#50d6bc; animation: blink 1s steps(2,start) infinite; }
              .lab-bottom { letter-spacing:.03em; text-transform:uppercase; }
              .bars { margin-left:auto; display:flex; align-items:end; height:16px; gap:3px; }
              .bars i { width:3px; border-radius:3px; background:#45d7ba; animation: wave .9s ease-in-out infinite alternate; }
              .bars i:nth-child(1) { height:6px; } .bars i:nth-child(2) { height:13px; animation-delay:.1s; }
              .bars i:nth-child(3) { height:9px; animation-delay:.22s; } .bars i:nth-child(4) { height:15px; animation-delay:.32s; }
              .bars i:nth-child(5) { height:7px; animation-delay:.42s; }
              @keyframes blink { to { visibility:hidden; } }
              @keyframes wave { to { transform:scaleY(.45); opacity:.55; } }
            </style>
            <script>
              const time = document.getElementById("lab-time");
              const updateClock = () => {
                if (time) time.textContent = new Intl.DateTimeFormat([], {
                  hour: "2-digit", minute: "2-digit"
                }).format(new Date());
              };
              updateClock();
              setInterval(updateClock, 30000);
            </script>
            """,
            height=180,
            scrolling=False,
        )


def picker():
    ids = list(by_id)
    selected = plan["next"] if plan["next"] in ids else ids[0]
    return by_id[
        st.selectbox(
            "Choose a challenge",
            ids,
            index=ids.index(selected),
            format_func=lambda i: f"{by_id[i]['title']}  ·  Level {by_id[i]['level']}",
            key="qid",
        )
    ]


if page == "Workspace":
    render_header("Your coding workspace", "Solve a challenge, run real test cases, and learn from every attempt.")
    q = picker()
    st.markdown(
        f'<div class="challenge-card"><div class="eyebrow">Current challenge</div>'
        f'<div class="challenge-title">{html.escape(q["title"])}</div>'
        f'<div class="challenge-prompt">{html.escape(q["prompt"])}</div>'
        f'<span class="pill">{html.escape(q["topic"])}</span>'
        f'<span class="pill">Level {q["level"]}</span>'
        f'<span class="pill">{len(q["tests"])} test cases</span></div>',
        unsafe_allow_html=True,
    )
    editor, guide = st.columns([1.2, 0.8], gap="large")
    with editor:
        code = st.text_area(
            "Your solution",
            f"def {q['fn']}({q['args']}):\n    pass\n",
            height=280,
            key=f"code_{q['id']}",
        )
        if st.button("Run tests", type="primary", use_container_width=True):
            with st.spinner("Your agents are reviewing the solution..."):
                st.session_state.last = (q["id"], brain.submit(q, code))
    with guide:
        st.markdown(
            '<div class="info-card"><div class="eyebrow">A good debugging loop</div>'
            '<div style="font-weight:700;color:#17243b">Think. Run. Refine.</div>'
            '<p style="color:#71809a;line-height:1.55">Start with the smallest case, check what your function returns, '
            'then use the test feedback to make your next change.</p></div>',
            unsafe_allow_html=True,
        )
        st.metric("Challenges solved", f"{len(report['solved'])} / {len(QUESTIONS)}")
        st.metric("Practice attempts", report["attempts"])

    last = st.session_state.get("last")
    if last and last[0] == q["id"]:
        out = last[1]
        result = out["result"]
        (st.success if result["success"] else st.error)(
            f"{result['passed']} of {result['total']} tests passed. {out['diagnosis']['detail']}"
        )
        if result["results"]:
            st.dataframe(pd.DataFrame(result["results"]).astype(str), hide_index=True, use_container_width=True)
        if result["stdout"].strip():
            st.code(result["stdout"])
        st.subheader("Mentor feedback")
        with st.container(border=True):
            st.write(out["mentor"]["text"])
            st.caption(out["mentor"]["source"])
        st.subheader("Was this mentor response helpful?")
        rating = st.radio(
            "Mentor response rating",
            ["Helpful", "Partially Helpful", "Not Helpful", "Need a Simpler Explanation"],
            horizontal=True,
            key=f"feedback_rating_{out['attempt_id']}",
        )
        comment = st.text_input(
            "What could I improve in this explanation?",
            key=f"feedback_comment_{out['attempt_id']}",
        )
        if st.button("Save feedback", key=f"feedback_save_{out['attempt_id']}"):
            memory.add_feedback(
                out["attempt_id"], q["id"], out["session"]["id"],
                rating, comment,
            )
            st.success("Feedback saved. It will influence the Learning Strategist.")
            st.rerun()

elif page == "Mentor":
    render_header("Ask your mentor", "Get a useful hint for your current challenge without being handed the answer.")
    q = picker()
    history = [attempt for attempt in memory.attempts() if attempt["qid"] == q["id"]]
    code = history[-1]["code"] if history else ""
    diagnosis = {
        "type": history[-1]["error_type"] if history else "NotAttempted",
        "detail": "From your latest attempt.",
    }
    st.markdown(
        f'<div class="challenge-card"><div class="eyebrow">Mentor context</div>'
        f'<div class="challenge-title">{html.escape(q["title"])}</div>'
        f'<div class="challenge-prompt">{html.escape(q["prompt"])}</div></div>',
        unsafe_allow_html=True,
    )
    question = st.text_input("What would you like help with?", placeholder="e.g. How should I handle an empty list?")
    if st.button("Ask mentor", type="primary", disabled=not question.strip()):
        answer = brain.mentor.run(
            q, code, diagnosis, plan["hint_level"], question,
            plan["explanation_style"],
        )
        with st.container(border=True):
            st.write(answer["text"])
            st.caption(answer["source"])

elif page == "Roadmap":
    render_header("Your learning roadmap", "A personal path through the skills and challenges you are building.")
    st.info(plan["reason"])
    if plan["roadmap"]:
        for number, question_id in enumerate(plan["roadmap"], 1):
            question = by_id[question_id]
            st.markdown(
                f'<div class="roadmap-row"><div class="roadmap-number">{number:02}</div>'
                f'<div><div class="roadmap-name">{html.escape(question["title"])}</div>'
                f'<div class="roadmap-detail">{html.escape(question["topic"])} &nbsp;·&nbsp; '
                f'Level {question["level"]}</div></div></div>',
                unsafe_allow_html=True,
            )
    else:
        st.success("You have completed every challenge. Great work!")

elif page == "Analytics":
    render_header("Progress & mastery", "See what you have practiced and where your skills are getting stronger.")
    metric_attempts, metric_solved, metric_topics = st.columns(3)
    metric_attempts.metric("Practice attempts", report["attempts"])
    metric_solved.metric("Challenges solved", f"{len(report['solved'])} / {len(QUESTIONS)}")
    metric_topics.metric("Topics in your roadmap", len(report["mastery"]))
    st.subheader("Mastery by topic")
    chart, mastery = st.columns([1.15, 0.85], gap="large")
    with chart:
        st.bar_chart(pd.Series(report["mastery"], name="Mastery"), y="Mastery", height=280)
    with mastery:
        for topic, score in report["mastery"].items():
            st.progress(score / 100, text=f"{topic}  ·  {score}%")
    rows = memory.attempts()
    st.subheader("Recent practice")
    if rows:
        st.dataframe(
            pd.DataFrame(rows).drop(columns="code"),
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.markdown(
            '<div class="info-card"><div class="challenge-title">Your practice history starts here</div>'
            '<div class="challenge-prompt">Run your first solution in the Workspace to see your progress.</div></div>',
            unsafe_allow_html=True,
        )

elif page == "Feedback":
    render_header("Feedback history", "See which explanation styles were useful and how they changed later guidance.")
    rows = memory.feedback("local", False)
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        counts = pd.Series([r["rating"] for r in rows]).value_counts()
        st.bar_chart(counts)
        prefs = memory.preferences("local")
        st.info(
            f"Current preference: {prefs['preferred_style'].replace('_', ' ').title()}. "
            f"The Learning Strategist considered {len(rows)} stored feedback item(s) "
            "when building the latest plan."
        )
    else:
        st.info("Submit feedback on a Mentor response in the Workspace. It will appear here and affect future strategy.")

elif page == "Student Profile":
    render_header("Student profile", "A measurable summary of sessions, mastery, feedback, and learning preferences.")
    prefs = memory.preferences("local")
    attempts = memory.attempts("local", False)
    sessions = memory.sessions("local", False)
    solved = sorted({a["qid"] for a in attempts if a["success"]})
    strongest = sorted(report["mastery"], key=report["mastery"].get, reverse=True)
    weakest = sorted(report["mastery"], key=report["mastery"].get)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Learning level", prefs["experience_level"].title())
    c2.metric("Total sessions", len(sessions))
    c3.metric("Total attempts", len(attempts))
    c4.metric("Solved questions", len(solved))
    st.subheader("Learning preferences")
    st.write(f"Preferred explanation style: **{prefs['preferred_style'].replace('_', ' ').title()}**")
    st.write(f"Strongest topic: **{strongest[0] if strongest else 'Not enough data'}**")
    st.write(f"Weakest topic: **{weakest[0] if weakest else 'Not enough data'}**")
    st.subheader("Personalized recommendation")
    st.write(plan["reason"])
    st.subheader("Session progression")
    if sessions:
        st.dataframe(pd.DataFrame(sessions), hide_index=True, use_container_width=True)
    else:
        st.caption("Run an attempt to begin your first session.")

elif page == "Demo Comparison":
    render_header("Session 1 vs Session 5", "A reproducible synthetic demonstration kept separate from real learning history.")
    col_reset, col_seed = st.columns(2)
    if col_reset.button("Reset demo data"):
        memory.reset_demo()
        st.success("Synthetic demo history reset.")
        st.rerun()
    if col_seed.button("Create / refresh demo history", type="primary"):
        memory.seed_demo(QUESTIONS)
        st.success("Synthetic Session 1-5 history created.")
        st.rerun()
    demo_attempts = memory.attempts("vlinder-demo", True)
    demo_sessions = memory.sessions("vlinder-demo", True)
    demo_feedback = memory.feedback("vlinder-demo", True)
    if not demo_attempts:
        st.info("Create demo history to compare the stored Session 1 and Session 5 profiles.")
    else:
        def profile(number):
            ids = {s["id"] for s in demo_sessions if s["session_number"] == number}
            rows = [a for a in demo_attempts if a["session_id"] in ids]
            return rows
        s1, s5 = profile(1), profile(5)
        s1_report = brain.evaluator.run(s1)
        s5_report = brain.evaluator.run(s5)
        s1_plan = brain.strategist.run(s1_report, s1, [], {"preferred_style": "balanced"}, 1)
        s5_plan = brain.strategist.run(s5_report, demo_attempts, demo_feedback,
                                        {"preferred_style": "simpler"}, 5)
        a, b = st.columns(2)
        with a:
            st.subheader("Session 1")
            st.metric("Stored attempts", len(s1))
            st.metric("Difficulty", s1_plan["difficulty"])
            st.write(f"Hint level: **{s1_plan['hint_level']}**")
            st.write(f"Explanation: **{s1_plan['explanation_style']}**")
            st.write(s1_plan["reason"])
        with b:
            st.subheader("Session 5")
            st.metric("Stored attempts", len(s5))
            st.metric("Difficulty", s5_plan["difficulty"])
            st.write(f"Hint level: **{s5_plan['hint_level']}**")
            st.write(f"Explanation: **{s5_plan['explanation_style']}**")
            st.write(s5_plan["reason"])
        st.subheader("Stored evidence")
        st.write(pd.DataFrame(demo_feedback)[["session_id", "qid", "rating", "comment"]] if demo_feedback else "No demo feedback")
        st.caption("Demo uses only synthetic rows tagged is_demo=1 and never changes real local history.")

else:
    render_header("Agent control center", "See how your learning team analyzes code, diagnoses issues, and plans next steps.")
    last = st.session_state.get("last")
    for agent in (brain.analyzer, brain.diagnoser, brain.evaluator, brain.strategist, brain.mentor):
        hits = [entry for entry in last[1]["trace"] if entry["agent"] == agent.name] if last else []
        st.markdown(
            f'<div class="agent-card"><div class="agent-label">Learning agent</div>'
            f'<div class="agent-name">{html.escape(agent.name)}</div></div>',
            unsafe_allow_html=True,
        )
        if hits:
            st.json(hits[0]["output"])
        else:
            st.caption("Idle. Run code in the Workspace to see this agent's latest output.")
    sure = st.checkbox("I want to erase all learning history")
    if st.button("Erase history", disabled=not sure):
        memory.reset()
        st.session_state.pop("last", None)
        st.rerun()
