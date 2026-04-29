# GCM — Git Commit AI 🤖

> Stop writing lazy commit messages. Stage your files, run `gcm`, done.

GCM analyzes your staged `git diff` and generates clean, conventional commit messages using **Gemini AI (free)** — right inside your Git Bash terminal.

---

## ✨ Demo Flow

```bash
git add .
gcm
```

```
  ██████╗  ██████╗███╗   ███╗
 ██╔════╝ ██╔════╝████╗ ████║
 ██║  ███╗██║     ██╔████╔██║
 ██║   ██║██║     ██║╚██╔╝██║
 ╚██████╔╝╚██████╗██║ ╚═╝ ██║
  ╚═════╝  ╚═════╝╚═╝     ╚═╝
  Git Commit Message AI — powered by Gemini

➜  Found 3 staged file(s):
    src/auth/token.py
    src/middleware/auth.py
    tests/test_auth.py

➜  Asking Gemini to analyze your diff...
✔  Got suggestions!

  Generated Commit Messages:

  [1] Minimal
  feat(auth): add JWT refresh token rotation

  [2] Detailed
  feat(auth): add JWT refresh token rotation

  - Replace static tokens with rotating refresh strategy
  - Add Redis blacklist to prevent token reuse
  - Update middleware to handle 401 auto-refresh

  [3] Alternative
  security(auth): implement refresh token rotation to prevent reuse

  Your choice: 2

✔  Commit successful!
🚀  Happy coding!
```

---

## 🚀 Installation

### Step 1 — Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/git-commit-ai.git
cd git-commit-ai
pip install .
```

### Step 2 — Get a Free Gemini API Key

1. Go to [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click **"Create API Key"** — it's completely free

### Step 3 — Setup

```bash
gcm --setup
```

Paste your API key when prompted. That's it — one time only.

---

## 📦 Usage

```bash
# Standard flow
git add .
gcm

# Or add specific files
git add src/auth.py
gcm
```

### Options at the prompt:
| Input | Action |
|-------|--------|
| `1`, `2`, `3` | Pick that commit message |
| `e` | Type your own custom message |
| `r` | Quit and re-run to regenerate |
| `q` | Quit without committing |

---

## ⚙️ Commands

```bash
gcm            # analyze staged diff and generate commit
gcm --setup    # save or update your Gemini API key
gcm --help     # show help
```

---

## 🔑 Alternative: Environment Variable

Instead of `gcm --setup`, you can set the key as an env variable:

```bash
# In your .bashrc or .bash_profile
export GEMINI_API_KEY="your-key-here"
```

---

## 💡 Commit Types (Conventional Commits)

| Type | When to use |
|------|-------------|
| `feat` | New feature |
| `fix` | Bug fix |
| `refactor` | Code change, no feature/fix |
| `chore` | Build, deps, config |
| `docs` | Documentation only |
| `style` | Formatting, no logic change |
| `test` | Adding or fixing tests |
| `perf` | Performance improvement |
| `ci` | CI/CD changes |

---

## 🛠️ Requirements

- Python 3.9+
- Git installed and in PATH
- Free Gemini API key (Google AI Studio)
- Internet connection (for Gemini API call)

---

## 📄 License

MIT — free to use, modify, share.

---

**Made with ❤️ to save developers from writing "fix stuff" forever.**
