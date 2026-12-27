"""Optional local CPU environment if the existing lab environment is missing."""
import subprocess as sp,sys
from pathlib import Path
target=Path(__file__).resolve().parents[1]/'runtime'
if sys.version_info[:2]!=(3,12):raise RuntimeError('Use Windows Python 3.12 x64 for this setup.')
sp.check_call([sys.executable,'-m','venv',str(target)])
exe=str(target/'Scripts'/'python.exe')
sp.check_call([exe,'-m','pip','install','torch==2.16.0','--index-url','https://download.pytorch.org/whl/cpu'])
sp.check_call([exe,'-m','pip','install','transformers==5.27.1'])
sp.check_call([exe,'-I','-c','import torch;from transformers import Qwen3ForCausalLM,AutoTokenizer'])
(target/'.installed').write_text('cpu')
