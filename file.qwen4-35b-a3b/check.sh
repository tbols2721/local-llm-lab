#!/usr/bin/env bash
set -euo pipefail
api=http://127.0.0.1:8036
request() { curl --noproxy '*' --max-time 240 -fsS "$@"; }
request "$api/health" >/dev/null
request "$api/v1/models" | python3 "$(dirname -- "$0")/../model_context.py" qwen4 "$(dirname -- "$0")" "$@"
request "$api/v1/chat/completions" -H 'Content-Type: application/json' \
    -d '{"model":"qwen4-35b-a3b","messages":[{"role":"user","content":"Reply with the single word READY."}],"temperature":0,"max_tokens":128,"chat_template_kwargs":{"reasoning_effort":"off"}}' |
    python3 -c '
import json, sys
reply = json.load(sys.stdin)["choices"][0]["message"]["content"]
if (reply or "").strip() != "READY":
    sys.exit(f"Unexpected chat reply: {reply!r}")
print("Qwen4 chat:", reply.strip())
'
request "$api/v1/responses" -H 'Content-Type: application/json' \
    -d '{"model":"qwen4-35b-a3b","input":"What is 19 plus 24? Reply only with the number.","temperature":0,"max_output_tokens":1024,"reasoning":{"effort":"low"},"store":false}' |
    python3 -c '
import json, sys
data = json.load(sys.stdin)
answer = "".join(p["text"] for m in data["output"] if m["type"] == "message"
                 for p in m["content"] if p["type"] == "output_text").strip()
if answer != "43":
    sys.exit(f"Unexpected Responses API reply: {answer!r}")
print("Qwen4 Responses API:", answer)
'
