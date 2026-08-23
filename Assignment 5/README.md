# Generate Commit Message

This project provides a Python script that reads a git diff, sends a summary to the Groq API (OpenAI-compatible), and generates a high-quality, conventional commit message. It can optionally commit the changes for you.

## Prerequisites

- Python 3.x
- Git installed and accessible from the command line
- A [Groq API Key](https://console.groq.com/keys)

## Setup

1. Clone or navigate to the repository directory.
2. (Optional but recommended) Create and activate a virtual environment.
3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

4. Set your Groq API key as an environment variable:

```bash
export GROQ_API_KEY="your_groq_api_key_here"
```

## Usage

Run the script from the command line:

```bash
python generate_commit_message.py [OPTIONS]
```

### Options

- **Default behavior**: Summarize staged changes only and print the generated commit message.
  ```bash
  python generate_commit_message.py
  ```

- **`--all`**: Include unstaged changes as well (diffs against `HEAD` instead of `--cached`).
  ```bash
  python generate_commit_message.py --all
  ```

- **`--commit`**: Ask for confirmation and then automatically execute the `git commit` command using the generated message.
  ```bash
  python generate_commit_message.py --commit
  ```

- **`--yes` / `-y`**: Skip the confirmation prompt and commit immediately (must be used with `--commit`).
  ```bash
  python generate_commit_message.py --commit --yes
  ```

- **`--repo <path>`**: Specify a path to the git repository you want to diff (defaults to the current directory).
  ```bash
  python generate_commit_message.py --repo /path/to/your/repo
  ```

- **`--model <model_id>`**: Specify a different Groq model to use (defaults to `openai/gpt-oss-120b`).
  ```bash
  python generate_commit_message.py --model llama3-70b-8192
  ```

- **`--max-chars <int>`**: Max characters of the diff to send to the API to avoid hitting context limits (defaults to 12000).
