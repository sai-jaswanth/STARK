"""Download the pinned public Apache-2.0 embedding model; never uploads evidence."""
import hashlib
import json
import urllib.request
from pathlib import Path
from backend.stark.db import DATA

def main():
    repository='sentence-transformers/all-MiniLM-L6-v2'
    revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
    expected={'tokenizer.json':'be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037',
        'model.onnx':'b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21'}
    folder=DATA/'models'/'minilm';folder.mkdir(parents=True,exist_ok=True)
    manifest={'repository':repository,'revision':revision,'license':'Apache-2.0','files':{}}
    for remote,local in [('tokenizer.json','tokenizer.json'),('onnx/model_quint8_avx2.onnx','model.onnx')]:
        url=f'https://huggingface.co/{repository}/resolve/{revision}/{remote}'
        with urllib.request.urlopen(url,timeout=120) as response, (folder/(local+'.partial')).open('wb') as output:
            while block:=response.read(1024*1024):output.write(block)
        digest=hashlib.sha256((folder/(local+'.partial')).read_bytes()).hexdigest()
        if digest!=expected[local]:raise ValueError('Model download checksum mismatch: '+local)
        (folder/(local+'.partial')).replace(folder/local)
        manifest['files'][local]=digest
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
