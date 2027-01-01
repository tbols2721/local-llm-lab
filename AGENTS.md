# Local LLM lab

- Preserve the distinction between deployable examples and client-only profiles. Keep the source configurations portable and explain platform/GPU requirements.
- Keep serving examples loopback-only by default. Do not expose ports, weaken authentication or isolation, or change trust-remote-code settings without review.
- Routine checks must not start containers, run GPU or model workloads, download model weights, invoke APIs, or modify the user's Codex profiles. Use synthetic input for CPU-only checks.
- Never commit credentials, real conversations, private configs, model weights, or benchmark logs. Preserve source references, notices, revision pins and license terms; do not claim that pinned third-party artifacts were verified unless they were.
- Before a commit, run `python3 .github/check_source.py` from the root. This checks scoped Python AST, shell syntax, JSON/TOML and selected credential signatures; it does not validate Compose semantics, run servers, or establish complete security coverage. See `.github/SOURCE-INTEGRITY.md`.
