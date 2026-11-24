"""Monta controles de animação (FK + IK com polo e chave IK/FK) sobre a armature Synty do
Activate_Caldeira_Da_Ordem_01.blend e assa a animação atual neles, com chaves reduzidas às poses.

Os ossos do Synty vêm do FBX com as pontas em direções arbitrárias, então os controles são ossos
novos bem orientados; cada osso original segue um "H_" (filho do controle, com o repouso do original)
via Copy Transforms. A exportação (export_caldeira_anim.py) leva só os ossos deform.

blender.exe -b ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01.blend --python-exit-code 1 --python ArtSource/Caldeira/tools/build_caldeira_rig.py
"""
import math
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[3]
BLEND = ROOT / 'ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01.blend'
BACKUP = ROOT / 'ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01_sem_rig.blend'
NAME = 'Activate_Caldeira_Da_Ordem_01'
F0, F1 = 0, 99

# Tolerâncias da redução de chaves (graus / cm no espaço da armature).
TOL_ROT = {'corpo': 0.6, 'dedo': 1.5}
TOL_LOC = 0.3
POLO_DIST = 35.0
TORCAO_DIST = 15.0
REDUZIR = '--denso' not in sys.argv

def tem_rig():
    return any(b.name.startswith('CTRL_') for b in bpy.data.objects['Personagem_Synty'].data.bones)

# Sempre parte da versão sem rig (o backup), para poder rodar de novo.
if not BACKUP.exists():
    assert not tem_rig(), 'arquivo já tem rig e não há backup sem rig'
    shutil.copy2(BLEND, BACKUP)
bpy.ops.wm.open_mainfile(filepath=str(BACKUP))
arm = bpy.data.objects['Personagem_Synty']
assert not tem_rig()

scene = bpy.context.scene
FWD = Vector((0, 0, 1))   # frente do personagem no espaço da armature (Y-up, Unity)
UP = Vector((0, 1, 0))

orig_action = arm.animation_data.action
orig_action.name = NAME + '_original'
orig_action.use_fake_user = True

# ---------------- amostragem da animação original (espaço da armature) ----------------
names = [b.name for b in arm.data.bones]
samples = {}
for f in range(F0, F1 + 1):
    scene.frame_set(f)
    samples[f] = {n: arm.pose.bones[n].matrix.copy() for n in names}
rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
head_rest = {b.name: b.head_local.copy() for b in arm.data.bones}

# ---------------- definição do rig ----------------
LADOS = ('L', 'R')
def fn(base, lado):
    # dedos do lado direito ganham sufixo " 1" no Synty
    return base if lado == 'L' else base + ' 1'

dedos = {lado: [fn(f'{d}_{i:02d}', lado) for d, n in (('Thumb', 3), ('IndexFinger', 4), ('Finger', 4)) for i in range(1, n + 1)]
         for lado in LADOS}
# controle FK simples: (osso original, nome do controle, pai do controle)
fk_simples = [('Root', 'CTRL_Raiz', None), ('Hips', 'CTRL_Quadril', 'CTRL_Raiz'),
              ('Spine_01', 'FK_Spine_01', 'CTRL_Quadril'), ('Spine_02', 'FK_Spine_02', 'FK_Spine_01'),
              ('Spine_03', 'FK_Spine_03', 'FK_Spine_02'), ('Neck', 'FK_Neck', 'FK_Spine_03'),
              ('Head', 'FK_Head', 'FK_Neck')]
for lado in LADOS:
    fk_simples.append((f'Clavicle_{lado}', f'FK_Clavicle_{lado}', 'FK_Spine_03'))
    for d in dedos[lado]:
        par = arm.data.bones[d].parent.name
        fk_simples.append((d, 'FK_' + d.replace(' 1', '') + '_' + lado,
                           ('RES_Hand_' + lado) if par.startswith('Hand_') else None))
    for b in (f'Ball_{lado}', f'Toes_{lado}'):
        par = arm.data.bones[b].parent.name
        fk_simples.append((b, 'FK_' + b, ('RES_Ankle_' + lado) if par.startswith('Ankle_') else 'FK_' + par))
