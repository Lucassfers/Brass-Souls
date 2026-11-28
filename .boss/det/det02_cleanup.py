"""Remove only the exact generated file allowlist; rmdir only accepts empty dirs."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build'
assert BUILD.resolve() == ROOT.resolve() / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build'
report = json.loads((ROOT / '.boss/det/det02-verificacao.json').read_text(encoding='utf-8'))
files, directories = set(), []
for version in ('antes', 'head', 'depois'):
    directory = BUILD / version
    for name, _ in report['randstate']['values']:
        files.add(directory / ('Estrada' if name.startswith('SM_Estrada') else '') / (name + '.fbx'))
    files.add(directory / 'Fonte~/Vilarejo_Steampunk.blend')
    if version == 'depois': files.add(directory / 'Fonte~/Vilarejo_Steampunk.blend1')
    directories.extend([directory / 'Estrada', directory / 'Fonte~', directory])
files.update(BUILD / 'fbx-antes' / (name + '.fbx') for name in report['tris'])
directories.append(BUILD / 'fbx-antes')
files.update(BUILD / ('det02-' + shot + '-' + version + '.png')
             for shot in ('janela', 'roda', 'solta', 'destruida', 'porta', 'calha') for version in ('antes', 'depois'))
for path in BUILD.rglob('*'):
    assert not path.is_symlink() and not path.is_junction(), path
    assert path.resolve().is_relative_to(BUILD.resolve()), path
    assert path in (directories if path.is_dir() else files), ('Unexpected item', path)
print('Validated allowlist:', len(files), 'generated files')
for path in sorted(files):
    if path.is_file(): path.unlink()
for path in directories: path.rmdir()
BUILD.rmdir()
assert not BUILD.exists()
print('Removed generated files and empty directories; no recursive deletion')
