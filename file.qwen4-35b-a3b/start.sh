#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

check_gpu_idle() {
    local processes
    processes=$(nvidia-smi --query-compute-apps=pid,process_name --format=csv,noheader)
    if [[ -n $processes ]]; then
        printf 'GPU already in use. Stop the other workload first.\n%s\n' "$processes" >&2
        exit 1
    fi
}

export LOCAL_LLM_CONTEXT=${1:-262144}
case "$LOCAL_LLM_CONTEXT" in
    262144|524288|1048576) ;;
    *) echo "Expected 262144, 524288 or 1048576 tokens." >&2; exit 2 ;;
esac
docker compose config --quiet
running=$(docker compose ps --status running -q model)
if [[ -z $running ]]; then
    check_gpu_idle
    if ! cmp -s revision.txt runtime/.verified || ! python3 bench/verify_serving.py; then
        ./download.sh
    fi
    mkdir -p runtime/cache
    check_gpu_idle
    docker compose up -d model
fi

echo "Waiting for Qwen4 on port 8036..."
started=$SECONDS
until curl --noproxy '*' -fs --max-time 3 http://127.0.0.1:8036/health >/dev/null; do
    if (( SECONDS - started >= 2100 )) || [[ -z $(docker compose ps --status running -q model) ]]; then
        docker compose logs --tail 60 model >&2
        exit 1
    fi
    sleep 5
done
./check.sh "$LOCAL_LLM_CONTEXT"