# corrige pais dos dedos (filho de dedo -> controle do dedo pai)
ctrl_de = {}
for i, (d, c, p) in enumerate(fk_simples):
    ctrl_de[d] = c
for i, (d, c, p) in enumerate(fk_simples):
    if p is None and d not in ('Root',):
        fk_simples[i] = (d, c, ctrl_de[arm.data.bones[d].parent.name])

# membros: (ossos da cadeia [sup, inf, ponta], controle IK, polo, pai da cadeia)
membros = {}
for lado in LADOS:
    membros['braco_' + lado] = ([f'Shoulder_{lado}', f'Elbow_{lado}', f'Hand_{lado}'], f'IK_Mao_{lado}', f'Polo_Cotovelo_{lado}', f'FK_Clavicle_{lado}')
    membros['perna_' + lado] = ([f'UpperLeg_{lado}', f'LowerLeg_{lado}', f'Ankle_{lado}'], f'IK_Pe_{lado}', f'Polo_Joelho_{lado}', 'CTRL_Quadril')

# ---------------- geometria dos controles (edit mode) ----------------
def filho_principal(n):
    pref = {'Root': 'Hips', 'Hips': 'Spine_01', 'Spine_03': 'Neck', 'Hand_L': 'Finger_01', 'Hand_R': 'Finger_01 1',
            'Ankle_L': 'Ball_L', 'Ankle_R': 'Ball_R'}
    if n in pref:
        return pref[n]
    kids = [c.name for c in arm.data.bones[n].children if not c.name.endswith('Attachment') and 'Attachment' not in c.name
            and c.name not in ('Eyes', 'Eyebrows')]
    return kids[0] if len(kids) == 1 else None

def geometria(n):
    h = head_rest[n].copy()
    k = filho_principal(n)
    if n == 'Root':
        return h, h + UP * 40.0
    if n == 'Hips':
        return h, h + UP * 25.0
    if k is not None and (head_rest[k] - h).length > 1.0:
        return h, head_rest[k].copy()
    par = arm.data.bones[n].parent
    d = (h - head_rest[par.name]) if par else UP
    if d.length < 1e-3:
        d = UP
    comp = {'Head': 18.0}.get(n, max(3.0, min(12.0, d.length * 0.8)))
    return h, h + d.normalized() * comp

def alinhar_roll(eb, n):
    y = (eb.tail - eb.head).normalized()
    ref = FWD if abs(y.dot(FWD)) < 0.9 else UP
    eb.align_roll(ref)

bpy.context.view_layer.objects.active = arm
for o in bpy.context.selected_objects:
    o.select_set(False)
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones

def novo(nome, cabeca, cauda, pai, ref=None):
    b = eb.new(nome)
    b.head, b.tail = cabeca, cauda
    b.use_deform = False
    b.use_connect = False
    if ref is None:
        alinhar_roll(b, nome)
    else:
        b.align_roll(ref)
    if pai:
        b.parent = eb[pai]
    return b

def helper(orig, pai):
    e = eb[orig]
    h = eb.new('H_' + orig)
    h.head, h.tail, h.roll = e.head.copy(), e.tail.copy(), e.roll
    h.use_deform = False
    h.parent = eb[pai]

for d, c, p in fk_simples:
    if d.startswith(('Thumb', 'IndexFinger', 'Finger', 'Ball', 'Toes')):
        continue
    hd, tl = geometria(d)
    novo(c, hd, tl, p)
for nome, (cadeia, ik, polo, pai) in membros.items():
    lado = nome[-1]
    geos = [geometria(n) for n in cadeia]
    geos[0] = (head_rest[cadeia[0]], head_rest[cadeia[1]])
    geos[1] = (head_rest[cadeia[1]], head_rest[cadeia[2]])
    perna = nome.startswith('perna')
    if perna:
        geos[2] = (head_rest[cadeia[2]], head_rest[cadeia[2]] + FWD * 12.0)
    # direção de dobra em repouso: cotovelo para trás, joelho para a frente
    dobra = FWD if perna else -FWD
    for pref in ('FK_', 'MCH_', 'RES_'):
        prev = pai
        for i, n in enumerate(cadeia):
            if pref == 'MCH_' and i == 2:
                break
            ref = dobra if i < 2 else (UP if perna else FWD)
            b = novo(pref + n, geos[i][0], geos[i][1], prev, ref)
            prev = b.name
    novo(ik, geos[2][0], geos[2][1], 'CTRL_Raiz', UP if perna else FWD)
    meio = head_rest[cadeia[1]]
    novo(polo, meio + dobra * POLO_DIST, meio + dobra * POLO_DIST + UP * 6.0, 'CTRL_Raiz', FWD)
    # alvos de torção (Locked Track): braço/coxa presos ao polo, antebraço/canela ao controle IK
    for n, dono in ((cadeia[0], polo), (cadeia[1], ik)):
        e = eb['RES_' + n]
        p0 = e.head + e.z_axis * TORCAO_DIST
        novo('MCH_Torcao_' + n, p0, p0 + UP * 3.0, dono, FWD)
