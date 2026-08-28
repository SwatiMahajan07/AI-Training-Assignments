"""Prompt templates for each CLI task.

Keeping these in one place makes it easy to tune output quality without
touching CLI plumbing, and makes the "prompt engineering" part of the
assignment visible and easy to grade/tweak.
"""

SYSTEM_PROMPT = (
    "You are a precise, senior-level software engineering assistant embedded "
    "in a command-line tool. You analyze source code that is pasted into your "
    "context. Be concrete and reference actual line content, function names, "
    "and variables from the code you were given. Avoid generic filler advice. "
    "Format your response in plain text or Markdown suitable for a terminal."
)


def explain_prompt(code: str, filename: str = "") -> str:
    header = f"File: {filename}\n" if filename else ""
    return f"""{header}Explain the following code for a developer who is new to this codebase.

Cover, briefly:
1. What the code's overall purpose is
2. How it works, step by step, for the non-obvious parts
3. Key functions/classes and what each is responsible for
4. Any notable dependencies, side effects, or assumptions

Keep it concise and skip explaining trivial lines (e.g. simple imports, obvious variable assignment).

```
{code}
```"""


def generate_tests_prompt(code: str, filename: str = "", framework: str = "") -> str:
    header = f"File: {filename}\n" if filename else ""
    framework_note = (
        f"Use the {framework} testing framework."
        if framework
        else "Infer the appropriate testing framework from the language "
        "(e.g. pytest for Python, jest for JavaScript/TypeScript, "
        "JUnit for Java) and state which one you chose."
    )
    return f"""{header}Write unit tests for the following code.

{framework_note}

Requirements:
- Cover normal/expected inputs, edge cases, and error conditions
- Use clear, descriptive test names that explain what is being verified
- Include brief comments only where the reasoning for a test case isn't obvious
- Output complete, runnable test code (imports included), not just snippets

```
{code}
```"""


def find_bugs_prompt(code: str, filename: str = "") -> str:
    header = f"File: {filename}\n" if filename else ""
    return f"""{header}Review the following code for bugs and correctness issues.

For each issue found, report:
- The approximate location (function name or line content)
- What is wrong and why it's a problem (e.g. off-by-one, race condition, unhandled exception, type mismatch, resource leak, logic error)
- A concrete suggested fix (a code snippet if helpful)

Focus on real, likely bugs rather than style preferences. If you also notice security concerns (e.g. injection, unsafe deserialization, missing input validation) or obvious performance issues, list those separately at the end.

If you find no bugs, say so plainly rather than inventing issues.

```
{code}
```"""
