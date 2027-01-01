# Pipeline, architecture and maintenance guide

## Scope and architecture

Local LLM Lab. Source-only serving examples for Linux ARM64 DGX Spark. Four example directories cover Qwen4, Muse Glimmer BF16, Muse Glimmer NVFP4 and Nemotron Cascade serving via vLLM and Docker Compose, with client templates. The two NemoChonk variants contain client templates only, not custom server implementations. `model_context.py` contains offline synthetic profile/catalog context reconciliation. `tests/test_model_context.py` tests matching context, formatting, conflicts and repeat install in temporary directories. Published source configurations are not evidence of model availability or successful serving.

This page records the committed workflow, source checks and branch policy, not a guarantee that all teaching materials, dependencies, hardware or external services have been tested. Read [README.md](README.md) and [AGENTS.md](AGENTS.md) before changes. Configuration reviewed 2027-01-01 at [ee0710c8a224](https://github.com/tbols2721/local-llm-lab/tree/ee0710c8a224118f334a96a87025d749d4fa5751).

## CI workflow and scope

[Offline source integrity](.github/workflows/source-integrity.yml) triggers on pull requests, pushes to main, and manual dispatch. One job `static` on Ubuntu 24.04, timeout 10 minutes, checks out the reviewed snapshot through a SHA-pinned Actions checkout with `persist-credentials: false`, then runs `python3 .github/check_source.py`. Workflow permissions are `contents: read`. There is no build, test-execution, release, signing, deployment or publication job. Manual dispatch only repeats the static checker.

[Source integrity scope](.github/SOURCE-INTEGRITY.md): `AGENTS.md`, `.github/`, the `file.` directory prefix, `model_context.py`, `tests/`, `README.md` and `PIPELINE.md`. It excludes ignored model downloads, runtime files, logs, reports and private client state.

## Local checks and dependencies

Use Python 3.11+ (standard library including tomllib), Git and Bash in an isolated source checkout. The check is a safe static entry point, without model/runtime imports or training.

```sh
python3 .github/check_source.py
git diff --check
```

After the static checker, run `python3 -m unittest discover -s tests -v` locally. Use synthetic inputs only. Deployment prerequisites in README are ARM64 Spark with GPU container runtime, Docker Compose, Bash/curl/Python 3.11+ and upstream CLI. None is required for the scoped static check except Python 3.11+ and Bash. Validate credentials and license authorization separately; do not install model runtimes in CI.

## Security, provenance and known limitations

The checker enumerates tracked paths, rejects unsafe/symlink paths within the configured text scope, reads UTF-8 text and fails on selected high-confidence credential signatures (credential type and filename only, value withheld). Its self-test uses synthetic signatures. It parses Python AST, JSON/notebook structure, TOML and shell syntax, but does not execute course or model code, validate YAML semantics or check every possible security issue. It does not scan history, ignored files, all possible credential formats or binary inputs. No dedicated Gitleaks, CodeQL, dependency/advisory or runner OS vulnerability scan is configured. Do not call a green static result a complete security audit.

The static checker does not validate Docker Compose/YAML semantics, image digest availability, remote model source, GPU compatibility or storage headroom. The separate CPU-only unit tests use synthetic model listings and temporary client directories; they are **not currently invoked by the checked-in CI workflow**. Run them manually for local changes. No network server/API call or actual Codex profile mutation occurs in these unit tests.

No custom secret name is referenced by the workflow. Only GitHub's implicit short-lived checkout token is used under contents-read permissions with no retention; do not print it or add broad credentials. No cloud API key, model provider key, learner data, credentials, private paths or real outputs belong in source or test logs. If a credential is confirmed exposed, revoke or rotate it and separately review history. Preserve source notices and original license terms; do not infer redistribution permission from an existing URL, hash or public repository.

## Protected branch and release policy

Main has active default-branch deletion/non-fast-forward protections. The Verified merge checks ruleset requires normal pull requests, resolved review threads, and successful up-to-date `static` check; the approval count is zero but independent review remains normal project practice. There are no bypass actors. Version-tag patterns `v*`, `rust-v*` and numeric-leading tags cannot be updated/deleted. No version or release is created for a documentation change.

A main merge updates configuration examples only; no Docker build/push, model download, service start, endpoint or developer profile installation. `start.sh`, `check.sh`, `stop.sh` in serving examples are separate authorized real operations. Some start code can fetch missing model files; check scripts contact the loopback service and may create missing local Codex profiles while preserving conflicts. Qwen and Cascade configure `--trust-remote-code`, which is a model-supplied Python execution boundary, not safety evidence from a pinned digest. Never run it in CI. Do not expose loopback servers to external traffic. To undo an authorized launch use the matching documented stop script, review existing user services and retain local artifacts. Large-context configuration is not evidence of usable context/performance. Do not change third-party license notices or claim model rights.

## Failure handling

Inspect the exact failing job and its candidate SHA. Fix the underlying invalid path, parsing error, manifest inconsistency or confirmed credential problem; never add an ignore pattern to conceal an actual finding. If a legitimate new document is added, extend only the exact intended scope entry, not the broad scope or credential rules. Revalidate before normal PR merge and verify main checks separately. Revert through a reviewed PR instead of rewriting history. Keep previous known-good source, current local data, rights metadata and learner state intact. Document what was actually checked and what was outside scope.