# dedos e pés: agora que RES_Hand/RES_Ankle existem
for d, c, p in fk_simples:
    if d.startswith(('Thumb', 'IndexFinger', 'Finger', 'Ball', 'Toes')):
        hd, tl = geometria(d)
        novo(c, hd, tl, p)
# helpers: filho do controle final, com o repouso do original
final_de = {d: c for d, c, p in fk_simples}
for nome, (cadeia, ik, polo, pai) in membros.items():
    for n in cadeia:
        final_de[n] = 'RES_' + n
for d, c in final_de.items():
    helper(d, c)
bpy.ops.object.mode_set(mode='POSE')

ctrl_rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
pb = arm.pose.bones
for b in pb:
    b.rotation_mode = 'QUATERNION'

# ---------------- constraints ----------------
def driver_ik(con, prop_bone):
    fc = con.driver_add('influence')
    drv = fc.driver
    drv.type = 'AVERAGE'
    v = drv.variables.new()
    v.name = 'ik'
    v.type = 'SINGLE_PROP'
    v.targets[0].id = arm
    v.targets[0].data_path = f'pose.bones["{prop_bone}"]["IK_FK"]'

for nome, (cadeia, ik, polo, pai) in membros.items():
    pb[ik]['IK_FK'] = 1.0
    ui = pb[ik].id_properties_ui('IK_FK')
    ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description='1 = IK, 0 = FK')
    c = pb['MCH_' + cadeia[1]].constraints.new('IK')
    c.target, c.subtarget = arm, ik
    c.pole_target, c.pole_subtarget = arm, polo
    c.chain_count = 2
    for i, n in enumerate(cadeia):
        r = pb['RES_' + n]
        a = r.constraints.new('COPY_ROTATION')
        a.target, a.subtarget = arm, 'FK_' + n
        a.name = 'FK'
        b = r.constraints.new('COPY_ROTATION')
        b.target, b.subtarget = arm, ('MCH_' + n) if i < 2 else ik
        b.name = 'IK'
        driver_ik(b, ik)
        if i < 2:
            t = r.constraints.new('LOCKED_TRACK')
            t.target, t.subtarget = arm, 'MCH_Torcao_' + n
            t.lock_axis, t.track_axis = 'LOCK_Y', 'TRACK_Z'
            t.name = 'Torcao IK'
            driver_ik(t, ik)
for d in final_de:
    c = pb[d].constraints.new('COPY_TRANSFORMS')
    c.target, c.subtarget = arm, 'H_' + d
    c.name = 'Segue controle'

# calibra o ângulo do polo: minimiza o erro de posição do cotovelo/joelho no frame 0
def calibrar_polo(nome):
    cadeia, ik, polo, pai = membros[nome]
    con = pb['MCH_' + cadeia[1]].constraints[0]
    melhor = None
    for passo in (10.0, 1.0, 0.1):
        centro = 0.0 if melhor is None else melhor[1]
        faixa = 180.0 if melhor is None else passo * 10
        a = centro - faixa
        while a <= centro + faixa:
            con.pole_angle = math.radians(a)
            bpy.context.view_layer.update()
            err = (pb['MCH_' + cadeia[1]].head - alvo_cotovelo[nome][F0]).length
            if melhor is None or err < melhor[0]:
                melhor = (err, a)
            a += passo
    con.pole_angle = math.radians(melhor[1])
    return melhor

