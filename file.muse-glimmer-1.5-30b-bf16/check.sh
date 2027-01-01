#!/usr/bin/env bash
set -euo pipefail
api=http://127.0.0.1:8035
get() { curl --noproxy '*' --max-time 240 -fsS "$@"; }
get "$api/health" >/dev/null
get "$api/v1/models" | python3 "$(dirname -- "$0")/../model_context.py" muse-bf16 "$(dirname -- "$0")" "$@"
get "$api/v1/chat/completions" -H 'Content-Type: application/json' \
    -d '{"model":"muse-glimmer-1.5-bf16","messages":[{"role":"user","content":"Reply with the single word READY."}],"temperature":0,"max_tokens":512,"reasoning_effort":"low"}' |
    python3 -c '
import json,sys
reply = json.load(sys.stdin)["choices"][0]["message"]["content"]
if not reply or not reply.strip():
    sys.exit("No final answer returned")
print("Muse Glimmer 1.5 BF16 reply:", reply.strip())
'
