"""Vercel Python entrypoint. Immutable models are bundled; mutable data is external."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT / '.vendor'))
os.environ.setdefault('STARK_NLI_DIR',str(ROOT / '.stark-models' / 'nli'))
os.environ.setdefault('STARK_MODEL_DIR',str(ROOT / '.stark-models' / 'minilm'))
os.environ.setdefault('STARK_OCR_ENGINE','onnx')
from backend.stark.main import app
