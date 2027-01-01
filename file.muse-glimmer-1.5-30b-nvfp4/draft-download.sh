#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
unset HF_TOKEN
args=(meta-models/Muse-Glimmer-1.5-30B-NVFP4-assistant --revision "$(<draft-revision.txt)" --local-dir runtime/draft)
hf download "${args[@]}"
hf cache verify "${args[@]}" --fail-on-missing-files
cp draft-revision.txt runtime/draft/.verified
