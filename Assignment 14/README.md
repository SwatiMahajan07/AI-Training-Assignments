# Support Email Classifier — Promptfoo Eval

Classifies support emails into `billing`, `technical`, or `general` using
a single prompt run against two different LLM providers, graded automatically
with [Promptfoo](https://promptfoo.dev).

## Files

- `prompt.txt` — the classification prompt (uses `{{email}}` as the variable)
- `tests.csv` — 20 labeled test cases (`email`, `expected_category`)
- `promptfooconfig.yaml` — eval config; defines providers, prompt, tests, and grading
- `results.json` — generated after running the eval

## 1. Install Promptfoo

```bash
npm install -g promptfoo
```

## 2. Set up your two providers

Pick any two of the following (config is pre-wired for Groq + Ollama):

**Groq** (cloud, free tier, fast)
```bash
export GROQ_API_KEY=your_key_here
```

**Ollama** (fully local, no API key)
```bash
# install from https://ollama.com, then:
ollama pull llama3.1
ollama serve   # if not already running
```

**Gemini** (cloud, alternative — uncomment the block in promptfooconfig.yaml)
```bash
export GOOGLE_API_KEY=your_key_here
```

## 3. Run the eval

```bash
cd email-classifier-eval
promptfoo eval
```

## 4. View results

```bash
promptfoo view
```

This opens a browser UI with a grid: each row is a test case, each column is
a model, with pass/fail, latency, and the raw output visible per cell.

## Notes on the test set

18 of the 20 cases are unambiguous (6 billing, 6 technical, 6 general).
2 cases are deliberately ambiguous — a billing complaint about a broken
paid feature, and a login failure triggered by a plan downgrade — to see
where the two models disagree. These are good discussion points for a
model-comparison write-up: which model leans on the *root cause* vs. the
*surface symptom* when categories overlap.

## Suggested write-up structure

1. **Setup** — prompt used, providers compared
2. **Results table** — accuracy per model (X/20), plus per-category accuracy
3. **Disagreements** — list the specific cases where the two models diverged
   and your read on which one got it "more right" and why
4. **Failure modes** — any systematic bias (e.g. one model defaulting to
   `general` when unsure, or being inconsistent with output formatting)
5. **Conclusion** — which model you'd ship with for this task, and why
