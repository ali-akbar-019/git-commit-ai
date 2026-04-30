#!/usr/bin/env python3

import subprocess
import sys
import os
import json
import urllib.request
import urllib.error

CONFIG_FILE = os.path.expanduser("~/.gcm_config.json")

# ── COLORS ───────────────────────────────────────────────────────────────────
class C:
    RESET  = "\033[0m";  BOLD  = "\033[1m";   DIM   = "\033[2m"
    GREEN  = "\033[92m"; YELLOW= "\033[93m";  CYAN  = "\033[96m"
    RED    = "\033[91m"; WHITE = "\033[97m"

def ok(m):   print(f"{C.GREEN}✔  {m}{C.RESET}")
def info(m): print(f"{C.CYAN}➜  {m}{C.RESET}")
def warn(m): print(f"{C.YELLOW}⚠  {m}{C.RESET}")
def err(m):  print(f"{C.RED}✖  {m}{C.RESET}")
def dim(m):  print(f"{C.DIM}    {m}{C.RESET}")
def p(m):    print(m)

def banner():
    print(f"""{C.CYAN}{C.BOLD}
  ██████╗  ██████╗███╗   ███╗
 ██╔════╝ ██╔════╝████╗ ████║
 ██║  ███╗██║     ██╔████╔██║
 ██║   ██║██║     ██║╚██╔╝██║
 ╚██████╔╝╚██████╗██║ ╚═╝ ██║
  ╚═════╝  ╚═════╝╚═╝     ╚═╝{C.RESET}
{C.DIM}  Git Commit AI — powered by Gemini Flash{C.RESET}
""")

# ── CONFIG ────────────────────────────────────────────────────────────────────
def load_config():
    try:
        with open(CONFIG_FILE) as f:
            return json.load(f)
    except Exception:
        return {}

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)

def setup():
    banner()
    info("First-time setup — save your Gemini API key.")
    p(f"{C.DIM}    Get free key: https://aistudio.google.com/app/apikey{C.RESET}\n")
    key = input(f"{C.WHITE}  Paste your Gemini API key: {C.RESET}").strip()
    if not key:
        err("No key entered. Aborting.")
        sys.exit(1)
    save_config({"gemini_api_key": key})
    ok(f"Key saved to {CONFIG_FILE}")
    p(f"\n{C.GREEN}{C.BOLD}  All set! Stage your files and run `gcm` in any repo.{C.RESET}\n")
    sys.exit(0)

# ── GIT ───────────────────────────────────────────────────────────────────────
def check_repo():
    r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"],
                       capture_output=True)
    if r.returncode != 0:
        err("Not inside a git repository.")
        sys.exit(1)

def staged_files():
    r = subprocess.run(["git", "diff", "--staged", "--name-only"],
                       capture_output=True)
    return r.stdout.decode("utf-8", errors="replace").strip().splitlines()

def staged_diff():
    r = subprocess.run(["git", "diff", "--staged"],
                       capture_output=True)
    return r.stdout.decode("utf-8", errors="replace").strip()

def do_commit(msg):
    r = subprocess.run(["git", "commit", "-m", msg],
                       capture_output=True, text=True)
    if r.returncode == 0:
        ok("Committed!")
        dim(r.stdout.strip())
    else:
        err("Commit failed.")
        dim(r.stderr.strip())
        sys.exit(1)

# ── GEMINI ────────────────────────────────────────────────────────────────────
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.5-flash-lite:generateContent"
)

PROMPT = """\
You are a senior developer. Analyze this git diff and return EXACTLY 3 conventional commit message options.

Staged files:
{files}

Diff:
{diff}

RULES:
- Format: type(scope): short description  (max 72 chars)
- Types: feat fix refactor chore docs style test perf ci
- Infer scope from file paths
- Option 1 (Minimal): one-liner only
- Option 2 (Detailed): one-liner + 2-3 bullet body
- Option 3 (Alternative): different type or angle

Return ONLY raw JSON, no markdown, no explanation:
{{"commits":[{{"label":"Minimal","message":"..."}},{{"label":"Detailed","message":"..."}},{{"label":"Alternative","message":"..."}}]}}
"""

