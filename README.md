# Local LLM on DGX Spark

Source-only examples for running local language models with vLLM and configuring a
local Codex client. This public edition contains no model weights, personal
configuration, logs, prompts from real sessions, or published benchmark results.

## Included examples

| Model | Directory | Host port | Base client profile |
| --- | --- | --- | --- |
| [Qwen4 35B A3B BF16](https://huggingface.co/Qwen/Qwen4-35B-A3B) | [Qwen4](file.qwen4-35b-a3b/) | 8036 | qwen4 |
| [Muse Glimmer 1.5 BF16](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) | [Muse BF16](file.muse-glimmer-1.5-30b-bf16/) | 8035 | muse-bf16 |
| [Muse Glimmer 1.5 NVFP4](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4) | [Muse NVFP4](file.muse-glimmer-1.5-30b-nvfp4/) | 8034 | muse |
| [Nemotron Labs Cascade 3](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B) | [Cascade](file.nemotron-labs-cascade-3-30b-a3b/) | 8033 | cascade |

[NemoChonk Nano](file.nemochonk-nano-95b-a7b-preview/codex-client/) and
[NemoChonk DFlash-2](file.nemochonk-nano-95b-a7b-preview-dflash2/codex-client/)
also have client templates. These two are **client examples only**, not deployable
servers in this edition. Their custom server builds are not included.

## Inspect examples before running

The deployment examples target Linux ARM64 with an NVIDIA DGX Spark, a working
GPU container runtime, Docker Compose, Bash, curl, Python 3.11+, and the Hugging
Face CLI. They are not general-purpose x86 deployments. Check available disk,
memory, GPU compatibility, container/model provenance and licenses before use.
Downloads can be large. The Qwen and Cascade examples include
`--trust-remote-code`; that option executes model-supplied Python. Review the
pinned model source before launch. Container tags/digests and model repository
revisions describe the source configuration; this edition does not independently
attest to third-party content or current availability.

Servers bind to loopback. Do not expose them externally without authentication
and appropriate isolation. Only run one GPU-heavy service at a time. Example
shell commands (do not run before the checks above):

```bash
cd file.qwen4-35b-a3b
./start.sh
./check.sh
./stop.sh
```

The 512K and 1M launchers configure a larger model context; they do not prove
usable context length, quality, memory headroom, or throughput. Start scripts may
download missing models. Check scripts contact the loopback model service and can
create missing Codex profile files in `$CODEX_HOME` (default `~/.codex`).
They preserve conflicting existing files.

## Offline verification

```bash
python3 -m unittest discover -s tests -v
```

The tests exercise synthetic model listings and temporary client directories; no
models or API services are used. They validate matched profile/catalog windows,
existing-file conflicts, formatting and repeat installation. The deployment
scripts are examples; no GPU runtime, live model or performance test is claimed
for this public edition.

## Third-party sources

Deployment depends on [vLLM](https://github.com/vllm-project/vllm), [Docker
Compose](https://github.com/docker/compose), [Hugging Face Hub](https://github.com/huggingface/huggingface_hub)
and the upstream model repositories linked above. The Muse assistants are
referenced by the download scripts at their upstream repositories. Client
templates are for [Codex](https://github.com/openai/codex).
Third-party components are obtained separately under their own terms. No new
general redistribution license is granted by this edition.
