"""Fetch a pinned Apache-2.0 NLI ONNX model. No evidence is transmitted."""
import hashlib
import json
import urllib.request
from backend.stark.db import DATA

REPOSITORY = 'cross-encoder/nli-MiniLM2-L6-H768'
REVISION = 'b95119ce93d3e065de6214e38cd4a97b0f2f2c6d'

def main():
    folder = DATA / 'models' / 'nli'
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {'repository': REPOSITORY, 'revision': REVISION, 'license': 'Apache-2.0', 'files': {}}
    for remote, local in [('config.json', 'config.json'), ('tokenizer.json', 'tokenizer.json'), ('onnx/model_quint8_avx2.onnx', 'model.onnx')]:
        url = f'https://huggingface.co/{REPOSITORY}/resolve/{REVISION}/{remote}'
        partial = folder / (local + '.partial')
        with urllib.request.urlopen(url, timeout=120) as response, partial.open('wb') as output:
            while block := response.read(1024 * 1024): output.write(block)
        digest = hashlib.sha256(partial.read_bytes()).hexdigest()
        if local == 'model.onnx' and digest != '44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7':
            raise ValueError('NLI model checksum mismatch')
        partial.replace(folder / local)
        manifest['files'][local] = digest
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))

if __name__ == '__main__': main()
