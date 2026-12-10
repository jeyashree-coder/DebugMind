"""Runs learner code in a separate Python process. A timeout, NOT a security sandbox."""
import json, os, secrets, subprocess, sys, tempfile
from pathlib import Path

HARNESS = """import json,runpy,copy
d=json.load(open('job.json'))
out=[]
err=''
try:
    f=runpy.run_path('solution.py')[d['fn']]
    for args,exp in d['tests']:
        row={'args':args,'expected':exp,'got':None,'passed':False,'error':''}
        try:
            got=json.loads(json.dumps(f(*copy.deepcopy(args))))
            row.update(got=got,passed=type(got)==type(exp) and got==exp)
        except BaseException as e:
            row['error']=f'{type(e).__name__}: {e}'
        out.append(row)
except BaseException as e:
    err=f'{type(e).__name__}: {e}'
print('\\n'+d['mark']+json.dumps({'results':out,'error':err}))
"""

def run_tests(code, fn, tests, timeout=5):
    mark = secrets.token_hex(8)
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "PATH") if k in os.environ}  # keeps API keys out
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        (p / "solution.py").write_text(code, encoding="utf-8")
        (p / "job.json").write_text(json.dumps({"fn": fn, "tests": tests, "mark": mark}))
        (p / "run.py").write_text(HARNESS)
        try:
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", "run.py"], cwd=d, env=env,
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=timeout, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return _fail(f"TimeoutError: exceeded {timeout} seconds", len(tests))
    printed, found, payload = r.stdout.rpartition(mark)
    if not found:
        return _fail("RuntimeError: program exited before tests finished. " + r.stderr[-500:], len(tests))
    data = json.loads(payload)
    data.update(stdout=printed[-2000:], passed=sum(x["passed"] for x in data["results"]), total=len(tests))
    data["success"] = not data["error"] and data["passed"] == data["total"]
    return data

def _fail(msg, total):
    return {"results": [], "error": msg, "stdout": "", "passed": 0, "total": total, "success": False}