# ---------------- bake: valores dos controles por frame ----------------
def mundo_ctrl(orig, ctrl, f):
    # controle cujo helper (repouso = original) deve coincidir com o original
    return samples[f][orig] @ rest[orig].inverted() @ ctrl_rest[ctrl]

alvos = {}   # nome do controle -> lista de matrizes (espaço da armature) por frame
for d, c in final_de.items():
    if c.startswith('RES_'):
        continue
    alvos[c] = [mundo_ctrl(d, c, f) for f in range(F0, F1 + 1)]
alvo_cotovelo = {}
prev_dir = {}
for nome, (cadeia, ik, polo, pai) in membros.items():
    for i, n in enumerate(cadeia):
        alvos['FK_' + n] = [mundo_ctrl(n, 'FK_' + n, f) for f in range(F0, F1 + 1)]
    # alvo de torção: ponto no eixo Z do antebraço/canela original, preso ao controle IK
    for n in cadeia[:2]:
        tw = 'MCH_Torcao_' + n
        alvos[tw] = []
        for f in range(F0, F1 + 1):
            m = mundo_ctrl(n, 'FK_' + n, f)
            pos = m.to_translation() + m.to_3x3().col[2].normalized() * TORCAO_DIST
            alvos[tw].append(Matrix.Translation(pos) @ ctrl_rest[tw].to_3x3().to_4x4())

    alvos[ik] = [mundo_ctrl(cadeia[2], ik, f) for f in range(F0, F1 + 1)]
    alvo_cotovelo[nome] = {}
    lista = []
    perna = nome.startswith('perna')
    for f in range(F0, F1 + 1):
        s = samples[f]
        a, m, p = (s[n].to_translation() for n in cadeia)
        eixo = (p - a)
        meio = a + eixo * ((m - a).dot(eixo) / max(eixo.length_squared, 1e-6))
        d = m - meio
        if d.length < 0.5:
            d = prev_dir.get(nome, (FWD if perna else -FWD) * 1.0)
        d = d.normalized()
        prev_dir[nome] = d
        alvo_cotovelo[nome][f] = m
        pos = m + d * POLO_DIST
        lista.append(Matrix.Translation(pos) @ ctrl_rest[polo].to_3x3().to_4x4())
    alvos[polo] = lista

ordem = [b.name for b in arm.data.bones]  # pais antes dos filhos (ordem do armature)
com_loc = {n for n in alvos if n.startswith('MCH_Torcao_')} | {'CTRL_Raiz', 'CTRL_Quadril'} | {m[1] for m in membros.values()} | {m[2] for m in membros.values()}

def aplicar_frame(f):
    # 2 passadas: dedos/pés dependem de RES_*, que dependem dos controles IK/FK do mesmo frame
    for n in ordem + [n for n in ordem if n.startswith(('FK_Thumb', 'FK_Index', 'FK_Finger', 'FK_Ball', 'FK_Toes'))]:
        if n in alvos:
            pb[n].matrix = alvos[n][f - F0]
            bpy.context.view_layer.update()

# ação nova só com os controles (e os ossos originais sem controle, copiados da original)
act = bpy.data.actions.new(NAME)
arm.animation_data.action = act
dados = {}   # (osso, path) -> lista de valores por componente
for f in range(F0, F1 + 1):
    aplicar_frame(f)
    for n in alvos:
        q = pb[n].rotation_quaternion.copy()
        ant = dados.get((n, 'rot'))
        if ant:
            u = ant[-1]
            if u[0] * q[0] + u[1] * q[1] + u[2] * q[2] + u[3] * q[3] < 0:
                q.negate()
        dados.setdefault((n, 'rot'), []).append(tuple(q))
        if n in com_loc:
            dados.setdefault((n, 'loc'), []).append(tuple(pb[n].location))
# ossos originais sem controle (capa, olhos, acessórios): copia as chaves da action original
cb_orig = orig_action.layers[0].strips[0].channelbag(orig_action.slots[0])
for fo in cb_orig.fcurves:
    osso = fo.data_path.split('"')[1] if fo.data_path.startswith('pose.bones') else None
    if osso is None or osso in final_de:
        continue
    fc = act.fcurve_ensure_for_datablock(arm, fo.data_path, index=fo.array_index, group_name=osso)
    fc.keyframe_points.add(len(fo.keyframe_points))
    for k, ko in zip(fc.keyframe_points, fo.keyframe_points):
        k.co, k.interpolation = ko.co.copy(), ko.interpolation
    fc.update()
