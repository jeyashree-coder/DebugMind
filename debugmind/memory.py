import sqlite3
from contextlib import closing
from pathlib import Path


class Memory:
    def __init__(self, path="data/debugmind.db"):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _connect(self):
        c = sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        return c

    def _q(self, sql, args=()):
        with closing(self._connect()) as c, c:
            return [dict(r) for r in c.execute(sql, args).fetchall()]

    def _execute(self, sql, args=()):
        with closing(self._connect()) as c:
            cur = c.execute(sql, args)
            c.commit()
            return cur.lastrowid

    def _ensure_schema(self):
        self._q("""CREATE TABLE IF NOT EXISTS attempts(
            id INTEGER PRIMARY KEY, qid TEXT, topic TEXT, passed INT, total INT,
            success INT, error_type TEXT, code TEXT,
            created TEXT DEFAULT CURRENT_TIMESTAMP,
            session_id INTEGER, student_id TEXT DEFAULT 'local',
            is_demo INTEGER DEFAULT 0
        )""")
        self._q("""CREATE TABLE IF NOT EXISTS sessions(
            id INTEGER PRIMARY KEY, student_id TEXT NOT NULL, session_number INTEGER NOT NULL,
            started_at TEXT DEFAULT CURRENT_TIMESTAMP, ended_at TEXT,
            is_demo INTEGER DEFAULT 0, UNIQUE(student_id, session_number, is_demo)
        )""")
        self._q("""CREATE TABLE IF NOT EXISTS feedback(
            id INTEGER PRIMARY KEY, attempt_id INTEGER, qid TEXT, session_id INTEGER,
            student_id TEXT DEFAULT 'local', rating TEXT NOT NULL, comment TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP, is_demo INTEGER DEFAULT 0
        )""")
        self._q("""CREATE TABLE IF NOT EXISTS learning_preferences(
            student_id TEXT PRIMARY KEY, preferred_style TEXT DEFAULT 'balanced',
            experience_level TEXT DEFAULT 'beginner',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        # Safe migrations for databases created by earlier DebugMind versions.
        with closing(self._connect()) as c:
            for column, definition in (
                ("session_id", "INTEGER"),
                ("student_id", "TEXT DEFAULT 'local'"),
                ("is_demo", "INTEGER DEFAULT 0"),
            ):
                cols = {row[1] for row in c.execute("PRAGMA table_info(attempts)")}
                if column not in cols:
                    c.execute(f"ALTER TABLE attempts ADD COLUMN {column} {definition}")
            c.commit()

    def ensure_session(self, student_id="local", is_demo=False):
        row = self._q(
            "SELECT * FROM sessions WHERE student_id=? AND is_demo=? "
            "ORDER BY session_number DESC LIMIT 1",
            (student_id, int(is_demo)),
        )
        number = (row[0]["session_number"] + 1) if row else 1
        session_id = self._execute(
            "INSERT INTO sessions(student_id,session_number,is_demo) VALUES(?,?,?)",
            (student_id, number, int(is_demo)),
        )
        return {"id": session_id, "student_id": student_id, "session_number": number,
                "is_demo": bool(is_demo)}

    def active_session(self, student_id="local", is_demo=False):
        row = self._q(
            "SELECT * FROM sessions WHERE student_id=? AND is_demo=? "
            "AND ended_at IS NULL ORDER BY session_number DESC LIMIT 1",
            (student_id, int(is_demo)),
        )
        return row[0] if row else self.ensure_session(student_id, is_demo)

    def end_session(self, session_id):
        self._execute("UPDATE sessions SET ended_at=CURRENT_TIMESTAMP WHERE id=?", (session_id,))

    def set_preferences(self, student_id="local", preferred_style=None, experience_level=None):
        current = self._q("SELECT * FROM learning_preferences WHERE student_id=?", (student_id,))
        style = preferred_style or (current[0]["preferred_style"] if current else "balanced")
        level = experience_level or (current[0]["experience_level"] if current else "beginner")
        self._execute(
            "INSERT INTO learning_preferences(student_id,preferred_style,experience_level,updated_at) "
            "VALUES(?,?,?,CURRENT_TIMESTAMP) "
            "ON CONFLICT(student_id) DO UPDATE SET preferred_style=excluded.preferred_style,"
            "experience_level=excluded.experience_level,updated_at=CURRENT_TIMESTAMP",
            (student_id, style, level),
        )

    def add(self, q, run, error_type, code, session_id=None, student_id="local", is_demo=False):
        return self._execute(
            "INSERT INTO attempts(qid,topic,passed,total,success,error_type,code,session_id,student_id,is_demo)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            (q["id"], q["topic"], run["passed"], run["total"], int(run["success"]),
             error_type, code, session_id, student_id, int(is_demo)),
        )

    def attempts(self, student_id=None, is_demo=None):
        sql = "SELECT * FROM attempts WHERE 1=1"
        args = []
        if student_id is not None:
            sql += " AND student_id=?"; args.append(student_id)
        if is_demo is not None:
            sql += " AND is_demo=?"; args.append(int(is_demo))
        sql += " ORDER BY id"
        return self._q(sql, args)

    def add_feedback(self, attempt_id, qid, session_id, rating, comment="", student_id="local", is_demo=False):
        return self._execute(
            "INSERT INTO feedback(attempt_id,qid,session_id,student_id,rating,comment,is_demo)"
            " VALUES(?,?,?,?,?,?,?)",
            (attempt_id, qid, session_id, student_id, rating.strip(), comment.strip(), int(is_demo)),
        )

    def feedback(self, student_id=None, is_demo=None):
        sql = "SELECT * FROM feedback WHERE 1=1"
        args = []
        if student_id is not None:
            sql += " AND student_id=?"; args.append(student_id)
        if is_demo is not None:
            sql += " AND is_demo=?"; args.append(int(is_demo))
        sql += " ORDER BY id"
        return self._q(sql, args)

    def sessions(self, student_id=None, is_demo=None):
        sql = "SELECT * FROM sessions WHERE 1=1"
        args = []
        if student_id is not None:
            sql += " AND student_id=?"; args.append(student_id)
        if is_demo is not None:
            sql += " AND is_demo=?"; args.append(int(is_demo))
        sql += " ORDER BY session_number"
        return self._q(sql, args)

    def preferences(self, student_id="local"):
        rows = self._q("SELECT * FROM learning_preferences WHERE student_id=?", (student_id,))
        return rows[0] if rows else {
            "student_id": student_id, "preferred_style": "balanced",
            "experience_level": "beginner",
        }

    def reset(self, student_id="local"):
        self._q("DELETE FROM feedback WHERE student_id=? AND is_demo=0", (student_id,))
        self._q("DELETE FROM attempts WHERE student_id=? AND is_demo=0", (student_id,))
        self._q("DELETE FROM sessions WHERE student_id=? AND is_demo=0", (student_id,))
        self._q("DELETE FROM learning_preferences WHERE student_id=?", (student_id,))

    def seed_demo(self, questions):
        student_id = "vlinder-demo"
        self.reset_demo()
        self.set_preferences(student_id, "simpler", "beginner")
        sessions = [
            self.ensure_session(student_id, True),
            self.ensure_session(student_id, True),
            self.ensure_session(student_id, True),
            self.ensure_session(student_id, True),
            self.ensure_session(student_id, True),
        ]
        by_id = {q["id"]: q for q in questions}
        # The synthetic history is explicit and only tagged is_demo=1.
        planned = [
            ("sum", False, "WrongAnswer"), ("rev", False, "WrongAnswer"),
            ("sum", True, "None"), ("rev", False, "IndexError"),
            ("two", True, "None"), ("uniq", True, "None"),
            ("pal", True, "None"), ("fib", False, "WrongAnswer"),
            ("flat", True, "None"), ("sum", True, "None"),
        ]
        for i, (qid, success, error) in enumerate(planned):
            q = by_id[qid]
            sid = sessions[min(i // 2, 4)]["id"]
            aid = self.add(q, {"passed": len(q["tests"]) if success else 0,
                               "total": len(q["tests"]), "success": success},
                           error, "# synthetic demo code", sid, student_id, True)
            if i in (1, 3, 5):
                rating = "Need a Simpler Explanation" if i < 5 else "Helpful"
                self.add_feedback(aid, qid, sid, rating,
                                  "Synthetic feedback for demo adaptation",
                                  student_id, True)
        for sid in sessions:
            self.end_session(sid["id"])
        return student_id

    def reset_demo(self, student_id="vlinder-demo"):
        self._q("DELETE FROM feedback WHERE student_id=? AND is_demo=1", (student_id,))
        self._q("DELETE FROM attempts WHERE student_id=? AND is_demo=1", (student_id,))
        self._q("DELETE FROM sessions WHERE student_id=? AND is_demo=1", (student_id,))
        self._q("DELETE FROM learning_preferences WHERE student_id=?", (student_id,))
