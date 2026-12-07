"""Ownbrain: a private, offline notebook.

Each folder inside notes/ holds .txt or .md notes. Each folder's AI answers
only from that folder's notes (plus the Playbook folder), names the note it
used, or says "Not in my notes." Everything runs on this computer through
Ollama, so it works with Wi-Fi off.

Commands (run from this folder):
    python ownbrain.py                 start the web page at http://127.0.0.1:5050
    python ownbrain.py ask "Folder"    chat in the terminal
    python ownbrain.py test "Folder"   run that folder's test questions and print a score
    python ownbrain.py check           check that Ollama and the model are ready
"""

import csv
import json
import os
import re
import shutil
import sys
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests

# ---- Settings you can change ----
MODEL = os.environ.get("OWNBRAIN_MODEL", "llama3.2:3b")  # try llama3.2:1b if it's too slow
OLLAMA = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
PORT = int(os.environ.get("OWNBRAIN_PORT", "5050"))
MAX_CHARS = 12000      # how much note text the small model sees at once
SOURCE_CHECK = True    # second pass: refuse answers the notes don't support
PLAYBOOK = "Playbook"  # every folder's AI also reads this folder

HOME = Path(__file__).resolve().parent
NOTES = HOME / "notes"            # your private notes (never committed to git)
SAMPLES = HOME / "sample-notes"   # starter notes copied in on first run
LOGS = HOME / "logs"
NOT_FOUND = "Not in my notes."


# ---------- notes ----------
def folders():
    if not NOTES.exists() and SAMPLES.exists():
        shutil.copytree(SAMPLES, NOTES)
    NOTES.mkdir(exist_ok=True)
    return sorted(p.name for p in NOTES.iterdir() if p.is_dir())


def folder_path(name):
    """Return the folder's path, refusing anything outside notes/."""
    path = (NOTES / name).resolve()
    if path.parent != NOTES.resolve() or not path.is_dir():
        raise ValueError(f"No folder called {name!r} in notes/")
    return path


def note_files(name):
    return [p for p in sorted(folder_path(name).iterdir())
            if p.is_file() and p.suffix.lower() in (".txt", ".md") and not p.name.startswith("_")]


def load_notes(name):
    names = [name] + ([PLAYBOOK] if name != PLAYBOOK and PLAYBOOK in folders() else [])
    chunks = []
    for folder in names:
        for p in note_files(folder):
            text = p.read_text(encoding="utf-8", errors="ignore").strip()
            chunks.append(f"--- NOTE: {p.stem} (folder: {folder}) ---\n{text}")
    return "\n\n".join(chunks)[:MAX_CHARS]


def save_note(name, title, body):
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", title).strip()[:80] or "Untitled"
    path = folder_path(name) / f"{safe}.md"
    path.write_text(body, encoding="utf-8")
    return path.name


def load_tests(name):
    path = folder_path(name) / "_tests.txt"
    if not path.exists():
        return []
    tests = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if "|" in line and not line.lstrip().startswith("#"):
            q, a = line.split("|", 1)
            tests.append((q.strip(), a.strip()))
    return tests


# ---------- logs ----------
def log(file, row):
    LOGS.mkdir(exist_ok=True)
    path = LOGS / file
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow({"gaps.csv": ["when", "folder", "question"],
                        "usage.csv": ["when", "folder", "question", "answered"],
                        "scores.csv": ["when", "folder", "score", "total", "model"]}[file])
        w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M")] + list(row))


def read_log(file):
    path = LOGS / file
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def stats():
    usage = read_log("usage.csv")
    days = {r["when"][:10] for r in usage}
    today = datetime.now().date()
    week = sum(1 for d in days if (today - datetime.strptime(d, "%Y-%m-%d").date()).days < 7)
    scores = read_log("scores.csv")
    return {"days_this_week": week, "questions": len(usage),
            "gaps": len(read_log("gaps.csv")), "last_score": scores[-1] if scores else None}


