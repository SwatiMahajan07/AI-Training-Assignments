#!/usr/bin/env python3
"""
generate_commit_message.py

Reads a git diff, sends a summary to the Groq API (OpenAI-compatible),
and generates a commit message. Optionally commits with the result.

Usage:
    export GROQ_API_KEY="gsk_..."
    python generate_commit_message.py                # staged changes, print message
    python generate_commit_message.py --all           # include unstaged changes too
    python generate_commit_message.py --commit         # confirm, then git commit
    python generate_commit_message.py --model openai/gpt-oss-120b
"""

import argparse
import os
import subprocess
import sys
import textwrap

try:
    from openai import OpenAI
except ImportError:
    print(
        "Missing dependency 'openai'. Install it with:\n"
        "    pip install openai\n",
        file=sys.stderr,
    )
    sys.exit(1)

MAX_DIFF_CHARS = 12000  # rough guard so we don't blow past context limits

SYSTEM_PROMPT = textwrap.dedent(
    """\
    You are an expert software engineer writing git commit messages.
    Given a git diff, produce a single, high-quality commit message.

    Rules:
    - First line: a concise conventional-commit style summary
      (e.g. "feat: add retry logic to fetch client"), <= 72 characters.
    - Leave one blank line, then 1-4 short bullet points explaining
      *why* the change was made and any notable details, if useful.
    - Do not restate the whole diff. Do not add generic filler
      ("this commit updates files"). Be specific and grounded in the
      actual diff content.
    - If the diff is empty or trivial, say so plainly.
    - Output ONLY the commit message text. No markdown fences, no
      preamble, no explanation of your reasoning.
    """
)


def run_git_diff(include_unstaged: bool, repo_dir: str) -> str:
    """Return the diff to summarize. Staged by default; --all includes unstaged too."""
    if include_unstaged:
        cmd = ["git", "diff", "HEAD"]
    else:
        cmd = ["git", "diff", "--cached"]

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, check=True, cwd=repo_dir
        )
    except FileNotFoundError:
        print("Error: git is not installed or not on PATH.", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"Error running git diff: {e.stderr}", file=sys.stderr)
        sys.exit(1)

    return result.stdout


def truncate_diff(diff: str, max_chars: int = MAX_DIFF_CHARS) -> str:
    """Trim an overly large diff, keeping head and tail for context."""
    if len(diff) <= max_chars:
        return diff

    half = max_chars // 2
    head = diff[:half]
    tail = diff[-half:]
    omitted = len(diff) - max_chars
    return (
        f"{head}\n\n"
        f"... [diff truncated, {omitted} characters omitted] ...\n\n"
        f"{tail}"
    )


def generate_commit_message(diff: str, model: str) -> str:
    client = OpenAI(
        api_key=os.environ.get("GROQ_API_KEY"),
        base_url="https://api.groq.com/openai/v1",
    )

    user_prompt = f"Here is the git diff:\n\n{diff}"

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
    )

    return response.choices[0].message.content.strip()


def commit_with_message(message: str, repo_dir: str) -> None:
    try:
        subprocess.run(["git", "commit", "-m", message], check=True, cwd=repo_dir)
    except subprocess.CalledProcessError as e:
        print(f"git commit failed: {e}", file=sys.stderr)
        sys.exit(1)


def confirm_commit(message: str) -> str | None:
    """
    Show the message and ask the user to approve, edit, or cancel.
    Returns the (possibly edited) message to commit, or None to cancel.
    """
    while True:
        choice = input("Commit with this message? [y]es / [e]dit / [n]o: ").strip().lower()
        if choice in ("y", "yes"):
            return message
        if choice in ("n", "no"):
            return None
        if choice in ("e", "edit"):
            print("Enter your edited message. Finish with an empty line:")
            lines = []
            while True:
                line = input()
                if line == "":
                    break
                lines.append(line)
            edited = "\n".join(lines).strip()
            if not edited:
                print("Empty message, ignoring edit.")
                continue
            return edited
        print("Please answer y, e, or n.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a git commit message from the current diff using ChatGPT."
    )
    parser.add_argument(
        "--repo",
        default=".",
        help="Path to the git repo to diff (default: current directory).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Include unstaged changes as well (diff against HEAD instead of --cached).",
    )
    parser.add_argument(
        "--model",
        default="openai/gpt-oss-120b",
        help="Groq model to use (default: openai/gpt-oss-120b).",
    )
    parser.add_argument(
        "--commit",
        action="store_true",
        help="Commit with the generated message (you'll be asked to confirm/edit first).",
    )
    parser.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Skip the confirmation prompt and commit immediately (only used with --commit).",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=MAX_DIFF_CHARS,
        help=f"Max diff characters sent to the API (default: {MAX_DIFF_CHARS}).",
    )
    args = parser.parse_args()

    if not os.environ.get("GROQ_API_KEY"):
        print(
            "Error: GROQ_API_KEY environment variable is not set.",
            file=sys.stderr,
        )
        sys.exit(1)

    repo_dir = os.path.abspath(args.repo)
    if not os.path.isdir(repo_dir):
        print(f"Error: {repo_dir} is not a directory.", file=sys.stderr)
        sys.exit(1)

    diff = run_git_diff(include_unstaged=args.all, repo_dir=repo_dir)

    if not diff.strip():
        scope = "working tree + staged" if args.all else "staged"
        print(f"No changes found ({scope}). Nothing to summarize.")
        sys.exit(0)

    diff = truncate_diff(diff, args.max_chars)

    print("Generating commit message...", file=sys.stderr)
    message = generate_commit_message(diff, args.model)

    print("\n----- Suggested commit message -----\n")
    print(message)
    print("\n-------------------------------------\n")

    if args.commit:
        if args.yes:
            final_message = message
        else:
            final_message = confirm_commit(message)

        if final_message is None:
            print("Commit cancelled.")
            sys.exit(0)

        commit_with_message(final_message, repo_dir)
        print("Committed successfully.")


if __name__ == "__main__":
    main()