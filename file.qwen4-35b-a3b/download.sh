#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
unset HF_TOKEN
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1
revision=$(<revision.txt)
[[ $revision =~ ^[a-f0-9]{40}$ ]] || { echo "Invalid revision.txt" >&2; exit 1; }
mkdir -p model runtime
rm -f runtime/.verified
args=(Qwen/Qwen4-35B-A3B --revision "$revision" --local-dir model)
hf download "${args[@]}"
hf cache verify "${args[@]}" --fail-on-missing-files
python3 bench/verify_serving.py
cp revision.txt runtime/.verified