# ---------- the model ----------
def chat_json(prompt):
    r = requests.post(f"{OLLAMA}/api/chat", timeout=300, json={
        "model": MODEL, "stream": False, "format": "json",
        "options": {"temperature": 0},
        "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    text = r.json()["message"]["content"]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        return json.loads(m.group(0)) if m else {}


def ask(name, question, history=()):
    """Answer from one folder's notes. Returns dict(answer, sources, found)."""
    notes = load_notes(name)
    result = {"answer": NOT_FOUND, "sources": [], "found": False}
    if notes:
        recent = "\n".join(f"{'Me' if h['role'] == 'u' else 'Ownbrain'}: {h['text']}" for h in list(history)[-4:])
        data = chat_json(
            "You are Ownbrain, a private notebook assistant. Answer ONLY from the notes below. "
            "Never use outside knowledge, even if you know the answer.\n"
            f'If the notes do not contain the answer, set found to false and answer exactly "{NOT_FOUND}"\n'
            "Keep the answer short. Put the titles of the notes you used in sources.\n\n"
            f"NOTES:\n{notes}\n\n"
            + (f"RECENT CHAT:\n{recent}\n\n" if recent else "")
            + f"QUESTION: {question}\n\n"
            'Reply with JSON only: {"answer": "...", "sources": ["..."], "found": true}')
        answer = str(data.get("answer") or NOT_FOUND).strip()
        found = data.get("found") is not False and NOT_FOUND.lower().rstrip(".") not in answer.lower()
        result = {"answer": answer if found else NOT_FOUND,
                  "sources": [str(s) for s in data.get("sources") or []][:5] if found else [],
                  "found": found}
        if found and SOURCE_CHECK:
            check = chat_json(
                "Does the NOTES text clearly support the ANSWER to the QUESTION? "
                "Say false if the answer adds facts that are not in the notes.\n\n"
                f"NOTES:\n{notes}\n\nQUESTION: {question}\nANSWER: {answer}\n\n"
                'Reply with JSON only: {"supported": true}')
            if check.get("supported") is False:
                result = {"answer": NOT_FOUND, "sources": [], "found": False, "refused": answer}
    log("usage.csv", [name, question, "yes" if result["found"] else "no"])
    if not result["found"]:
        log("gaps.csv", [name, question])
    return result


def run_tests(name, say=print):
    tests = load_tests(name)
    if not tests:
        say(f'No tests yet. Add lines like "question | expected answer" to notes/{name}/_tests.txt')
        return None
    score, rows = 0, []
    for i, (q, expected) in enumerate(tests, 1):
        got = ask(name, q)["answer"]
        if expected.lower().startswith("not in my notes"):
            ok = got == NOT_FOUND
        elif got == NOT_FOUND:
            ok = False
        else:
            ok = chat_json(
                "Does the GIVEN answer mean the same thing as the EXPECTED answer? Different words are fine.\n"
                f"QUESTION: {q}\nEXPECTED: {expected}\nGIVEN: {got}\n\n"
                'Reply with JSON only: {"correct": true}').get("correct") is True
        score += ok
        rows.append({"q": q, "expected": expected, "got": got, "ok": ok})
        say(f"{i}/{len(tests)} {'RIGHT' if ok else 'WRONG'}  {q}\n      got: {got}")
    log("scores.csv", [name, score, len(tests), MODEL])
    say(f"\nScore: {score} of {len(tests)}")
    return {"score": score, "total": len(tests), "rows": rows}


def check():
    try:
        tags = requests.get(f"{OLLAMA}/api/tags", timeout=5).json()
    except requests.RequestException:
        print("Ollama is not running. Open the Ollama app (or run: ollama serve), then try again.")
        return False
    names = [m.get("name", "") for m in tags.get("models", [])]
    if not any(n == MODEL or n.startswith(MODEL + ":") for n in names):
        print(f"Ollama is running, but {MODEL} isn't downloaded. Run: ollama pull {MODEL}")
        return False
    print(f"Ready: Ollama is running with {MODEL}. Folders: {', '.join(folders()) or 'none'}")
    return True


# ---------- terminal chat ----------
def terminal_chat(name):
    folder_path(name)
    print(f"Ownbrain, folder: {name}. Type a question, or press Enter to quit.\n")
    history = []
    while True:
        q = input("You: ").strip()
        if not q:
            break
        try:
            r = ask(name, q, history)
        except requests.RequestException as err:
            print(f"Could not reach Ollama. Is it running? ({err})\n")
            continue
        src = f"\n      from: {', '.join(r['sources'])}" if r["sources"] else ""
        print(f"Brain: {r['answer']}{src}\n")
        history += [{"role": "u", "text": q}, {"role": "a", "text": r["answer"]}]


# ---------- web page ----------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            return self.send(200, (HOME / "page.html").read_bytes(), "text/html")
        if self.path == "/api/state":
            return self.send(200, {
                "model": MODEL, "stats": stats(),
                "folders": [{"name": f, "notes": [p.stem for p in note_files(f)], "tests": len(load_tests(f))}
                            for f in folders()],
                "gaps": read_log("gaps.csv")[-50:][::-1],
                "scores": read_log("scores.csv")[-20:][::-1]})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.send(403, {"error": "forbidden"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            name = str(body.get("folder", ""))
            if self.path == "/api/ask":
                return self.send(200, ask(name, str(body["question"])[:2000], body.get("history") or []))
            if self.path == "/api/test":
                return self.send(200, run_tests(name, say=lambda *_: None) or {"score": 0, "total": 0, "rows": []})
            if self.path == "/api/note":
                return self.send(200, {"saved": save_note(name, str(body["title"]), str(body["body"]))})
            if self.path == "/api/folder":
                safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip()[:60]
                if not safe:
                    raise ValueError("Give the folder a name")
                (NOTES / safe).mkdir(exist_ok=True)
                return self.send(200, {"folder": safe})
            if self.path == "/api/open":
                path = folder_path(name) if name else NOTES
                if hasattr(os, "startfile"):
                    os.startfile(path)  # opens the folder in File Explorer
                return self.send(200, {"opened": str(path)})
        except requests.RequestException:
            return self.send(503, {"error": "Could not reach Ollama. Open the Ollama app, then try again."})
        except (ValueError, KeyError) as err:
            return self.send(400, {"error": str(err)})
        self.send(404, {"error": "not found"})


def serve():
    url = f"http://127.0.0.1:{PORT}"
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)  # this computer only
    print(f"Ownbrain is running at {url}  (close this window to stop it)")
    if not os.environ.get("OWNBRAIN_NO_BROWSER"):
        threading.Timer(1, lambda: webbrowser.open(url)).start()
    server.serve_forever()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "serve":
        serve()
    elif cmd == "check":
        sys.exit(0 if check() else 1)
    elif cmd in ("ask", "test") and len(sys.argv) > 2:
        (terminal_chat if cmd == "ask" else run_tests)(sys.argv[2])
    else:
        print(__doc__)
