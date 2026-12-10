import sqlite3
from contextlib import closing
from pathlib import Path

class Memory:
    def __init__(self, path="data/debugmind.db"):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._q("""CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY, qid TEXT, topic TEXT,
                   passed INT, total INT, success INT, error_type TEXT, code TEXT,
                   created TEXT DEFAULT CURRENT_TIMESTAMP)""")

    def _q(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as c, c:
            c.row_factory = sqlite3.Row
            return [dict(r) for r in c.execute(sql, args).fetchall()]

    def add(self, q, run, error_type, code):
        self._q("INSERT INTO attempts(qid,topic,passed,total,success,error_type,code) VALUES(?,?,?,?,?,?,?)",
                (q["id"], q["topic"], run["passed"], run["total"], int(run["success"]), error_type, code))

    def attempts(self):
        return self._q("SELECT * FROM attempts ORDER BY id")

    def reset(self):
        self._q("DELETE FROM attempts")
