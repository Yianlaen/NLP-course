#!/bin/bash
set -eu
cd "$(dirname "$0")/../../.."
python="${Q3_PYTHON:-.venv-q3/bin/python}"
exec "$python" -B -m streamlit run project_1/src/q3/app.py \
    --server.address 127.0.0.1 --server.port 8013 --server.headless true \
    --browser.gatherUsageStats false --client.toolbarMode minimal --theme.primaryColor '#17685c'
