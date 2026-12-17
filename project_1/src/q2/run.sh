#!/bin/bash
set -eu
cd "$(dirname "$0")"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/nlp-course"
# Prefer an explicit Python binary, otherwise reuse the existing CUDA environment.
python="${Q2_PYTHON:-python3}"
if [ -z "${Q2_PYTHON:-}" ] && [ -x "$cache/q2-openrlhf/venv/bin/python" ]; then
    python="$cache/q2-openrlhf/venv/bin/python"
    headers="$cache/q2-openrlhf/headers/usr/include"
    export CPATH="$headers/python3.14:$headers${CPATH:+:$CPATH}"
    export PYTHONPATH="$cache/q2-deps${PYTHONPATH:+:$PYTHONPATH}"
fi
export PYTORCH_ALLOC_CONF=expandable_segments:True TORCHDYNAMO_DISABLE=1
export FLA_USE_CUDA_GRAPH=0 TOKENIZERS_PARALLELISM=false
exec "$python" -Bu "$@"
