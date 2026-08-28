"""codepilot CLI - explain code, generate tests, or find bugs using a local
Ollama model.

Usage examples:
    codepilot explain path/to/file.py
    codepilot test path/to/file.py --framework pytest
    codepilot bugs path/to/file.py
    cat file.py | codepilot explain -
    codepilot models
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .client import OllamaClient, OllamaError
from .prompts import SYSTEM_PROMPT, explain_prompt, find_bugs_prompt, generate_tests_prompt

DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
DEFAULT_MODEL = os.environ.get("CODEPILOT_MODEL", "llama3")

MAX_CODE_CHARS = 60_000  # rough guard so we don't blow past small models' context windows


def read_code(source: str) -> tuple[str, str]:
    """Return (code, display_name) from a file path or '-' for stdin."""
    if source == "-":
        code = sys.stdin.read()
        return code, "<stdin>"

    path = Path(source)
    if not path.exists():
        print(f"error: file not found: {source}", file=sys.stderr)
        sys.exit(1)
    if not path.is_file():
        print(f"error: not a file: {source}", file=sys.stderr)
        sys.exit(1)

    try:
        code = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"error: could not read {source}: {exc}", file=sys.stderr)
        sys.exit(1)

    return code, str(path)


def truncate_if_needed(code: str) -> str:
    if len(code) <= MAX_CODE_CHARS:
        return code
    print(
        f"warning: input is {len(code)} chars, truncating to {MAX_CODE_CHARS} "
        "to fit model context. Consider running on a smaller file or function.",
        file=sys.stderr,
    )
    return code[:MAX_CODE_CHARS]


def build_client(args: argparse.Namespace) -> OllamaClient:
    client = OllamaClient(host=args.host, model=args.model)
    if not client.is_available():
        print(
            f"error: can't reach Ollama at {args.host}.\n"
            "Make sure Ollama is installed and running:\n"
            "  1. Install: https://ollama.com/download\n"
            "  2. Start it: `ollama serve` (or it may already be running as a service)\n"
            f"  3. Pull a model: `ollama pull {args.model}`",
            file=sys.stderr,
        )
        sys.exit(2)
    return client


def run_task(args: argparse.Namespace, build_prompt) -> None:
    code, name = read_code(args.file)
    code = truncate_if_needed(code)
    client = build_client(args)

    prompt = build_prompt(code, name)

    if args.no_stream:
        result = client.generate_full(prompt, system=SYSTEM_PROMPT, temperature=args.temperature)
        print(result)
    else:
        try:
            for chunk in client.generate(prompt, system=SYSTEM_PROMPT, temperature=args.temperature):
                print(chunk, end="", flush=True)
            print()
        except OllamaError as exc:
            print(f"\nerror: {exc}", file=sys.stderr)
            sys.exit(2)


def cmd_explain(args: argparse.Namespace) -> None:
    run_task(args, lambda code, name: explain_prompt(code, name))


def cmd_test(args: argparse.Namespace) -> None:
    run_task(args, lambda code, name: generate_tests_prompt(code, name, framework=args.framework))


def cmd_bugs(args: argparse.Namespace) -> None:
    run_task(args, lambda code, name: find_bugs_prompt(code, name))


def cmd_models(args: argparse.Namespace) -> None:
    client = OllamaClient(host=args.host)
    try:
        models = client.list_models()
    except OllamaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)
    if not models:
        print("No models found. Pull one with e.g. `ollama pull llama3`.")
        return
    print("Available models:")
    for m in models:
        print(f"  - {m}")


def add_common_args(p: argparse.ArgumentParser, needs_file: bool = True) -> None:
    if needs_file:
        p.add_argument("file", help="Path to a source file, or '-' to read from stdin")
    p.add_argument("--host", default=DEFAULT_HOST, help=f"Ollama server URL (default: {DEFAULT_HOST})")
    p.add_argument("--model", default=DEFAULT_MODEL, help=f"Model name (default: {DEFAULT_MODEL})")
    p.add_argument("--temperature", type=float, default=0.2, help="Sampling temperature (default: 0.2)")
    p.add_argument("--no-stream", action="store_true", help="Wait for the full response instead of streaming")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="codepilot",
        description="Explain code, generate tests, or find bugs using a local Ollama model.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_explain = subparsers.add_parser("explain", help="Explain what a piece of code does")
    add_common_args(p_explain)
    p_explain.set_defaults(func=cmd_explain)

    p_test = subparsers.add_parser("test", help="Generate unit tests for a piece of code")
    add_common_args(p_test)
    p_test.add_argument("--framework", default="", help="Testing framework to target (e.g. pytest, jest)")
    p_test.set_defaults(func=cmd_test)

    p_bugs = subparsers.add_parser("bugs", help="Identify likely bugs and issues in a piece of code")
    add_common_args(p_bugs)
    p_bugs.set_defaults(func=cmd_bugs)

    p_models = subparsers.add_parser("models", help="List models available on the Ollama server")
    p_models.add_argument("--host", default=DEFAULT_HOST, help=f"Ollama server URL (default: {DEFAULT_HOST})")
    p_models.set_defaults(func=cmd_models)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
