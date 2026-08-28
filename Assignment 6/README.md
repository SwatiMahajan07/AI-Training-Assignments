# codepilot

A CLI tool that uses a **locally running Ollama model** to explain code,
generate unit tests, or identify bugs — no code or data leaves your machine.

## How it works

```
 you                    codepilot CLI                 Ollama (local)
 ────                    ─────────────                 ───────────────
 codepilot explain  ──▶  reads file/stdin  ──▶  builds  ──▶  POST /api/generate
 file.py                 truncates if huge      prompt       (streaming)
                                                              │
                          prints tokens as   ◀────────────────┘
                          they stream back
```

- `ollama_cli/client.py` — thin `requests`-based wrapper around Ollama's
  local REST API (`/api/generate`, `/api/tags`). Handles streaming and
  connection errors.
- `ollama_cli/prompts.py` — the actual prompt templates for `explain`,
  `test`, and `bugs`. Tune these to change output quality/style.
- `ollama_cli/cli.py` — argparse-based command-line interface and I/O
  (reading files/stdin, error handling, wiring flags to the client).

## Setup

**1. Install Ollama** (one-time, does the actual model inference):

- macOS/Windows: download from https://ollama.com/download
- Linux: `curl -fsSL https://ollama.com/install.sh | sh`

**2. Start the Ollama server** (often auto-starts after install):

```bash
ollama serve
```

**3. Pull a model.** Something in the 7-8B range is a good balance of
speed/quality on a laptop; code-specialized models tend to do better at
these tasks:

```bash
ollama pull llama3        # general purpose, solid default
# or
ollama pull codellama     # code-specialized
ollama pull qwen2.5-coder # strong at code tasks, smaller footprint options available
```

**4. Create a virtual environment and install codepilot:**

```bash
cd codepilot

# create the virtual environment
python3 -m venv venv

# activate it
source venv/bin/activate       # macOS/Linux
venv\Scripts\activate          # Windows (cmd/PowerShell)

# install dependencies and the CLI itself
pip install -r requirements.txt
pip install -e .               # installs the `codepilot` command
```

Whenever you come back to a new terminal session, re-activate the
environment first with `source venv/bin/activate` (or the Windows
equivalent) before running `codepilot`. To leave the environment, run
`deactivate`.

(If you'd rather not install it as a package, you can also just run
`python -m ollama_cli.cli <command> ...` from inside the activated
environment.)

## Usage

```bash
# Explain a file
codepilot explain examples/buggy_sample.py

# Generate tests (auto-detects framework, or specify one)
codepilot test examples/buggy_sample.py --framework pytest

# Find bugs
codepilot bugs examples/buggy_sample.py

# Read from stdin instead of a file
cat examples/buggy_sample.py | codepilot bugs -

# List models available on your Ollama server
codepilot models

# Use a different model or remote-ish host
codepilot explain file.py --model codellama --host http://localhost:11434

# Get the full response at once instead of streaming
codepilot explain file.py --no-stream
```

Try it end-to-end on the included `examples/buggy_sample.py` — it has five
intentional bugs (division by zero, an implicit `None` return, a mutable
default argument, a shared class-level attribute, and an unclosed file
handle) to sanity-check that the `bugs` command actually catches real
issues.

## Design notes / things worth calling out in a writeup

- **Streaming by default** — mirrors `ollama run`'s UX and gives faster
  perceived response time on longer files.
- **Low default temperature (0.2)** — these are analytical tasks
  (explain/test/find-bugs), not creative writing, so we want the model to
  be consistent rather than exploratory.
- **Context length guard** — very large files are truncated with a warning
  rather than silently failing or erroring, since small local models often
  have limited context windows.
- **`file` accepts `-` for stdin** — lets the tool compose with shell
  pipelines (`git show HEAD:foo.py | codepilot explain -`).
- **Clear failure mode** — if Ollama isn't running or the model isn't
  pulled, the tool fails fast with the exact commands to fix it, rather
  than a raw connection-refused traceback.

## Possible extensions

- Add a `diff`/`review` subcommand that takes a git diff and reviews just
  the changed lines.
- Add `--json` output mode for piping into other tooling.
- Cache responses keyed on file hash + task, to avoid re-running identical
  prompts.
- Add a `--context-file` flag to include related files (e.g. imports) for
  better-informed explanations.
