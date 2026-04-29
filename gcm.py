#!/usr/bin/env python3

import subprocess
import sys
import os
import json
import re
import urllib.request
import urllib.error

CONFIG_FILE = os.path.expanduser("~/.gcm_config.json")


# ─────────────────────────────────────────────
# COLORS
# ─────────────────────────────────────────────
class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    RED = "\033[91m"
    DIM = "\033[2m"
    WHITE = "\033[97m"


def banner():
    print(f"""
{C.CYAN}{C.BOLD}
  ██████╗  ██████╗███╗   ███╗
 ██╔════╝ ██╔════╝████╗ ████║
 ██║  ███╗██║     ██╔████╔██║
 ██║   ██║██║     ██║╚██╔╝██║
 ╚██████╔╝╚██████╗██║ ╚═╝ ██║
  ╚═════╝  ╚═════╝╚═╝     ╚═╝
{C.RESET}{C.DIM}  Git Commit AI — Gemini powered{C.RESET}
""")


def p(x): print(x)
def ok(x): print(f"{C.GREEN}✔ {x}{C.RESET}")
def info(x): print(f"{C.CYAN}➜ {x}{C.RESET}")
def warn(x): print(f"{C.YELLOW}⚠ {x}{C.RESET}")
def err(x): print(f"{C.RED}✖ {x}{C.RESET}")
def dim(x): print(f"{C.DIM}{x}{C.RESET}")


# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {}


def save_config(cfg):
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)


def setup():
    banner()
    info("Setup Gemini API key")
    key = input("API key: ").strip()

    if not key:
        err("No key provided")
        sys.exit(1)

    model = input("Model (default gemini-3-flash-preview): ").strip() or "gemini-3-flash-preview"

    save_config({"gemini_api_key": key, "gemini_model": model})
    ok("Saved")
    sys.exit(0)


# ─────────────────────────────────────────────
# GIT HELPERS
# ─────────────────────────────────────────────
def check_git():
    r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], capture_output=True)
    if r.returncode != 0:
        err("Not a git repo")
        sys.exit(1)


def get_files():
    r = subprocess.run(["git", "diff", "--staged", "--name-only"], capture_output=True)
    return r.stdout.decode().splitlines()


def get_diff():
    r = subprocess.run(["git", "diff", "--staged", "--unified=3"], capture_output=True)
    raw = r.stdout.decode()

    if not raw.strip():
        return None

    # remove noise + cap size
    lines = raw.splitlines()
    filtered = [l for l in lines if not l.startswith("diff --git")]

    return "\n".join(filtered)[:2500]


def commit(msg):
    r = subprocess.run(["git", "commit", "-m", msg])
    if r.returncode == 0:
        ok("Committed!")
    else:
        err("Commit failed")
        sys.exit(1)


# ─────────────────────────────────────────────
# SAFE JSON EXTRACTOR
# ─────────────────────────────────────────────
def extract_json(text):
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        return None

    try:
        return json.loads(text[start:end + 1])
    except:
        return None


# ─────────────────────────────────────────────
# GEMINI CALL (IMPROVED QUALITY PROMPT)
# ─────────────────────────────────────────────
def call_gemini(api_key, diff, files, model):

    file_block = "\n".join(f"- {f}" for f in files)

    prompt = f"""
You are a senior staff software engineer reviewing a REAL git diff.

Your job: produce HIGH-QUALITY, NON-GENERIC conventional commit messages.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STRICT RULES (IMPORTANT)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- ONLY describe what is actually in the diff
- NEVER assume features or project intent
- NEVER write generic commits like:
  "initial commit", "update files", "improve code"
- If you are unsure → be conservative and describe code changes literally
- Every commit MUST reference actual change behavior

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OUTPUT FORMAT (STRICT JSON ONLY)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{{
  "commits": [
    {{
      "label": "Precise",
      "message": "..."
    }},
    {{
      "label": "Developer View",
      "message": "..."
    }},
    {{
      "label": "Minimal",
      "message": "..."
    }}
  ]
}}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
QUALITY REQUIREMENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Precise:
   - MUST mention WHAT changed in code (functions, logic, files)
   - If bug fix → explain bug behavior

2. Developer View:
   - include WHY change was needed based on diff
   - can include 2–4 bullet points

3. Minimal:
   - max 72 chars
   - must still reflect actual change (no fluff)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
COMMIT STYLE RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Use only:
feat | fix | refactor | chore | test | docs | perf | build | ci

Rules:
- bug fix → fix:
- new behavior → feat:
- cleanup → refactor:
- tests only → test:
- config/deps → chore:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FILES CHANGED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{file_block}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
GIT DIFF (TRUTH SOURCE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{diff}
"""

    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.15,
            "topP": 0.85,
            "topK": 30,
            "maxOutputTokens": 1200
        }
    }).encode()

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            body = json.loads(r.read().decode())
    except Exception as e:
        err(f"API error: {e}")
        sys.exit(1)

    try:
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        text = text.replace("```json", "").replace("```", "").strip()

        parsed = extract_json(text)

        if not parsed or "commits" not in parsed:
            err("Invalid model response")
            sys.exit(1)

        # extra safety: filter garbage commits
        clean = []
        for c in parsed["commits"]:
            msg = c.get("message", "")
            if len(msg.strip()) < 5:
                continue
            if "initial commit" in msg.lower():
                continue
            clean.append(c)

        return clean or parsed["commits"]

    except Exception as e:
        err(f"Parse error: {e}")
        sys.exit(1)
# ─────────────────────────────────────────────
# UI
# ─────────────────────────────────────────────
def show(commits):
    print("\nGenerated commits:\n")
    for i, c in enumerate(commits, 1):
        print(f"[{i}] {c['label']}")
        print(c["message"].split("\n")[0])
        print()


def pick(commits):
    while True:
        c = input("Pick (1-3 / e / q): ").strip()

        if c == "q":
            sys.exit(0)

        if c == "e":
            return input("Custom message: ").strip()

        if c in {"1", "2", "3"}:
            return commits[int(c) - 1]["message"]

        dim("Invalid input")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():

    if "--setup" in sys.argv:
        setup()

    banner()

    cfg = load_config()
    key = cfg.get("gemini_api_key")
    model = cfg.get("gemini_model", "gemini-3-flash-preview")

    if not key:
        err("Run --setup first")
        sys.exit(1)

    check_git()

    files = get_files()
    if not files:
        warn("No staged files")
        sys.exit(1)

    diff = get_diff()
    if not diff:
        warn("Empty diff")
        sys.exit(1)

    info("Analyzing diff with Gemini...")

    commits = call_gemini(key, diff, files, model)

    show(commits)
    msg = pick(commits)

    print(f"\nCommitting:\n{msg}\n")
    commit(msg)


if __name__ == "__main__":
    main()