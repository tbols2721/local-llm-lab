"""Quick local checks after Hub verification and before each restart."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
model = root / "model"
snapshot = json.loads((root / "snapshot.json").read_text())
if (root / "revision.txt").read_text().strip() != snapshot["revision"]:
    raise SystemExit("revision.txt disagrees with snapshot.json")
for name, size in snapshot["sizes"].items():
    path = model / name
    if not path.is_file() or path.stat().st_size != size:
        raise SystemExit(f"Missing or truncated checkpoint file: {name}")

# --trust-remote-code loads these files. Check Git blob IDs even on offline starts.
if {p.name for p in model.glob("*.py")} != snapshot["python_blobs"].keys():
    raise SystemExit("Unexpected checkpoint Python files")
for name, expected in snapshot["python_blobs"].items():
    data = (model / name).read_bytes()
    if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != expected:
        raise SystemExit(f"Checkpoint code mismatch: {name}")

config = json.loads((model / "config.json").read_text())
text = config["text_config"]
if config["model_type"] != "qwen4_moe" or text["dtype"] != "bfloat16":
    raise SystemExit("Expected the Qwen4 MoE BF16 checkpoint")
weights = json.loads((model / "model.safetensors.index.json").read_text())["weight_map"]
if set(weights.values()) != {p.name for p in model.glob("*.safetensors")}:
    raise SystemExit("Weight shards disagree with the index")
parts = {name.split("ngram_embedding.")[1] for name in weights if "ngram_embedding." in name}
if parts != {f"shard_{i}.weight" for i in range(text["split_ngram_parts"])}:
    raise SystemExit("Missing split n-gram weights for disk offload")
print(f"Qwen4 BF16: {len(set(weights.values()))} weight files, {len(parts)} n-gram parts")
