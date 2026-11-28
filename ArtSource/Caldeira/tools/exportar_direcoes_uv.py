"""Exporta, por face da caldeira, o centro na UV e a direção horizontal do mundo na UV.

O pintar_caldeira.py usa isso para as pinceladas seguirem a forma (anéis em volta do
tanque, fiadas da base) em vez de um ângulo aleatório por ilha do atlas.

blender -b ArtSource/Caldeira/Caldeira_Ordem.blend --python ArtSource/Caldeira/tools/exportar_direcoes_uv.py
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path(bpy.data.filepath).parent / 'caldeira_direcoes.json'
faces = []
for obj in bpy.data.objects:
    if obj.type != 'MESH' or not obj.data.uv_layers:
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    uv = bm.loops.layers.uv.active
    for f in bm.faces:
        l0, l1, l2 = f.loops[0], f.loops[1], f.loops[2]
        e1, e2 = l1.vert.co - l0.vert.co, l2.vert.co - l0.vert.co
        u1, u2 = l1[uv].uv - l0[uv].uv, l2[uv].uv - l0[uv].uv
        n = f.normal
        # Tangente horizontal; em face de topo, círculos em volta do eixo (metal repuxado).
        p = f.calc_center_median()
        t = Vector((0, 0, 1)).cross(n) if abs(n.z) < .8 else Vector((-p.y, p.x, 0))
        if t.length < 1e-6:
            t = Vector((1, 0, 0))
        # d = a*e1 + b*e2 (mínimos quadrados no plano da face) -> uv = a*u1 + b*u2
        g = Matrix(((e1.dot(e1), e1.dot(e2)), (e1.dot(e2), e2.dot(e2))))
        if abs(g.determinant()) < 1e-14:
            continue
        a, b = g.inverted() @ Vector((t.dot(e1), t.dot(e2)))
        d = u1 * a + u2 * b
        c = sum((l[uv].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
        faces.append([round(c.x, 5), round(c.y, 5), round(math.degrees(math.atan2(d.y, d.x)) % 180, 1),
                      int(abs(n.z) >= .8), round(f.calc_area(), 6)])
    bm.free()
OUT.write_text(json.dumps(faces))
print('DIRECOES', len(faces), OUT)
