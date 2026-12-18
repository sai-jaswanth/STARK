"""Create clean Vercel deploy directories. Never copy investigations, credentials or caches."""
import argparse
import importlib.util
import importlib.metadata
import json
import shutil
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--destination',required=True);args=parser.parse_args()
    destination=Path(args.destination).resolve()
    if destination.exists() and any(destination.iterdir()):raise SystemExit('Use an empty destination; existing deployments are never deleted or overwritten')
    backend=destination/'backend';frontend=destination/'frontend'
    backend.mkdir(parents=True,exist_ok=True);frontend.mkdir(parents=True,exist_ok=True)
    ignore=shutil.ignore_patterns('__pycache__','*.pyc','tests','*.log','.env*')
    shutil.copytree(ROOT/'deployment'/'vercel'/'backend',backend,dirs_exist_ok=True)
    shutil.copytree(ROOT/'backend'/'stark',backend/'backend'/'stark',ignore=ignore)
    # Immutable model assets are downloaded and checksum-verified by the remote build.
    # Uploading them as source would exceed Vercel Hobby's 100 MB source limit.
    spec=importlib.util.find_spec('rapidocr_onnxruntime')
    if not spec or not spec.submodule_search_locations:raise SystemExit('Install rapidocr-onnxruntime==1.2.3 to prepare portable OCR')
    # Vendor its MIT-licensed inference code/models so cloud uses headless OpenCV only.
    # The upstream wheel otherwise forces GUI OpenCV (libGL), unavailable on serverless Linux.
    shutil.copytree(Path(list(spec.submodule_search_locations)[0]),backend/'.vendor'/'rapidocr_onnxruntime',ignore=ignore)
    distribution=importlib.metadata.distribution('rapidocr-onnxruntime')
    for file in distribution.files or []:
        if file.name.upper().startswith('LICENSE'):
            shutil.copy2(distribution.locate_file(file),backend/'.vendor'/('RAPIDOCR_'+file.name))
    (backend/'.vendor'/'NOTICE.md').write_text('RapidOCR '+distribution.version+' is vendored from the installed rapidocr-onnxruntime wheel. Upstream: https://github.com/RapidAI/RapidOCR (MIT). NLI and embedding model provenance and hashes are retained in their manifests.\n')
    shutil.copytree(ROOT/'frontend'/'app',frontend/'app',ignore=ignore)
    for name in ('package.json','package-lock.json','next.config.ts','tsconfig.json'):
        shutil.copy2(ROOT/'frontend'/name,frontend/name)
    if (ROOT/'frontend'/'public').exists():shutil.copytree(ROOT/'frontend'/'public',frontend/'public')
    (frontend/'vercel.json').write_text(json.dumps({'framework':'nextjs','buildCommand':'npm run build','installCommand':'npm ci'},indent=2)+'\n')
    ignored='node_modules\n.next\n.venv\n__pycache__\n*.pyc\n.env*\n*.log\n.stark-models\nhosted-tests\nhosted-test-results\nhosted.playwright.config.ts\n'
    for folder in (backend,frontend):(folder/'.vercelignore').write_text(ignored)
    result={'prepared_at':datetime.now().isoformat(),'backend':str(backend),'frontend':str(frontend),
        'backend_source_and_assets_bytes':sum(p.stat().st_size for p in backend.rglob('*') if p.is_file()),
        'contains_investigations':False,'contains_credentials':False}
    (ROOT/'data'/'vercel-preparation.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
