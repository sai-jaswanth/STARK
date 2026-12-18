"""Download immutable public model files at build time, below Hobby source-upload limits."""
import hashlib
import json
import urllib.request
import sysconfig
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS = {
    'nli': ('cross-encoder/nli-MiniLM2-L6-H768', 'b95119ce93d3e065de6214e38cd4a97b0f2f2c6d', {
        'model.onnx': ('onnx/model_quint8_avx2.onnx','44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7'),
        'tokenizer.json': ('tokenizer.json','82139106e603ee4e1d5bc99d056ccbed5a92bc24848b1b5a7137c26e00d0dbf6'),
        'config.json': ('config.json','8b0e41caff7567c0f53e6983f35591c3dec59507c9173ab125c5823394fb57f3')}),
    'minilm': ('sentence-transformers/all-MiniLM-L6-v2', '1110a243fdf4706b3f48f1d95db1a4f5529b4d41', {
        'model.onnx': ('onnx/model_quint8_avx2.onnx','b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21'),
        'tokenizer.json': ('tokenizer.json','be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037')})}

def main():
    site=Path(sysconfig.get_paths()['purelib']).resolve()
    environment=Path(sys.prefix).resolve()
    if site.is_relative_to(environment) and '.venv' in str(environment):
        removed=0
        for target in sorted(site.rglob('tests'),key=lambda p:len(p.parts),reverse=True):
            if target.is_dir() and target.resolve().is_relative_to(site):
                removed+=sum(p.stat().st_size for p in target.rglob('*') if p.is_file())
                shutil.rmtree(target)
        print(f'Removed {removed} bytes of third-party test fixtures from the deployment environment')
    print('Largest installed runtime directories:',sorted(((p.name,sum(f.stat().st_size for f in p.rglob('*') if f.is_file())) for p in site.iterdir() if p.is_dir()),key=lambda row:-row[1])[:10])
    for name,(repository,revision,files) in MODELS.items():
        folder=ROOT/'.stark-models'/name;folder.mkdir(parents=True,exist_ok=True)
        manifest={'repository':repository,'revision':revision,'license':'Apache-2.0','files':{}}
        for local,(remote,expected) in files.items():
            target=folder/local
            if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest()!=expected:
                request=urllib.request.Request(f'https://huggingface.co/{repository}/resolve/{revision}/{remote}',headers={'User-Agent':'STARK-model-build/1.0'})
                with urllib.request.urlopen(request,timeout=180) as response,target.with_suffix(target.suffix+'.partial').open('wb') as output:
                    while block:=response.read(1024*1024):output.write(block)
                downloaded=target.with_suffix(target.suffix+'.partial')
                if hashlib.sha256(downloaded.read_bytes()).hexdigest()!=expected:raise ValueError(f'Model integrity mismatch: {name}/{local}')
                downloaded.replace(target)
            manifest['files'][local]=expected
        (folder/'manifest.json').write_text(json.dumps(manifest,indent=2))
        print(f'Verified {name} at pinned revision {revision}')

if __name__=='__main__':main()
