#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export LOCAL_LLM_CONTEXT=${1:-262144}
case "$LOCAL_LLM_CONTEXT" in
    262144|524288|1048576) ;;
    *) echo "Expected 262144, 524288 or 1048576 tokens." >&2; exit 2 ;;
esac
export LOCAL_LLM_MEMORY=0.62
if [[ $LOCAL_LLM_CONTEXT == 1048576 ]]; then
    export LOCAL_LLM_MEMORY=0.75
fi
docker compose config --quiet
running=$(docker compose ps --status running -q model)
if [[ -z $running ]]; then
    if [[ ! -s revision.txt || ! -s model/.verified || ! -s model/config.json ||
          ! -s model/scripts/nano_v3_reasoning_parser.py ]] || ! cmp -s revision.txt model/.verified; then
        ./download.sh
    fi
    mkdir -p runtime
    processes=$(nvidia-smi --query-compute-apps=pid,process_name --format=csv,noheader)
    if [[ -n $processes ]]; then
        printf 'GPU already in use. Stop the other workload first.\n%s\n' "$processes" >&2
        exit 1
    fi
    docker compose up -d model
fi

echo "Waiting for Cascade 3 on port 8033..."
started=$SECONDS
until curl --noproxy '*' -fs --max-time 3 http://127.0.0.1:8033/health >/dev/null; do
    if (( SECONDS - started >= 1800 )) || [[ -z $(docker compose ps --status running -q model) ]]; then
        docker compose logs --tail 60 model >&2
        exit 1
    fi
    sleep 5
done
./check.sh "$LOCAL_LLM_CONTEXT"
