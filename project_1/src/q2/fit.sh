#!/bin/bash
# Intended for a fresh run. Existing training directories are never overwritten.
set -eu
cd "$(dirname "$0")/../.."
mkdir -p work/q2
for stage in sft dpo; do
    if [ -e "work/q2/$stage" ] || [ -e "data/q2/$stage/metrics.jsonl" ]; then
        echo "Existing $stage run. Archive its work and metrics before starting a fresh fit." >&2
        exit 1
    fi
done
src/q2/run.sh data.py
src/q2/run.sh train.py sft >work/q2/sft.log 2>&1
src/q2/run.sh train.py dpo >work/q2/dpo.log 2>&1
src/q2/run.sh demo.py --base >work/q2/base-demo.log 2>&1
for stage in sft dpo; do
    src/q2/run.sh demo.py --adapter "../../work/q2/$stage/best" --out "../../data/q2/$stage/responses.jsonl" >"work/q2/$stage-demo.log" 2>&1
done
ln -sT dpo/best work/q2/final
src/q2/run.sh results.py
