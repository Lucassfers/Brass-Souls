"""Verifica escala física, veio, UV manual, materiais mistos e fase das ripas."""
from pathlib import Path
import json
import math
import sys

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'
sys.argv = [str(SRC), '--', str(SRC.parent / '_tex_build/testes')]
code = SRC.read_text(encoding='utf-8')
exec(compile(code[:code.index('# ================================================================= MODELOS')], str(SRC), 'exec'))
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def values(obj):
    return [tuple(lp.uv) for lp in obj.data.uv_layers.active.data]


state = random.getstate()
beam = box((.2, .3, 3), (2, 1, 5), 'Madeira', rot=(.4, .7, .6))
beam.scale = (2, 1.5, 1.2)
bpy.context.view_layer.update()
uv_meters(beam, 'test', 0)
for face in beam.data.polygons:
    axes = [i for i in range(3) if i != max(range(3), key=lambda a: abs(face.normal[a]))]
    for i, li in enumerate(face.loop_indices):
        lj = face.loop_indices[(i+1) % face.loop_total]
        a = beam.data.vertices[beam.data.loops[li].vertex_index].co
        b = beam.data.vertices[beam.data.loops[lj].vertex_index].co
        duv = beam.data.uv_layers.active.data[lj].uv - beam.data.uv_layers.active.data[li].uv
        metric = sum(((b[k]-a[k])*beam.scale[k])**2 for k in axes)**.5
        check('Escala real nas faces de viga diagonal (%s/%s)' % (face.index, i), abs(duv.length-metric) < 2e-6)
        if 2 in axes:
            check('Veio V longitudinal (%s/%s)' % (face.index, i), abs(duv.y-(b.z-a.z)*beam.scale.z) < 2e-6)
old = values(beam)
uv_meters(beam, 'test', 0)
check('UV determinística por modelo/índice', old == values(beam))
uv_meters(beam, 'test', 1)
check('Deslocamento varia por objeto', old != values(beam))

manual = uv_box(box((2, .5, 1), (0, 0, 0), 'Madeira'), .8)
old = values(manual)
uv_meters(manual, 'test', 2)
check('uv_box preservado exatamente', old == values(manual))

mixed = box((2, 3, 4), (0, 0, 0), 'Pedra')
mixed.data.materials.append(MATS['Cristal'])
mixed.data.polygons[0].material_index = 1
old = values(mixed)
bpy.context.view_layer.update()
uv_meters(mixed, 'test', 3)
now = values(mixed)
check('Material fora da tabela preservado', all(old[i] == now[i] for i in mixed.data.polygons[0].loop_indices))
check('Material da tabela na mesma malha recebe UV', any(old[i] != now[i] for i in mixed.data.polygons[1].loop_indices))

n0 = len(CUR)
gable_roof(6, 7, 4, 2.5, moss=False)
bpy.context.view_layer.update()
roofs = [o for o in CUR[n0:] if 'uv_roof_eave' in o]
for index, roof in enumerate(roofs):
    uv_meters(roof, 'roof', index)
    face = next(p for p in roof.data.polygons if p.normal.z > .99)
    points = [roof.matrix_world @ roof.data.vertices[roof.data.loops[li].vertex_index].co for li in face.loop_indices]
    uv = [roof.data.uv_layers.active.data[li].uv for li in face.loop_indices]
    if roof.dimensions.x < 1:
        mean_v = sum(p.y for p in uv) / len(uv)
        check('Fileira alinhada à ripa %s' % index, abs(mean_v*4-round(mean_v*4)) < 3e-6)
    for i, a in enumerate(points):
        for j, b in enumerate(points):
            if b.z > a.z + .01:
                check('V cresce para cumeeira %s' % index, uv[j].y > uv[i].y)
check('RNG global intacto em todas as projeções', random.getstate() == state)
report = dict(passed=len(checks), checks=checks)
(ROOT / '.boss/tex/uv-checks.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
print('PASS', len(checks), flush=True)
