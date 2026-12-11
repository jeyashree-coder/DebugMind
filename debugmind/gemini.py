import json, os, urllib.request
from pathlib import Path
import urllib.error

def load_env(path=Path(__file__).resolve().parents[1] / ".env"):
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            k, sep, v = line.partition("=")
            if sep and not k.startswith("#"):
                os.environ.setdefault(k.strip(), v.strip().strip('"'))

def ask(prompt):
    """Return (text, None) from Gemini, or (None, reason) so callers can fall back."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None, "no API key"
    model = os.getenv("GEMINI_MODEL") or "gemini-2.0-flash"
    try:
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
            {"Content-Type": "application/json", "x-goog-api-key": key})
        with urllib.request.urlopen(req, timeout=40) as r:
            parts = json.load(r)["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts), None
    except urllib.error.HTTPError as e:
        error_details = e.read().decode("utf-8", errors="replace")
        return None, f"HTTP {e.code}: {error_details}"

    except Exception as e:
        return None, f"{type(e).__name__}: {e}"
