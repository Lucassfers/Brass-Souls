"""Após revisão visual: validar, copiar só o poço, documentar e apagar OUT temporário."""
from pathlib import Path
import hashlib, json, shutil, runpy

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / '.boss/poco'
runpy.run_path(str(D / 'verificar.py'), run_name='__main__')
build = (ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_poco_build').resolve()
assert build == Path('D:/Programacao/BrassSouls/Assets/Art/Models/Vilarejo/Fonte~/_poco_build').resolve()
assert build.is_relative_to(ROOT.resolve())
src = build / 'SM_Poco.fbx'
dst = ROOT / 'Assets/Art/Models/Vilarejo/SM_Poco.fbx'
meta = dst.with_suffix('.fbx.meta')
meta_before = meta.read_bytes()
shutil.copy2(src, dst)
assert hashlib.sha256(src.read_bytes()).digest() == hashlib.sha256(dst.read_bytes()).digest()
assert meta.read_bytes() == meta_before
a, b = [json.loads((D / (v + '-audit.json')).read_text()) for v in ('antes', 'depois')]
lines = [
    'POCO-01 — balde e corda', '',
    'Gerador: alteração restrita à seção # 5) Poço; prefixo/sufixo preservados.',
    'Sarilho: 12 voltas com RNG local random.Random("poco:corda"); madeira aparente dos dois lados.',
    'Descida: tangente frontal da última volta, vertical, 3 fios de 6 lados, passo 0,07 m e diâmetro 0,045 m.',
    'Alça: meio arco de ferro, duas orelhas/pinos; laço abraçando o topo e nó de corda.',
    'Balde: 12 aduelas de 3 cm, aberto, levemente afunilado; fundo em 5 tábuas a z=1,04; 2 aros de ferro.',
    '', 'RANDSTATE: 8/8 modelos até SM_Poco iguais ao HEAD de referência (randstate.txt).',
    'Geometria preservada: pedras, estrutura, eixo, telhado, musgo, água e manivela (hash de triângulos).',
    'Nomes, hierarquia, nomes dos meshes, materiais e ordem dos slots: idênticos.',
    'Meta: SHA256 97197c725a43c66cec0ef014de5923c3a10790d363b5077cf55b81d864ead611, intacto.',
    f'Tris totais (inclui filho água): {a["tris"]} -> {b["tris"]}.',
    'Tris raiz: 1288 -> 8880; água: 60 -> 60.', '',
]
for label, audit in (('ANTES', a), ('DEPOIS', b)):
    lines += [label + ' objetos: ' + ', '.join(o['name'] for o in audit['objects']),
              label + ' materiais: ' + ', '.join(audit['materials'])]
lines += ['', 'Renders EEVEE antes/depois: comparativo.html (geral a 4 m, balde de cima, sarilho).',
          'Revisão visual: fundo visível; alça e corda em contato; rolo tocando corda; balde no prumo.',
          'Arquivos de produção: gerar_vilarejo.py e SM_Poco.fbx. Evidências/scripts em .boss/poco/.',
          'Não usei Unity Editor; não alterei cenas, .meta, .mat, hera, ramo RUIN de door_at nem outros FBX de produção.',
          'Não substituí o .blend original. Sem commit/push.',
          'Teste na Unity: após a importação normal, conferir o poço em 3/4 e de cima, materiais e ponto de amarração.',
          'OUT temporário removido arquivo por arquivo após copiar e verificar SM_Poco.fbx.']
(D / 'relatorio.txt').write_text('\n'.join(lines) + '\n', encoding='utf8')

# Exclusão restrita ao OUT desta tarefa, em D:, arquivo por arquivo.
for p in sorted(build.rglob('*'), key=lambda p: len(p.parts), reverse=True):
    assert p.resolve().is_relative_to(build)
    p.unlink() if p.is_file() else p.rmdir()
build.rmdir()
for name in ('a-inteiro-4m-preview.png', 'b-balde-cima-preview.png', 'c-sarilho-preview.png',
             'preview-audit.json', 'render-preview.log', 'preview-build.log', 'material-check.py'):
    (D / name).unlink(missing_ok=True)
failed_preview = D / 'preview'
if failed_preview.exists():
    assert failed_preview.resolve().is_relative_to(D.resolve())
    for p in sorted(failed_preview.rglob('*'), key=lambda p: len(p.parts), reverse=True):
        assert p.is_dir(), 'Preview fracassado deveria conter apenas diretórios vazios'
        p.rmdir()
    failed_preview.rmdir()
print('COPIADO', dst)
print('OUT TEMPORARIO REMOVIDO', not build.exists())
