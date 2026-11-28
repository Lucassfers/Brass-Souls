"""Compare FBX temporários com os Assets atuais, sem escrever nos Assets."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ASSETS / 'Fonte~/_tex_build/depois'
TARGET = {'M_Vil_' + s for s in 'Reboco RebocoSujo Madeira MadeiraClara MadeiraQueimada Porta PortaEscura Tronco Pedra PedraEscura Telhado Rejunte Terra Musgo Lona Folha Folha2 Latao Cobre Ferro'.split()}


def inspect(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    bpy.context.view_layer.update()
    result = {}
    for o in bpy.context.scene.objects:
        info = dict(type=o.type, parent=o.parent.name if o.parent else None,
                    matrix=[v for row in o.matrix_world for v in row])
        if o.type == 'MESH':
            me = o.data
            points = np.array([o.matrix_world @ v.co for v in me.vertices])
            info.update(vertices=len(me.vertices), faces=len(me.polygons),
                        bbox=[points.min(axis=0).tolist(), points.max(axis=0).tolist()],
                        materials=[m.name if m else None for m in me.materials],
                        uv_layers=[layer.name for layer in me.uv_layers])
            info['_points'] = points
            info['_topology'] = np.asarray([lp.vertex_index for lp in me.loops], dtype=np.int32)
            info['_face_materials'] = np.asarray([p.material_index for p in me.polygons], dtype=np.int32)
            uv = me.uv_layers.active
            info['uv_finite'] = bool(uv and all(np.isfinite(lp.uv).all() for lp in uv.data))
            # Agrupa UV por material para detectar regressões em atlas existentes.
            by_material = {name: [] for name in info['materials']}
            if uv:
                for face in me.polygons:
                    material = info['materials'][face.material_index]
                    by_material[material].extend(tuple(uv.data[li].uv) for li in face.loop_indices)
            info['uv_by_material'] = {k: hashlib.sha256(np.asarray(v, dtype=np.float32).tobytes()).hexdigest() for k, v in by_material.items()}
        result[o.name] = info
    return result


records = []
files = sorted(BUILD.glob('SM_*.fbx')) + sorted((BUILD / 'Estrada').glob('*.fbx'))
assert files, 'Nenhum FBX gerado'
for new in files:
    rel = new.relative_to(BUILD)
    old = ASSETS / rel
    errors = []
    before = inspect(old) if old.exists() else {}
    after = inspect(new)
    if set(before) != set(after):
        errors.append(dict(check='objetos', removed=sorted(set(before)-set(after)), added=sorted(set(after)-set(before))))
    for name in sorted(before.keys() & after.keys()):
        a, b = before[name], after[name]
        for key in ('type', 'parent', 'vertices', 'faces', 'materials'):
            if a.get(key) != b.get(key):
                errors.append(dict(object=name, check=key, before=a.get(key), after=b.get(key)))
        for key in ('bbox', 'matrix'):
            if key in a and key in b and not np.allclose(a[key], b[key], atol=1e-4, rtol=0):
                errors.append(dict(object=name, check=key, before=a[key], after=b[key]))
        if b['type'] == 'MESH' and not b['uv_finite']:
            errors.append(dict(object=name, check='uv_finite'))
        if a['type'] == b['type'] == 'MESH':
            for key in ('_points', '_topology', '_face_materials'):
                same_shape = a[key].shape == b[key].shape
                equal = same_shape and (np.allclose(a[key], b[key], atol=1e-4, rtol=0) if key == '_points' else np.array_equal(a[key], b[key]))
                if not equal:
                    errors.append(dict(object=name, check=key.removeprefix('_')))
            # Com topologia idêntica, UV dos materiais fora da tabela deve permanecer.
            if np.array_equal(a['_topology'], b['_topology']) and a['materials'] == b['materials']:
                for material, digest in a['uv_by_material'].items():
                    if material not in TARGET and b['uv_by_material'].get(material) != digest:
                        errors.append(dict(object=name, check='uv_preservada', material=material))
    for snapshot in (before, after):
        for info in snapshot.values():
            for key in ('_points', '_topology', '_face_materials'):
                info.pop(key, None)
    record = dict(file=rel.as_posix(), eligible=not errors, errors=errors,
                  current_sha256=hashlib.sha256(old.read_bytes()).hexdigest() if old.exists() else None,
                  generated_sha256=hashlib.sha256(new.read_bytes()).hexdigest(), before=before, after=after)
    records.append(record)
    print('CHECK', rel, 'OK' if not errors else json.dumps(errors, ensure_ascii=False), flush=True)
    (ROOT / '.boss/tex/fbx-comparison.json').write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding='utf-8')
print('TOTAL', len(records), 'APROVADOS', sum(r['eligible'] for r in records), flush=True)
