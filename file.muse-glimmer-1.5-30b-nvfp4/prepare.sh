#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
mkdir -p runtime
docker run --rm --network none --user "$(id -u):$(id -g)" \
    -v "$PWD/model:/model:ro" -v "$PWD/runtime:/runtime" \
    -v "$PWD/prepare.py:/prepare.py:ro" --entrypoint python3 \
    "$(docker compose config --images)" /prepare.py
