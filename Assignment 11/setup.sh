#!/usr/bin/env bash
# Sets up a virtual environment and installs dependencies.
# Usage:  ./setup.sh
set -e

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR=".venv"

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment in $VENV_DIR ..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
else
  echo "Virtual environment already exists at $VENV_DIR, reusing it."
fi

echo "Installing dependencies..."
"$VENV_DIR/bin/pip" install --upgrade pip -q
"$VENV_DIR/bin/pip" install -r requirements.txt -q

echo ""
echo "Done. Next steps:"
echo "  1. source $VENV_DIR/bin/activate"
echo "  2. ollama pull llama3.1 && ollama pull nomic-embed-text"
echo "  3. uvicorn app:app --reload"
echo "  4. open http://localhost:8000"
