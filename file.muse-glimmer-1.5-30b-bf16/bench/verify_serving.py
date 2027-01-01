"""Check the local BF16 target and DFlash-2 assistant before serving."""
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = root / "model"
assistant = root / "runtime/draft"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def inspect(folder, revision):
    check((root / revision).read_bytes() == (folder / '.verified').read_bytes(),
          'Hub verification marker mismatch')
    cfg = json.loads((folder / 'config.json').read_text())
    params = 0
    mapping = {}
    for file in sorted(folder.glob('*.safetensors')):
        with file.open('rb') as f:
            length = int.from_bytes(f.read(8), 'little')
            meta = json.loads(f.read(length))
        meta.pop('__metadata__', None)
        end = 0
        for name, spec in sorted(meta.items(), key=lambda pair: pair[1]['data_offsets'][0]):
            check(spec['dtype'] == 'BF16', f'Unexpected dtype for {name}')
            size = math.prod(spec['shape'])
            check(spec['data_offsets'] == [end, end+size*2], f'Invalid offsets for {name}')
            end += size*2
            check(name not in mapping, f'Duplicate {name}')
            mapping[name] = file.name
            params += size
        check(8+length+end == file.stat().st_size, f'Wrong shard length for {file.name}')
    check(params > 0, 'Missing weights')
    if folder == target:
        index = json.loads((folder / 'model.safetensors.index.json').read_text())
        check(index['weight_map'] == mapping, 'Index does not match the checkpoint')
    print(f'{folder.relative_to(root)}: {params:,} BF16 parameters in {len(set(mapping.values()))} shards')
    return cfg


main = inspect(target, 'revision.txt')['text_config']
draft = inspect(assistant, 'draft-revision.txt')
check(draft['architectures'] == ['DFlash2DraftModel'], 'Wrong drafter architecture')
check(main['num_hidden_layers'] == draft['num_target_layers'], 'Layer mismatch')
for key in ('hidden_size', 'vocab_size'):
    check(main[key] == draft[key], f'Mismatch in {key}')
check(draft['dflash_config']['block_size'] >= 16, 'Draft block too small')
print('Compatible DFlash-2 dimensions for 15 speculative tokens')