# pose de repouso fora dos controles
for b in pb:
    if b.name not in alvos:
        b.matrix_basis = Matrix()

aplicar_frame(F0)
for nome in membros:
    erro, ang = calibrar_polo(nome)
    print(f'POLO {nome}: angulo={ang:.1f} erro_cotovelo={erro * 10:.2f}mm', flush=True)

# ---------------- chaves reduzidas (por osso, frames compartilhados) ----------------
def escrever(n, frames):
    for tipo, path, comps in (('rot', 'rotation_quaternion', 4), ('loc', 'location', 3)):
        vals = dados.get((n, tipo))
        if vals is None:
            continue
        for i in range(comps):
            fc = act.fcurve_ensure_for_datablock(arm, f'pose.bones["{n}"].{path}', index=i, group_name=n)
            fc.keyframe_points.clear()
            fc.keyframe_points.add(len(frames))
            for k, fr in zip(fc.keyframe_points, frames):
                k.co = (fr, vals[fr - F0][i])
                k.interpolation = 'BEZIER'
                k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()

def curvas(n, path, comps):
    out = []
    for lay in act.layers:
        for st in lay.strips:
            cb = st.channelbag(act.slots[0])
            out = [cb.fcurves.find(f'pose.bones["{n}"].{path}', index=i) for i in range(comps)]
    return out

total_chaves = 0
for n in alvos:
    dedo = n.startswith(('FK_Thumb', 'FK_IndexFinger', 'FK_Finger'))
    tol_r = math.radians(TOL_ROT['dedo' if dedo else 'corpo'])
    frames = [F0, F1] if REDUZIR else list(range(F0, F1 + 1))
    while True:
        escrever(n, sorted(frames))
        cr = curvas(n, 'rotation_quaternion', 4)
        cl = curvas(n, 'location', 3) if (n, 'loc') in dados else None
        pior, pior_f = 0.0, None
        for f in range(F0, F1 + 1):
            if f in frames:
                continue
            q = Quaternion([c.evaluate(f) for c in cr]).normalized()
            o = Quaternion(dados[(n, 'rot')][f - F0])
            e = q.rotation_difference(o).angle / tol_r
            if cl:
                v = Vector([c.evaluate(f) for c in cl])
                e = max(e, (v - Vector(dados[(n, 'loc')][f - F0])).length / TOL_LOC)
            if e > pior:
                pior, pior_f = e, f
        if pior <= 1.0 or pior_f is None:
            break
        frames.append(pior_f)
    total_chaves += len(frames)

# ---------------- verificação: rig vs animação original ----------------
erro_pos, erro_rot = 0.0, 0.0
por_osso = {}
pior_osso = ''
for f in range(F0, F1 + 1):
    scene.frame_set(f)
    for d in final_de:
        m = pb[d].matrix
        o = samples[f][d]
        ep = (m.to_translation() - o.to_translation()).length
        er = math.degrees(m.to_quaternion().rotation_difference(o.to_quaternion()).angle)
        er = min(er, 360.0 - er)
        po = por_osso.get(d, (0, 0, 0)); por_osso[d] = (max(po[0], ep), max(po[1], er), f if er > po[1] else po[2])
        if ep > erro_pos:
            erro_pos, pior_osso = ep, f'{d}@{f}'
        erro_rot = max(erro_rot, er)
for d, (ep, er, f) in sorted(por_osso.items(), key=lambda x: -x[1][0])[:5]:
    print(f'  pior {d}: {ep * 10:.2f}mm {er:.2f}° f{f}', flush=True)
print(f'RIG chaves={total_chaves} erro_pos_max={erro_pos * 10:.2f}mm ({pior_osso}) erro_rot_max={erro_rot:.2f}°', flush=True)

# ---------------- organização visual ----------------
col_forma = bpy.data.collections.get('Rig_Formas') or bpy.data.collections.new('Rig_Formas')
if col_forma.name not in scene.collection.children:
    scene.collection.children.link(col_forma)
