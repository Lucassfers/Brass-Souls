from pathlib import Path
import shutil, hashlib

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / '.boss/poco'
source_path = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'
source = source_path.read_text(encoding='utf8')
start = source.index('# Boca aberta: 16 faces')
end = source.index('cyl(0.8, 0.05', start)
before = source[:start] + 'cyl(1.1, 0.9, (0, 0, 0.45), "Pedra", verts=16)\ncyl(0.85, 0.92, (0, 0, 0.47), "PedraEscura", verts=16)\n' + source[end:]
(D / 'poco03-gerador-antes.py').write_text(before, encoding='utf8')
shutil.copy2(ROOT / 'Assets/Art/Models/Vilarejo/SM_Poco.fbx', D / 'poco03-antes.fbx')
shutil.copy2(ROOT / 'Assets/Scenes/Scene_World_02.unity', D / 'poco03-cena-antes.unity')
meta = ROOT / 'Assets/Art/Models/Vilarejo/SM_Poco.fbx.meta'
(D / 'poco03-meta.sha256').write_text(hashlib.sha256(meta.read_bytes()).hexdigest())
out = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_poco_build'
out.mkdir(exist_ok=True)
free = shutil.disk_usage(out).free
assert free > 2 * 1024**3
head = source[:source.index('finish_model("Poco")') + len('finish_model("Poco")')]
export = source[source.index('# exportar cada modelo na origem'):source.index('# vitrine:')]
(D / 'gerar_ate_poco.py').write_text(head + '\n\n' + export, encoding='utf8')
print('OUT', out, 'FREE', free, 'META', hashlib.sha256(meta.read_bytes()).hexdigest())
