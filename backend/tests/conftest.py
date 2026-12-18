import os
import tempfile
from pathlib import Path
os.environ.setdefault('STARK_NLI_DIR', str(Path(__file__).resolve().parents[2] / 'data' / 'models' / 'nli'))
os.environ['STARK_DATA'] = tempfile.mkdtemp(prefix='stark-test-')
os.environ.pop('DATABASE_URL',None)
os.environ.pop('AI_BASE_URL',None)
os.environ.pop('AI_MODEL',None)
