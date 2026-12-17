#!/bin/bash
set -eu
cd "$(dirname "$0")/../../.."
python="${Q3_PYTHON:-.venv-q3/bin/python}"
exec "$python" -B -m uvicorn server:app --app-dir project_1/src/q3 --host 127.0.0.1 --port 8013