def call_gemini(api_key, files, diff):
    prompt = PROMPT.format(files="\n".join(files), diff=diff[:4000])

    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 400
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{GEMINI_URL}?key={api_key}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            msg = json.loads(raw).get("error", {}).get("message", raw)
        except Exception:
            msg = raw[:200]
        err(f"Gemini error {e.code}: {msg}")
        if e.code == 429:
            warn("Rate limit hit — wait 30 seconds and try again.")
        sys.exit(1)
    except urllib.error.URLError as e:
        err(f"Network error: {e.reason}")
        sys.exit(1)

    try:
        text = body["candidates"][0]["content"]["parts"][0]["text"].strip()
        # strip markdown fences if present
        if "```" in text:
            text = text.split("```")[1].lstrip("json").strip()
        # find JSON object
        start = text.find("{")
        end   = text.rfind("}") + 1
        text  = text[start:end]
        return json.loads(text)["commits"]
    except Exception:
        err("Could not parse Gemini response.")
        dim(str(body)[:300])
        sys.exit(1)

# ── UI ────────────────────────────────────────────────────────────────────────
def show_commits(commits):
    p(f"\n{C.BOLD}{C.WHITE}  Suggested commit messages:{C.RESET}\n")
    for i, c in enumerate(commits, 1):
        lines = c["message"].replace("\\n", "\n").splitlines()
        p(f"  {C.CYAN}{C.BOLD}[{i}] {c['label']}{C.RESET}")
        p(f"  {C.WHITE}{lines[0]}{C.RESET}")
        for ln in lines[1:]:
            if ln.strip():
                p(f"  {C.DIM}{ln}{C.RESET}")
        p("")

def pick(commits):
    p(f"  {C.DIM}1-3  pick  |  e  write own  |  q  quit{C.RESET}\n")
    while True:
        choice = input(f"{C.WHITE}  Your choice: {C.RESET}").strip().lower()
        if choice == "q":
            warn("Aborted.")
            sys.exit(0)
        if choice == "e":
            msg = input(f"{C.WHITE}  Your message: {C.RESET}").strip()
            if not msg:
                warn("Empty. Aborting.")
                sys.exit(1)
            return msg
        if choice.isdigit() and 1 <= int(choice) <= len(commits):
            return commits[int(choice)-1]["message"].replace("\\n", "\n")
        warn("Enter 1, 2, 3, e, or q.")

# ── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    args = sys.argv[1:]

    if "--setup" in args or "setup" in args:
        setup()

    if "--help" in args or "-h" in args:
        banner()
        p(f"  {C.WHITE}gcm{C.RESET}          analyze staged diff and commit")
        p(f"  {C.WHITE}gcm --setup{C.RESET}  save your Gemini API key")
        p("")
        sys.exit(0)

    banner()

    cfg = load_config()
    api_key = cfg.get("gemini_api_key") or os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        warn("No API key found. Run:  gcm --setup")
        sys.exit(1)

    check_repo()

    files = staged_files()
    if not files:
        warn("Nothing staged. Run:  git add <files>")
        sys.exit(1)

    info(f"{len(files)} staged file(s):")
    for f in files:
        dim(f)
    p("")

    diff = staged_diff()
    if not diff:
        warn("Staged diff is empty.")
        sys.exit(1)

    info("Asking Gemini Flash...")
    commits = call_gemini(api_key, files, diff)
    ok("Done!\n")

    show_commits(commits)
    chosen = pick(commits)

    p(f"\n  {C.BOLD}Committing:{C.RESET} {C.GREEN}{chosen.splitlines()[0]}{C.RESET}\n")
    do_commit(chosen)
    p(f"\n{C.CYAN}{C.BOLD}  Done! Happy coding 🚀{C.RESET}\n")

if __name__ == "__main__":
    main()
