"""Snapshot HEAD intacto; injeta apenas log em memória (HEAD não tinha RANDSTATE)."""
from pathlib import Path
import hashlib
import random
import sys

SOURCE = Path(__file__).with_name('gerar_vilarejo_head.py')


code = SOURCE.read_text(encoding='utf-8')
signature = 'def finish_model(name, moving=None, pivot=None, sub=""):\n'
assert code.count(signature) == 1
code = code.replace(signature, signature + '    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12], flush=True)\n')
exec(compile(code, str(SOURCE), 'exec'))
