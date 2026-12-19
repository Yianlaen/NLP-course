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
if [ "$1" != fit ]; then
    exec "$python" -Bu "$@"
fi
for stage in sft dpo; do
    if [ -e "../../work/q2/$stage" ] || [ -e "../../data/q2/$stage/metrics.jsonl" ]; then
        echo "Existing $stage run. Use a fresh directory." >&2
        exit 1
    fi
done
"$python" -Bu data.py
"$python" -Bu train.py sft
"$python" -Bu train.py dpo
ln -sT dpo/best ../../work/q2/final
for stage in base sft dpo render; do
    "$python" -Bu demo.py "$stage"
done
