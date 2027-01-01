"""Confirm that the adaptation preserved all tensors outside the selected modules."""
import json
import mmap
from pathlib import Path

root = Path(__file__).resolve().parents[1]
original = root / "model"
serving = root / "runtime/serving"


def header(data):
    offset = int.from_bytes(data[:8], "little") + 8
    tensors = json.loads(data[8:offset])
    tensors.pop("__metadata__", None)
    return offset, tensors


def view(data, offset, tensor):
    start, end = tensor["data_offsets"]
    return memoryview(data)[offset+start:offset+end]


checked = expanded = 0
for source in sorted(original.glob("*.safetensors")):
    with source.open("rb") as a, (serving/source.name).open("rb") as b, \
            mmap.mmap(a.fileno(), 0, access=mmap.ACCESS_READ) as x, \
            mmap.mmap(b.fileno(), 0, access=mmap.ACCESS_READ) as y:
        left, first = header(x)
        right, second = header(y)
        for key, spec in first.items():
            if key.startswith(("model.vision_tower.", "model.language_model.embed_tokens.")):
                if ".weight_scale" in key:
                    assert key not in second, key
                    continue
                if spec["dtype"] in ("U8", "F8_E4M3"):
                    assert second[key]["dtype"] == "BF16", key
                    expanded += 1
                    continue
            assert spec["dtype"] == second[key]["dtype"] and spec["shape"] == second[key]["shape"], key
            assert view(x, left, spec) == view(y, right, second[key]), key
            checked += 1
assert expanded == 301
print(f"{expanded} expanded weights and {checked} bit-identical tensors")
