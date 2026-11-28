"""Publica somente os FBX aprovados, após RANDSTATE e revisão dos renders."""
from pathlib import Path
import hashlib
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
TASK = ROOT / '.boss/tex'
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ASSETS / 'Fonte~/_tex_build/depois'


def states(file):
    return [line for line in file.read_text(encoding='utf-8').splitlines() if line.startswith('RANDSTATE ')]


before = states(TASK / 'antes.log') + states(TASK / 'caminho-antes.log')
after = states(TASK / 'depois.log') + states(TASK / 'caminho-depois.log')
assert before and before == after, 'RANDSTATE diferente/incompleto'
head = states(TASK / 'head.log')
head_matches = head == states(TASK / 'depois.log')
(TASK / 'randstate.json').write_text(json.dumps(dict(local_before=before, after=after, git_head=head,
    local_matches=True, head_matches=head_matches), indent=2), encoding='utf-8')
report = json.loads((TASK / 'fbx-comparison.json').read_text(encoding='utf-8'))
assert len(report) == len(after), 'Quantidade de FBX/checkpoints divergente'
assert len(list((ROOT / '.boss/renders').glob('tex02-*.png'))) >= 6
assert '--renders-reviewed' in sys.argv, 'Revisar visualmente antes de publicar'
for entry in report:
    rel = Path(entry['file'])
    assert rel.suffix == '.fbx' and 'Marcos' not in rel.parts and '..' not in rel.parts
    src, dst = BUILD / rel, ASSETS / rel
    assert hashlib.sha256(src.read_bytes()).hexdigest() == entry['generated_sha256']
    assert hashlib.sha256(dst.read_bytes()).hexdigest() == entry['current_sha256'], 'Destino alterado durante a tarefa: ' + str(dst)
for entry in report:
    entry['copied'] = bool(entry['eligible'])
    if entry['copied']:
        shutil.copy2(BUILD / entry['file'], ASSETS / entry['file'])
(TASK / 'publish-manifest.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
lines = ['# tex-02: UV do vilarejo', '',
         'RANDSTATE: iguais nos %s modelos (gerador local antes da edição e versão nova; caminhos incluídos).' % len(after), '',
         'Comparação adicional com Git HEAD: %s (%s checkpoints; HEAD não registrava RANDSTATE, então o wrapper injeta apenas o log).' % ('iguais' if head_matches else 'divergentes por alterações anteriores à tex-02; ver randstate.json', len(head)), '',
         'Gerador alterado: `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`.',
         'UV manual preservada; RNG local; projeção antes de modificadores; veio V pelo comprimento; telhados com fase das ripas.', '',
         '| FBX | Resultado | Motivo |', '|---|---|---|']
for entry in report:
    reason = 'Contagens, bbox (1e-4), transformações e slots de material iguais.' if entry['copied'] else '; '.join(
        (e.get('object', '') + ': ' + e['check'] + ' ' + str(e.get('before', e.get('removed', ''))) + ' → ' + str(e.get('after', e.get('added', '')))) for e in entry['errors'])
    lines.append('| `%s` | %s | %s |' % (entry['file'], 'Copiado' if entry['copied'] else 'Não copiado', reason))
lines += ['', 'Renders:'] + ['- `.boss/renders/%s`' % p.name for p in sorted((ROOT / '.boss/renders').glob('tex02-*.png'))]
lines += ['', 'Checagens: `.boss/tex/uv-checks.json`, `fbx-comparison.json`, `publish-manifest.json` e logs antes/depois.',
          'Backup do gerador com alterações locais preexistentes: `.boss/tex/gerar_vilarejo_antes.py`.',
          'O arquivo de backup é o estado local anterior à tarefa; não é o conteúdo do commit Git HEAD, que não contém as alterações autorizadas.', '',
          'Não foram alterados `.meta`, `Fonte~/Vilarejo_Steampunk.blend`, `Marcos/`, arquivos da tex-01 ou materiais Unity.',
          'Sem Unity Editor, commit ou push. A aplicação das texturas finais/tiling na Unity pertence à tex-03.']
(TASK / 'relatorio-tex02.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('COPIADOS', sum(r['copied'] for r in report), 'PRESERVADOS', sum(not r['copied'] for r in report))
