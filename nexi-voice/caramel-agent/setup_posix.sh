#!/bin/sh
set -eu

PYTHON=${PYTHON:-python3.12}
LLM=${LLM:-1.7}

"$PYTHON" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu -r requirements.txt
.venv/bin/python download_models.py --llm "$LLM"

echo "Run .venv/bin/python agent.py from $(pwd)"
echo "Use --llm balanced or --llm fast after downloading those brains with download_models.py."
