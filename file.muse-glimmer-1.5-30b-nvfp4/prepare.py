"""Adapt the two parts vLLM's Muse implementation loads as dense tensors."""
import json
import shutil
from pathlib import Path

import torch
from safetensors.torch import load_file, save_file

src = Path("/model")
dst = Path("/runtime/serving")
dst.mkdir(exist_ok=True)
marker = dst / ".ready"
marker.unlink(missing_ok=True)
torch.set_num_threads(8)
lut = torch.tensor([0, .5, 1, 1.5, 2, 3, 4, 6, 0, -.5, -1, -1.5, -2, -3, -4, -6])


def expand(weights, name, algo):
    w = weights[name + ".weight"]
    if algo == "MXFP8":
        scale = weights.pop(name + ".weight_scale_inv")
        assert scale.dtype == torch.uint8 and scale.max() < 255
        result = w.float().view(*scale.shape, 32) * torch.exp2(scale.float() - 127).unsqueeze(-1)
        return result.flatten(1).bfloat16()
    assert algo == "W4A16_NVFP4" and w.dtype == torch.uint8
    scale = weights.pop(name + ".weight_scale")
    global_scale = weights.pop(name + ".weight_scale_2")
    out = torch.empty((w.size(0), w.size(1)*2), dtype=torch.bfloat16)
    for i in range(0, len(w), 1024):
        rows = slice(i, i+1024)
        packed = w[rows]
        indices = torch.stack((packed & 15, packed >> 4), dim=-1)
        blocks = lut[indices.long()].reshape(len(packed), -1, 16)
        out[rows] = (blocks * (scale[rows].float() * global_scale).unsqueeze(-1)).flatten(1)
    return out


def read(path):
    return json.loads((src / path).read_text())


def write(path, content):
    (dst / path).write_text(json.dumps(content, indent=2) + "\n")


config = read("config.json")
hf = read("hf_quant_config.json")
quant = config["quantization_config"]
index = read("model.safetensors.index.json")
mapping = index["weight_map"]
adapt = {}
for name, spec in list(quant["quantized_layers"].items()):
    if name == "model.language_model.embed_tokens" or name.startswith("model.vision_tower."):
        adapt.setdefault(mapping[name + ".weight"], {})[name] = spec["quant_algo"]
        for q in [quant, hf["quantization"]]:
            del q["quantized_layers"][name]
            q["exclude_modules"].append(name)
assert sum(map(len, adapt.values())) == 301
for path in sorted(src.iterdir()):
    if not path.is_file() or path.name.startswith(".") or path.name in (
            "model.safetensors.index.json", "config.json", "hf_quant_config.json"):
        continue
    target = dst / path.name
    if path.name not in adapt:
        shutil.copyfile(path, target)
        continue
    print("Expanding", path.name, flush=True)
    tensors = load_file(path)
    before = sum(t.nbytes for t in tensors.values())
    for name, algo in adapt[path.name].items():
        tensors[name + ".weight"] = expand(tensors, name, algo)
    index["metadata"]["total_size"] += sum(t.nbytes for t in tensors.values()) - before
    for key in list(mapping):
        if mapping[key] == path.name and key not in tensors:
            del mapping[key]
    save_file(tensors, target, metadata={"format": "pt"})
    del tensors
write("config.json", config)
write("hf_quant_config.json", hf)
write("model.safetensors.index.json", index)
marker.write_text((src / ".verified").read_text())
