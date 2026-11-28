"""Recupera estados MT19937 de fronteiras conhecidas para iterações isoladas.
Cada chamada global do gerador consome palavras do mesmo stream de 32 bits.
Busca somente estados cujos hashes são idênticos à referência já verificada.
"""
from pathlib import Path
import hashlib, json, random
D=Path(__file__).resolve().parent
targets={'f9a47157c6d8':'intacta','5e6b18724faf':'ruina'}
rng=random.Random(7); found={}
for i in range(200000):
    state=rng.getstate()
    digest=hashlib.sha1(repr(state).encode()).hexdigest()[:12]
    if digest in targets:
        key=targets[digest]
        found[key]={'hash':digest,'raw_words':i,'state':state}
        print('ESTADO',key,digest,i,flush=True)
        if len(found)==len(targets): break
    rng.getrandbits(32)
assert len(found)==len(targets),'Fronteira não encontrada; não usar build isolado'
(D/'estados-rng.json').write_text(json.dumps(found))
