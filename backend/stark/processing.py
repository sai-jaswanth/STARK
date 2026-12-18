import hashlib
import io
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from PIL import Image, ImageOps
from pypdf import PdfReader
from .db import DATA, Evidence, uid, HOSTED
from .extraction import extract, valid_citation
from .provider import extract_model

MAX_BYTES = (4 if HOSTED else 15) * 1024 * 1024
SUPPORTED = {'.txt', '.md', '.csv', '.pdf', '.png', '.jpg', '.jpeg', '.webp'}
Image.MAX_IMAGE_PIXELS = 20_000_000

def image_ocr(path):
    if os.getenv('STARK_OCR_ENGINE') == 'onnx': return onnx_ocr(path)
    executable = shutil.which('tesseract')
    if not executable and Path('C:/Program Files/Tesseract-OCR/tesseract.exe').exists(): executable = 'C:/Program Files/Tesseract-OCR/tesseract.exe'
    if executable:
        r = subprocess.run([executable, str(path), 'stdout', '-l', 'eng'], capture_output=True, timeout=40)
        if r.returncode: raise ValueError('Tesseract could not read this image')
        return r.stdout.decode('utf-8'), 'tesseract'
    if os.name == 'nt':
        script = Path(__file__).with_name('windows_ocr.ps1').read_text().split('\n',1)[1]
        script = '$ImagePath = $env:STARK_OCR_IMAGE\n' + script
        r = subprocess.run(['powershell.exe', '-NoProfile', '-Command', script], env={**os.environ,'STARK_OCR_IMAGE':str(path)}, capture_output=True, timeout=40)
        if r.returncode: raise ValueError('Windows OCR failed; install an English OCR language pack or Tesseract')
        return r.stdout.decode('utf-8-sig').strip(), 'windows-ocr'
    return onnx_ocr(path)

def onnx_ocr(path):
    try:
        from functools import lru_cache
        from rapidocr_onnxruntime import RapidOCR
    except ImportError: raise ValueError('Install rapidocr-onnxruntime or Tesseract for image OCR')
    if not hasattr(onnx_ocr,'engine'): onnx_ocr.engine = RapidOCR()
    result,_ = onnx_ocr.engine(str(path))
    return '\n'.join(row[1] for row in (result or [])), 'rapidocr-onnx'

def process(case_id, name, raw, source=''):
    t = time.perf_counter()
    name = Path(name.replace('\\', '/')).name[:240]
    ext = Path(name).suffix.lower()
    if ext not in SUPPORTED: raise ValueError('Supported files: TXT, MD, CSV, PDF, PNG, JPEG and WebP')
    if not raw or len(raw) > MAX_BYTES: raise ValueError(f'Files must be nonempty and at most {MAX_BYTES//(1024*1024)} MB')
    doc_id = uid()
    folder = DATA / 'originals'
    folder.mkdir(exist_ok=True)
    path = folder / (doc_id + ext)
    path.write_bytes(raw)
    info = {'extractor':'utf-8', 'warnings':[], 'bytes':len(raw)}
    try:
        if ext == '.pdf':
            if not raw.startswith(b'%PDF'): raise ValueError('Invalid PDF signature')
            reader = PdfReader(io.BytesIO(raw))
            if reader.is_encrypted: raise ValueError('Encrypted PDFs are unsupported')
            if len(reader.pages) > 60: raise ValueError('PDFs are limited to 60 pages')
            pages = [{'number':i+1,'text':p.extract_text() or ''} for i,p in enumerate(reader.pages)]
            info['extractor'] = 'pypdf'
            if any(not p['text'].strip() for p in pages): info['warnings'].append('Some pages have no text layer. Upload scanned pages as images for OCR.')
        elif ext in {'.png','.jpg','.jpeg','.webp'}:
            with Image.open(io.BytesIO(raw)) as im:
                im.verify()
            with Image.open(io.BytesIO(raw)) as im:
                # Rotation-aware dHash; original bytes remain untouched.
                img = ImageOps.exif_transpose(im).convert('L').resize((9,8))
                px = list(img.get_flattened_data())
                bits = ''.join('1' if px[y*9+x] > px[y*9+x+1] else '0' for y in range(8) for x in range(8))
                info['image_hash'] = f'{int(bits,2):016x}'
            text, info['extractor'] = image_ocr(path)
            pages = [{'number':1,'text':text}]
            info['warnings'].append('OCR is a machine transcription. Verify the original image before relying on a claim.')
        else:
            try: text = raw.decode('utf-8-sig')
            except UnicodeDecodeError: raise ValueError('Text files must use UTF-8 encoding')
            if '\x00' in text: raise ValueError('Binary content cannot be ingested as text')
            pages = [{'number':1,'text':text}]
        if sum(len(p['text']) for p in pages) > 150_000: raise ValueError('Extracted text is limited to 150,000 characters per file')
        local = extract(pages, doc_id)
        model, warning = extract_model(pages, doc_id)
        claims = model if model is not None else local
        if warning: info['warnings'].append(warning)
        if not claims: info['warnings'].append('No atomic claims extracted. Evidence is preserved and searchable; review manually or configure a model.')
        if not all(valid_citation(c, pages) for c in claims): raise ValueError('Claim citation validation failed')
        info['engine'] = claims[0]['engine'] if claims else 'local-rules'
        info['latency_ms'] = round((time.perf_counter()-t)*1000,2)
        text = '\n'.join(p['text'] for p in pages)
        declared = re.search(r'^(?:Source|Witness|Author):\s*(.+)$', text, re.M|re.I)
        return Evidence(id=doc_id, case_id=case_id, name=name, source=(source or (declared[1] if declared else 'Unattributed'))[:200],
            media_type={'.pdf':'application/pdf','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'}.get(ext,'text/plain'),
            sha256=hashlib.sha256(raw).hexdigest(), stored_path=str(path), pages=pages, claims=claims, processing=info)
    except Exception as exc:
        # Only a newly generated, known child of our originals directory can be removed.
        path.unlink(missing_ok=True)
        if isinstance(exc, ValueError): raise
        raise ValueError(f'Cannot process this evidence ({type(exc).__name__}). Check its integrity, format and OCR support.') from exc