col_forma.hide_viewport = True
col_forma.hide_render = True

def forma(nome, verts, arestas):
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, arestas, [])
    ob = bpy.data.objects.new(nome, me)
    col_forma.objects.link(ob)
    return ob

N = 24
circ = forma('WGT_Circulo', [(math.cos(2 * math.pi * i / N), 0, math.sin(2 * math.pi * i / N)) for i in range(N)],
             [(i, (i + 1) % N) for i in range(N)])
cv = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
cubo = forma('WGT_Cubo', cv, [(a, b) for a in range(8) for b in range(a + 1, 8) if sum(u != v for u, v in zip(cv[a], cv[b])) == 1])
esf_v, esf_e = [], []
for eixo in range(3):
    base = len(esf_v)
    for i in range(N):
        t = 2 * math.pi * i / N
        p = [0, 0, 0]
        p[(eixo + 1) % 3], p[(eixo + 2) % 3] = math.cos(t), math.sin(t)
        esf_v.append(tuple(p))
        esf_e.append((base + i, base + (i + 1) % N))
esfera = forma('WGT_Esfera', esf_v, esf_e)

bc = arm.data.collections
cols = {k: (bc.get(k) or bc.new(k)) for k in ('Controles FK', 'Controles IK', 'Mecanismo', 'Ossos Synty')}
for b in arm.data.bones:
    for c in list(b.collections):
        c.unassign(b)
    n = b.name
    if n.startswith(('IK_', 'Polo_', 'CTRL_')):
        cols['Controles IK' if n.startswith(('IK_', 'Polo_')) else 'Controles FK'].assign(b)
    elif n.startswith('FK_'):
        cols['Controles FK'].assign(b)
    elif n.startswith(('MCH_', 'RES_', 'H_')):
        cols['Mecanismo'].assign(b)
    else:
        cols['Ossos Synty'].assign(b)
cols['Mecanismo'].is_visible = False
cols['Ossos Synty'].is_visible = False

def cor(n):
    if n.endswith('_L'):
        return 'THEME04'   # azul
    if n.endswith('_R'):
        return 'THEME01'   # vermelho
    return 'THEME09'       # amarelo

for b in pb:
    n = b.name
    if n.startswith(('MCH_', 'RES_', 'H_')) or not n.startswith(('FK_', 'IK_', 'Polo_', 'CTRL_')):
        continue
    L = arm.data.bones[n].length
    if n.startswith('IK_'):
        b.custom_shape, s = cubo, 6.0 / max(L, 1e-3)
        b.custom_shape_scale_xyz = (s, s * 0.5, s)
    elif n.startswith('Polo_'):
        b.custom_shape, s = esfera, 3.0 / max(L, 1e-3)
        b.custom_shape_scale_xyz = (s, s, s)
    elif n == 'CTRL_Raiz':
        b.custom_shape = circ
        b.custom_shape_scale_xyz = (1.0, 1.0, 1.0)
    elif n == 'CTRL_Quadril':
        b.custom_shape = circ
        b.custom_shape_scale_xyz = (1.0, 1.0, 1.0)
    else:
        b.custom_shape = circ
        dedo = n.startswith(('FK_Thumb', 'FK_IndexFinger', 'FK_Finger'))
        r = (1.6 if dedo else 9.0) / max(L, 1e-3)
        b.custom_shape_scale_xyz = (r, r, r)
        b.custom_shape_translation = (0, L * 0.35, 0)
    b.use_custom_shape_bone_size = True
    b.color.palette = cor(n)
    arm.data.bones[n].color.palette = cor(n)
    # controles FK só giram; raiz, quadril, IK e polos também transladam
    if n.startswith('FK_'):
        b.lock_location = (True, True, True)
    if n.startswith('Polo_'):
        b.lock_rotation = (True, True, True)
        b.lock_rotation_w = True

arm.show_in_front = True
arm.data.display_type = 'OCTAHEDRAL'
arm.data.show_bone_custom_shapes = True
scene.frame_set(F0)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.wm.save_mainfile(filepath=str(BLEND))
print('RIG OK', BLEND, flush=True)
