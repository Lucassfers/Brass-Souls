"""Recorta o gerador após Poco e conserva seu exportador original."""
from pathlib import Path
import hashlib, shutil

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / '.boss/poco'
SOURCE = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'
source = SOURCE.read_text(encoding='utf8')
before = (D / 'gerador-antes.py').read_text(encoding='utf8')
start, end = '# 5) Poço', '# 6) Ponte de pedra em arco'
assert source.split(start)[0] == before.split(start)[0], 'Mudança fora do poço (antes)'
assert source.split(end)[1] == before.split(end)[1], 'Mudança fora do poço (depois)'
out = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_poco_build'
out.mkdir(exist_ok=True)
assert shutil.disk_usage(out).free > 2 * 1024**3
head = source[:source.index('finish_model("Poco")') + len('finish_model("Poco")')]
export = source[source.index('# exportar cada modelo na origem'):source.index('# vitrine:')]
(D / 'gerar_ate_poco.py').write_text(head + '\n\n' + export, encoding='utf8')
print('Escopo OK: prefixo e sufixo do poço idênticos ao snapshot; RUIN/door_at preservado.')
print('OUT', out)
print('META SHA256', hashlib.sha256((ROOT / 'Assets/Art/Models/Vilarejo/SM_Poco.fbx.meta').read_bytes()).hexdigest())
