#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
repo=meta-models/Muse-Glimmer-1.5-30B-NVFP4
unset HF_TOKEN
mkdir -p model runtime
if [[ ! -s revision.txt ]]; then
    revision=$(curl -fsSL --connect-timeout 15 "https://huggingface.co/api/models/$repo" |
        python3 -c 'import json,sys; data=sys.stdin.read(); print(json.loads(data)["sha"] if data else "")')
    [[ $revision =~ ^[a-f0-9]{40}$ ]] || exit 1
    printf '%s\n' "$revision" > revision.txt
fi
revision=$(<revision.txt)
[[ $revision =~ ^[a-f0-9]{40}$ ]] || { echo "Invalid revision.txt" >&2; exit 1; }
echo "Fetching $repo at $revision"
args=("$repo" --revision "$revision" --local-dir model)
hf download "${args[@]}"
hf cache verify "${args[@]}" --fail-on-missing-files
test -s model/processor_config.json
printf '%s\n' "$revision" > model/.verified
