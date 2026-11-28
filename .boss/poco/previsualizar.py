"""Preview rápido só para revisão de geometria; não serve como build final/RANDSTATE."""
from pathlib import Path
root = Path(__file__).resolve().parents[2]
source = (root / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py').read_text(encoding='utf8')
definitions = source[:source.index('for _ruin in (False, True):')]
well = source[source.index('# 5) Poço'):source.index('# 6) Ponte de pedra em arco')]
export = source[source.index('# exportar cada modelo na origem'):source.index('# vitrine:')]
exec(compile(definitions + '\n' + well + '\n' + export, '<preview-poco>', 'exec'))
