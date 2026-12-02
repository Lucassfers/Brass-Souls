"""Biblioteca comum das animações Parry / Riposte (Blender headless).

Personagem: rig Synty ModularCharacters (o mesmo avatar do Player.prefab e do Enemy.prefab),
reaproveitado do .blend sem rig da Caldeira. Tudo é autorado por controles (quadril, coluna,
cabeça, IK de braços e pernas, mãos por direção da lâmina/escudo) resolvidos quadro a quadro,
então pés plantados e o contato da lâmina são exatos.

Convenções do espaço do personagem (Blender, metros, armature na origem):
  frente = -Y, esquerda = +X, cima = +Z.
  yaw  > 0 gira para a esquerda; pitch > 0 inclina para a frente; roll > 0 tomba para a esquerda.
"""
import bpy, math, json, os
from pathlib import Path
from array import array
from mathutils import Vector, Matrix, Quaternion

ROOT = Path(__file__).resolve().parents[3]
BASE_BLEND = ROOT / 'ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01_sem_rig.blend'
BAKE_JSON = ROOT / 'ArtSource/Caldeira/anim/caldeira_activate_bake.json'
OUT_DIR = ROOT / 'ArtSource/ParryRiposte'
RENDER_DIR = OUT_DIR / 'renders'
FPS = 30
# Unity (mão esquerda, Y para cima) -> Blender (mão direita, Z para cima)
C = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

# O armature importado do FBX da Synty tem rotação X 90° e escala .01: o espaço do armature é Y-up (cm).
# "Espaço do personagem" = mundo do armature na pose canônica (Z-up, metros).
G = Matrix.Rotation(math.radians(90), 4, 'X')
GQ = G.to_quaternion()
GI = G.inverted()
GIQ = GQ.inverted()
A_CANON = G @ Matrix.Scale(0.01, 4)

FWD = Vector((0, -1, 0))
LEFT = Vector((1, 0, 0))
UP = Vector((0, 0, 1))


# ----------------------------------------------------------------------------- math
def rad(d):
    return math.radians(d)


def Rx(d):
    return Quaternion((1, 0, 0), rad(d))


def Ry(d):
    return Quaternion((0, 1, 0), rad(d))


def Rz(d):
    return Quaternion((0, 0, 1), rad(d))


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    return Rz(yaw) @ Rx(pitch) @ Ry(roll)


def V(*a):
    if len(a) == 1:
        return Vector(a[0])
    return Vector(a)


def frame_rot(u0, n0, u1, n1):
    """Rotação que leva o referencial (u0, n0) para (u1, n1) (n é ortogonalizado contra u)."""
    def basis(u, n):
        u = u.normalized()
        n = (n - u * n.dot(u))
        if n.length < 1e-8:
            n = u.orthogonal()
        n.normalize()
        w = u.cross(n)
        return Matrix((u, n, w)).transposed()
    return (basis(u1, n1) @ basis(u0, n0).transposed()).to_quaternion()


def swing_twist(q, axis):
    axis = axis.normalized()
    p = Vector((q.x, q.y, q.z))
    proj = axis * p.dot(axis)
    tw = Quaternion((q.w, proj.x, proj.y, proj.z))
    if tw.magnitude < 1e-9:
        tw = Quaternion()
    else:
        tw.normalize()
    sw = q @ tw.inverted()
    return sw, tw


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ keyframed channels
class Track:
    """Canal com chaves (tempo em quadros). Interpolação Hermite monotônica (sem overshoot)
    ou 'step'/'lin'. Valores podem ser float ou Vector."""

    def __init__(self, keys, mode='smooth'):
        self.keys = sorted(keys, key=lambda k: k[0])
        self.mode = mode

    def __call__(self, f):
        k = self.keys
        if f <= k[0][0]:
            return _copy(k[0][1])
        if f >= k[-1][0]:
            return _copy(k[-1][1])
        for i in range(len(k) - 1):
            f0, v0 = k[i][0], k[i][1]
            f1, v1 = k[i + 1][0], k[i + 1][1]
            if f0 <= f <= f1:
                t = (f - f0) / (f1 - f0) if f1 > f0 else 1.0
                ease = k[i + 1][2] if len(k[i + 1]) > 2 else self.mode
                return _interp(k, i, t, ease)
        return _copy(k[-1][1])


def _copy(v):
    return v.copy() if hasattr(v, 'copy') else v


def _interp(k, i, t, ease):
    v0, v1 = k[i][1], k[i + 1][1]
    if ease == 'lin':
        return v0 + (v1 - v0) * t
    if ease == 'step':
        return _copy(v0)
    if ease == 'in':        # acelera (sai devagar, chega rápido): golpes
        s = t * t * t
        return v0 + (v1 - v0) * s
    if ease == 'out':       # desacelera (sai rápido, chega devagar): impacto -> repouso
        s = 1 - (1 - t) ** 3
        return v0 + (v1 - v0) * s
    if ease == 'snap':      # muito rápido no começo
        s = 1 - (1 - t) ** 5
        return v0 + (v1 - v0) * s
    # 'smooth': Catmull-Rom com tangentes limitadas (Fritsch-Carlson por componente)
    f0, f1 = k[i][0], k[i + 1][0]
    h = f1 - f0

    def tangent(j):
        if j <= 0 or j >= len(k) - 1:
            return v1 * 0 if hasattr(v1, 'copy') else 0.0
        a, b, c = k[j - 1], k[j], k[j + 1]
        d0 = (b[1] - a[1]) / max(1e-6, b[0] - a[0])
        d1 = (c[1] - b[1]) / max(1e-6, c[0] - b[0])
        if hasattr(d0, 'copy'):
            out = d0.copy()
            for q in range(len(out)):
                out[q] = 0.0 if d0[q] * d1[q] <= 0 else 2 * d0[q] * d1[q] / (d0[q] + d1[q])
            return out
        return 0.0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)

    m0, m1 = tangent(i), tangent(i + 1)
    t2, t3 = t * t, t * t * t
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    return v0 * h00 + m0 * (h10 * h) + v1 * h01 + m1 * (h11 * h)


# --------------------------------------------------------------------------- scene
def open_base():
    bpy.ops.wm.open_mainfile(filepath=str(BASE_BLEND))
    bpy.context.preferences.filepaths.save_version = 0
    for o in list(bpy.data.objects):
        if any(c.name in ('Caldeira', 'Cena') for c in o.users_collection):
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        if c.name in ('Caldeira', 'Cena'):
            bpy.data.collections.remove(c)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    arm = bpy.data.objects['Personagem_Synty']
    arm.animation_data_clear()
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
        pb.rotation_mode = 'QUATERNION'
    for sc in bpy.data.scenes:
        sc.render.fps, sc.render.fps_base = FPS, 1.0
    return arm


def duplicate_character(arm, name, collection_name):
    col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(col)
    arm2 = arm.copy()
    arm2.data = arm.data.copy()
    arm2.name = name
    col.objects.link(arm2)
    for o in list(arm.children):
        if o.type != 'MESH':
            continue
        m = o.copy()
        col.objects.link(m)
        m.parent = arm2
        for mod in m.modifiers:
            if mod.type == 'ARMATURE':
                mod.object = arm2
    return arm2


def set_character_color(arm, rgba):
    for o in arm.children:
        if o.type == 'MESH':
            o.color = rgba


# ------------------------------------------------------------------------------ rig
SIDES = ('L', 'R')


def finger_names(side):
    s = '' if side == 'L' else ' 1'
    return {
        'thumb': ['Thumb_01' + s, 'Thumb_02' + s, 'Thumb_03' + s],
        'index': ['IndexFinger_01' + s, 'IndexFinger_02' + s, 'IndexFinger_03' + s, 'IndexFinger_04' + s],
        'finger': ['Finger_01' + s, 'Finger_02' + s, 'Finger_03' + s, 'Finger_04' + s],
    }


class Rig:
    def __init__(self, arm):
        self.arm = arm
        bones = arm.data.bones
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        self.children = {b.name: [c.name for c in b.children] for b in bones}
        roots = [b.name for b in bones if b.parent is None]
        self.order = []
        stack = list(roots)
        while stack:
            n = stack.pop(0)
            self.order.append(n)
            stack.extend(self.children[n])
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        self.R0 = {n: (GQ @ m.to_quaternion()).normalized() for n, m in self.rest.items()}
        self.h0 = {n: (G @ m.translation) * 0.01 for n, m in self.rest.items()}
        self.rest_rel = {}
        for n in self.order:
            p = self.parent[n]
            self.rest_rel[n] = (self.rest[p].inverted() @ self.rest[n]) if p else self.rest[n]
        self.rest_rel_inv = {n: m.inverted() for n, m in self.rest_rel.items()}
        # comprimentos
        self.len = {}
        for s in SIDES:
            self.len['arm_a' + s] = (self.h0['Elbow_' + s] - self.h0['Shoulder_' + s]).length
            self.len['arm_b' + s] = (self.h0['Hand_' + s] - self.h0['Elbow_' + s]).length
            self.len['leg_a' + s] = (self.h0['LowerLeg_' + s] - self.h0['UpperLeg_' + s]).length
            self.len['leg_b' + s] = (self.h0['Ankle_' + s] - self.h0['LowerLeg_' + s]).length
        self.prev_q = {}

    # -------- FK
    def full(self, D):
        Df = {}
        for n in self.order:
            p = self.parent[n]
            Df[n] = D[n] if n in D else (Df[p] if p else Quaternion())
        return Df

    def heads(self, D, hips):
        Df = self.full(D)
        head = {}
        for n in self.order:
            p = self.parent[n]
            if p is None:
                head[n] = self.h0[n].copy()
            elif n == 'Hips':
                head[n] = hips.copy()
            else:
                head[n] = head[p] + Df[p] @ (self.h0[n] - self.h0[p])
        return Df, head

    def head_of(self, D, hips, name):
        chain = []
        n = name
        while n is not None:
            chain.append(n)
            n = self.parent[n]
        chain.reverse()
        cur = None
        dprev = None
        pos = None
        Dcur = Quaternion()
        for n in chain:
            p = self.parent[n]
            if p is None:
                pos = self.h0[n].copy()
            elif n == 'Hips':
                pos = hips.copy()
            else:
                pos = pos + Dcur @ (self.h0[n] - self.h0[p])
            Dcur = D.get(n, Dcur)
        return pos

    def apply(self, D, hips, frame=None):
        Df, head = self.heads(D, hips)
        P = {}
        for n in self.order:
            P[n] = Matrix.Translation(GI @ (head[n] * 100.0)) @ (GIQ @ Df[n] @ self.R0[n]).to_matrix().to_4x4()
        pbs = self.arm.pose.bones
        for n in self.order:
            p = self.parent[n]
            if p is None:
                basis = self.rest_rel_inv[n] @ P[n]
            else:
                basis = self.rest_rel_inv[n] @ (P[p].inverted() @ P[n])
            pb = pbs[n]
            loc, q, _ = basis.decompose()
            if n in self.prev_q and self.prev_q[n].dot(q) < 0:
                q.negate()
            self.prev_q[n] = q
            pb.location = loc
            pb.rotation_quaternion = q
            pb.scale = (1, 1, 1)
            if frame is not None:
                pb.keyframe_insert('location', frame=frame, group=n)
                pb.keyframe_insert('rotation_quaternion', frame=frame, group=n)
                pb.keyframe_insert('scale', frame=frame, group=n)
        return Df, head

    # -------- IK
    @staticmethod
    def two_bone(S, W, a, b, pole, max_frac=0.9995):
        dv = W - S
        d = dv.length
        d = min(max(d, abs(a - b) + 1e-4), (a + b) * max_frac)
        e = dv.normalized() if dv.length > 1e-8 else Vector((0, 0, -1))
        W2 = S + e * d
        pp = pole - e * pole.dot(e)
        if pp.length < 1e-6:
            pp = e.orthogonal()
        pp.normalize()
        cosA = (a * a + d * d - b * b) / (2 * a * d)
        sinA = math.sqrt(max(0.0, 1 - cosA * cosA))
        E = S + e * (a * cosA) + pp * (a * sinA)
        return E, W2

    def solve_arm(self, D, hips, side, wrist, pole, hand_q, twist_share=1.0, max_twist=110.0, max_reach=0.9995):
        S = self.head_of(D, hips, 'Shoulder_' + side)
        a, b = self.len['arm_a' + side], self.len['arm_b' + side]
        # max_reach < 1 garante cotovelo dobrado (0,88 da soma ~= 55° de flexão mínima)
        E, W = self.two_bone(S, wrist, a, b, pole, max_reach)
        h0 = self.h0
        u0 = (h0['Elbow_' + side] - h0['Shoulder_' + side]).normalized()
        v0 = (h0['Hand_' + side] - h0['Elbow_' + side]).normalized()
        n0u = u0.cross(FWD).normalized()
        n0v = v0.cross(FWD).normalized()
        u1 = (E - S).normalized()
        v1 = (W - E).normalized()
        n1 = u1.cross(v1)
        if n1.length < 1e-5:
            n1 = u1.cross(pole)
        n1.normalize()
        Dup = frame_rot(u0, n0u, u1, n1)
        Dlo = frame_rot(v0, n0v, v1, n1)
        rel = Dlo.inverted() @ hand_q
        sw, tw = swing_twist(rel, v0)
        ang = 2 * math.acos(max(-1.0, min(1.0, abs(tw.w))))
        share = twist_share
        if math.degrees(ang) * share > max_twist:
            share = max_twist / max(1e-6, math.degrees(ang))
        Dlo = Dlo @ Quaternion().slerp(tw, share)
        D['Shoulder_' + side] = Dup
        D['Elbow_' + side] = Dlo
        D['Hand_' + side] = hand_q
        return E, W

    def solve_leg(self, D, hips, side, ankle, pole, foot_q, ball_q=None):
        H = self.head_of(D, hips, 'UpperLeg_' + side)
        a, b = self.len['leg_a' + side], self.len['leg_b' + side]
        K, A = self.two_bone(H, ankle, a, b, pole)
        h0 = self.h0
        u0 = (h0['LowerLeg_' + side] - h0['UpperLeg_' + side]).normalized()
        v0 = (h0['Ankle_' + side] - h0['LowerLeg_' + side]).normalized()
        back = -FWD
        n0u = u0.cross(back).normalized()
        n0v = v0.cross(back).normalized()
        u1 = (K - H).normalized()
        v1 = (A - K).normalized()
        n1 = u1.cross(v1)
        if n1.length < 1e-5:
            n1 = u1.cross(-pole)
        n1.normalize()
        D['UpperLeg_' + side] = frame_rot(u0, n0u, u1, n1)
        D['LowerLeg_' + side] = frame_rot(v0, n0v, v1, n1)
        D['Ankle_' + side] = foot_q
        D['Ball_' + side] = ball_q if ball_q is not None else foot_q
        return K, A

    def fingers(self, D, side, grip=0.0, spread=0.0, thumb=None):
        """grip 0 = dedos estendidos (rest), 1 = punho fechado. Relativo à mão."""
        hand = D['Hand_' + side]
        fn = finger_names(side)
        # eixo de flexão no referencial de repouso da mão (palma para baixo no T-pose)
        axis = Vector((0, 1, 0)) if side == 'L' else Vector((0, -1, 0))
        thumb = grip if thumb is None else thumb
        for chain_name in ('index', 'finger'):
            chain = fn[chain_name]
            q = hand
            for j, n in enumerate(chain[:3]):
                ang = (70, 95, 60)[j] * grip
                q = q @ Quaternion(axis, rad(ang))
                D[n] = q
            D[chain[3]] = q
        # polegar: dobra para dentro da palma
        tq = hand
        taxis = Vector((0.35, 0.6 if side == 'L' else -0.6, 0.7))
        if side == 'R':
            taxis = Vector((-0.35, -0.6, 0.7))
        taxis.normalize()
        for j, n in enumerate(fn['thumb']):
            tq = tq @ Quaternion(taxis, rad((25, 35, 30)[j] * thumb))
            D[n] = tq


# --------------------------------------------------------------- unity frames / weapons
def _m(v):
    return Matrix([v[i:i + 4] for i in range(0, 16, 4)])


def unity_trs(pos, quat_xyzw, scale=(1, 1, 1)):
    x, y, z, w = quat_xyzw
    q = Quaternion((w, x, y, z))
    return Matrix.Translation(Vector(pos)) @ q.to_matrix().to_4x4() @ Matrix.Diagonal(Vector((*scale, 1)))


def load_unity_rest():
    data = json.loads(BAKE_JSON.read_text())
    return {n['name']: _m(n['matrix']) for n in data['rest']}


# Prefab data (Player.prefab / Weapon_*.prefab)
SWORD_CHAIN = [  # filho de Hand_R: slot -> pivot -> model -> RustySword
    ((0, 0, 0), (0, 0, 0, 1), (100, 100, 100)),
    ((0.09431432, 0.035494547, 0.0060843388), (-0.47998968, 0.3136911, -0.54777926, 0.6092172), (1, 1, 1)),
]
SWORD_MODEL = ((0, -0.007, 0), (0, 0.7033327, 0, 0.71086085), (1, 1, 1))
SHIELD_CHAIN = [  # filho de Hand_L
    ((-1.1068463, 0.28980485, 2.237091), (-0.33157313, 0.94054735, -0.07365609, -0.0021958523), (100, 100, 100)),
    ((-0.08948338, 0.00604243, 0.05737224), (-0.69808006, -0.19943674, 0.2631984, 0.6353235), (1, 1, 1)),
]
SWORD_FBX = ROOT / 'Assets/Danvil/Rusty Sword/Meshes/RustySword.fbx'
SHIELD_FBX = ROOT / 'Assets/Synty/PolygonFantasyHeroCharacters/Models/Weapons/SM_Wep_Shield_02.fbx'


def chain_matrix(chain):
    m = Matrix.Identity(4)
    for pos, q, s in chain:
        m = m @ unity_trs(pos, q, s)
    return m


class Weapons:
    """Calcula, no repouso do rig, o referencial do pivot da espada/escudo em espaço do personagem
    (metros) e importa as malhas reais presas aos ossos das mãos."""

    def __init__(self):
        self.urest = load_unity_rest()
        # pivot (Unity) em espaço Blender do personagem, metros
        self.sword_pivot = C @ self.urest['Hand_R'] @ chain_matrix(SWORD_CHAIN)
        self.shield_pivot = C @ self.urest['Hand_L'] @ chain_matrix(SHIELD_CHAIN)

    def import_mesh(self, fbx, place_unity, arm, bone, name):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(fbx), use_anim=False)
        new = [o for o in bpy.data.objects if o not in before]
        place = C @ place_unity @ C.inverted()   # mapeia a cena importada pelo Blender para o lugar da Unity
        meshes = []
        for o in new:
            if o.type == 'MESH':
                mw = place @ o.matrix_world
                me = o.data.copy()
                me.transform(A_CANON.inverted() @ mw)  # vértices em espaço da armature (Y-up, cm)
                obj = bpy.data.objects.new(name, me)
                meshes.append(obj)
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)
        out = []
        for obj in meshes:
            for c in arm.users_collection:
                c.objects.link(obj)
            obj.parent = arm
            obj.matrix_parent_inverse = Matrix.Identity(4)
            obj.matrix_basis = Matrix.Identity(4)
            vg = obj.vertex_groups.new(name=bone)
            vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
            mod = obj.modifiers.new('Armature', 'ARMATURE')
            mod.object = arm
            out.append(obj)
        return out

    def attach(self, arm, sword=True, shield=True, tag=''):
        objs = []
        if sword:
            place = self.urest['Hand_R'] @ chain_matrix(SWORD_CHAIN) @ unity_trs(*SWORD_MODEL)
            objs += self.import_mesh(SWORD_FBX, place, arm, 'Hand_R', 'Espada' + tag)
        if shield:
            place = self.urest['Hand_L'] @ chain_matrix(SHIELD_CHAIN)
            objs += self.import_mesh(SHIELD_FBX, place, arm, 'Hand_L', 'Escudo' + tag)
        return objs

    def measure_sword(self, sword_objs):
        """Eixo da lâmina = +Y do pivot. Mede a ponta real pela malha (em espaço do personagem)."""
        piv = self.sword_pivot
        o = piv.translation.copy()
        axis = (piv.to_3x3() @ Vector((0, 1, 0))).normalized()
        xa = (piv.to_3x3() @ Vector((1, 0, 0))).normalized()
        za = (piv.to_3x3() @ Vector((0, 0, 1))).normalized()
        best, ext_x, ext_z = -1e9, 0.0, 0.0
        tip = None
        for obj in sword_objs:
            for v in obj.data.vertices:
                p = A_CANON @ v.co
                d = (p - o).dot(axis)
                if d > best:
                    best, tip = d, p.copy()
                if d > 0.3:
                    ext_x = max(ext_x, abs((p - o).dot(xa)))
                    ext_z = max(ext_z, abs((p - o).dot(za)))
        edge = xa if ext_x > ext_z else za
        return {'origin': o, 'axis': axis, 'tip': tip, 'length': best, 'edge': edge}

    def measure_shield(self, shield_objs, hand_center):
        piv = self.shield_pivot
        axes = [(piv.to_3x3() @ Vector(a)).normalized() for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
        pts = [A_CANON @ v.co for o in shield_objs for v in o.data.vertices]
        cen = sum(pts, Vector()) / len(pts)
        ext = [max(abs((p - cen).dot(a)) for p in pts) for a in axes]
        thin = min(range(3), key=lambda i: ext[i])
        normal = axes[thin]
        if (cen - hand_center).dot(normal) < 0:
            normal = -normal
        long_i = max(range(3), key=lambda i: ext[i])
        return {'center': cen, 'normal': normal, 'long': axes[long_i], 'ext': ext}


# ------------------------------------------------------------------------- center of mass
COM_W = [('Hips', 0.15), ('Spine_01', 0.10), ('Spine_02', 0.10), ('Spine_03', 0.12), ('Head', 0.08),
         ('Shoulder_L', 0.028), ('Shoulder_R', 0.028), ('Elbow_L', 0.016), ('Elbow_R', 0.016),
         ('Hand_L', 0.006), ('Hand_R', 0.006),
         ('UpperLeg_L', 0.10), ('UpperLeg_R', 0.10), ('LowerLeg_L', 0.045), ('LowerLeg_R', 0.045),
         ('Ankle_L', 0.015), ('Ankle_R', 0.015)]
SEG_END = {'Hips': 'Spine_01', 'Spine_01': 'Spine_02', 'Spine_02': 'Spine_03', 'Spine_03': 'Neck',
           'Head': 'Head_Attachment', 'Shoulder_L': 'Elbow_L', 'Shoulder_R': 'Elbow_R',
           'Elbow_L': 'Hand_L', 'Elbow_R': 'Hand_R', 'Hand_L': 'Finger_02', 'Hand_R': 'Finger_02 1',
           'UpperLeg_L': 'LowerLeg_L', 'UpperLeg_R': 'LowerLeg_R', 'LowerLeg_L': 'Ankle_L',
           'LowerLeg_R': 'Ankle_R', 'Ankle_L': 'Toes_L', 'Ankle_R': 'Toes_R'}


def center_of_mass(head):
    tot = 0.0
    acc = Vector()
    for n, w in COM_W:
        p = (head[n] + head[SEG_END[n]]) * 0.5
        acc += p * w
        tot += w
    return acc / tot


# ----------------------------------------------------------------------------- export
def flatten_wrapper(out_path, wrapper_name):
    """Igual ao export da Caldeira: dobra o wrapper de escala .01 dentro de Root."""
    from io_scene_fbx import parse_fbx, encode_bin
    document, version = parse_fbx.parse(str(out_path))
    records = next(e for e in document.elems if e.id == b'Objects')
    connections = next(e for e in document.elems if e.id == b'Connections')
    models = {e.props[1].split(b'\x00')[0]: e for e in records.elems if e.id == b'Model'}
    wrapper, root = models[wrapper_name.encode()], models[b'Root']
    wrapper_id, root_id = wrapper.props[0], root.props[0]
    props = next(e for e in wrapper.elems if e.id == b'Properties70')
    values = {p.props[0]: p.props[-3:] for p in props.elems}
    assert max(abs(v) for v in values[b'Lcl Translation']) < 1e-6
    assert max(abs(v) for v in values[b'Lcl Rotation']) < 1e-5
    scale = values[b'Lcl Scaling'][0]
    assert max(abs(v - scale) for v in values[b'Lcl Scaling']) < 1e-7
    for p in next(e for e in root.elems if e.id == b'Properties70').elems:
        if p.props[0] in (b'Lcl Translation', b'Lcl Scaling'):
            p.props[-3:] = [v * scale for v in p.props[-3:]]
    nodes = {e.props[1] for e in connections.elems if e.props[0] == b'OP' and e.props[2] == root_id and e.props[3] in (b'Lcl Translation', b'Lcl Scaling')}
    curves = {e.props[1] for e in connections.elems if e.props[0] == b'OP' and e.props[2] in nodes}
    for record in records.elems:
        if record.id == b'AnimationCurve' and record.props[0] in curves:
            for prop in record.elems:
                if prop.id == b'KeyValueFloat':
                    prop.props[0] = array('f', (v * scale for v in prop.props[0]))
    for connection in connections.elems:
        if connection.props[:3] == [b'OO', root_id, wrapper_id]:
            connection.props[2] = 0
    connections.elems[:] = [e for e in connections.elems if wrapper_id not in e.props[1:3]]
    records.elems[:] = [e for e in records.elems if e is not wrapper]

    def writable(element):
        out = encode_bin.FBXElem(element.id)
        methods = {'Y': 'int16', 'C': 'char', 'B': 'bool', 'Z': 'int8', 'I': 'int32', 'L': 'int64', 'F': 'float32',
                   'D': 'float64', 'S': 'string', 'R': 'bytes', 'f': 'float32_array', 'd': 'float64_array',
                   'i': 'int32_array', 'l': 'int64_array', 'b': 'bool_array', 'c': 'byte_array'}
        for kind, value in zip(element.props_type, element.props):
            getattr(out, 'add_' + methods[chr(kind)])(value)
        out.elems = [writable(e) for e in element.elems]
        return out
    encode_bin.write(str(out_path), writable(document), version)


def export_clip(arm, action, out_path, frame_end):
    """Exporta só o esqueleto com a action, com o armature na pose canônica (origem, escala .01)."""
    sc = bpy.context.scene
    # O .blend base (Caldeira) está a 24 fps: sem isto a Unity lê os clipes 25% mais longos.
    sc.render.fps, sc.render.fps_base = FPS, 1.0
    saved_mw = arm.matrix_world.copy()
    saved_name = arm.name
    other = bpy.data.objects.get('ModularCharacters')
    if other is not None and other is not arm:
        other.name = 'ModularCharacters_tmp'
    arm.matrix_world = A_CANON
    arm.name = 'ModularCharacters'
    arm.animation_data.action = action
    sc.frame_start, sc.frame_end = 0, frame_end
    sc.frame_set(0)
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    os.makedirs(os.path.dirname(str(out_path)), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=str(out_path), use_selection=True, object_types={'ARMATURE'},
        global_scale=1, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z', axis_up='Y', use_space_transform=True, bake_space_transform=False,
        add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
        use_armature_deform_only=True, armature_nodetype='NULL',
        bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True,
        bake_anim_step=1, bake_anim_simplify_factor=0, use_mesh_modifiers=False,
        path_mode='STRIP', embed_textures=False)
    flatten_wrapper(out_path, 'ModularCharacters')
    arm.name = saved_name
    if other is not None and other is not arm:
        other.name = 'ModularCharacters'
    arm.matrix_world = saved_mw
    assert Path(out_path).is_file() and Path(out_path).stat().st_size > 1000
    print('EXPORT OK', out_path, 'frames 0..%d' % frame_end, flush=True)


# ----------------------------------------------------------------------------- render
def setup_render(res=(560, 640)):
    sc = bpy.context.scene
    try:
        sc.render.engine = 'BLENDER_WORKBENCH'
    except TypeError:
        pass
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'OBJECT'
    sh.show_shadows = True
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.background_type = 'WORLD'
    if sc.world is None:
        sc.world = bpy.data.worlds.new('Ambiente')
    sc.world.color = (.05, .055, .07)
    sc.render.film_transparent = False
    if 'Chao' not in bpy.data.objects:
        me = bpy.data.meshes.new('Chao')
        s = 6
        me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        fl = bpy.data.objects.new('Chao', me)
        sc.collection.objects.link(fl)
        fl.color = (.32, .33, .36, 1)
        # grade de 0,5 m
        gm = bpy.data.meshes.new('Grade')
        verts, edges = [], []
        k = 0
        for i in range(-12, 13):
            x = i * 0.5
            verts += [(x, -s, 0.002), (x, s, 0.002), (-s, x, 0.002), (s, x, 0.002)]
            edges += [(k, k + 1), (k + 2, k + 3)]
            k += 4
        gm.from_pydata(verts, edges, [])
        g = bpy.data.objects.new('Grade', gm)
        sc.collection.objects.link(g)
        mod = g.modifiers.new('W', 'WIREFRAME')
        mod.thickness = 0.008
        g.color = (.2, .2, .22, 1)
    return sc


def camera(name, loc, target, ortho=None, lens=50):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        cam.data.type = 'ORTHO'
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = 'PERSP'
        cam.data.lens = lens
    return cam


def render_strip(frames, cams, out_png, label=''):
    """Renderiza cada (quadro, câmera) e monta uma tira (linhas = câmeras, colunas = quadros)."""
    import numpy as np
    sc = bpy.context.scene
    tmp = RENDER_DIR / '_tmp.png'
    rows = []
    for cam in cams:
        sc.camera = cam
        row = []
        for f in frames:
            sc.frame_set(int(f))
            sc.render.filepath = str(tmp)
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(str(tmp))
            w, h = img.size
            px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
            bpy.data.images.remove(img)
            # marca do quadro: barra no topo proporcional ao índice
            px[h - 6:h, :, :3] = 0.15
            row.append(px)
        rows.append(np.concatenate(row, axis=1))
    full = np.concatenate(rows[::-1], axis=0)
    H, W = full.shape[:2]
    out = bpy.data.images.new('strip', W, H, alpha=True)
    out.pixels = full.ravel().tolist()
    out.filepath_raw = str(out_png)
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)
    if tmp.exists():
        tmp.unlink()
    print('RENDER', out_png, 'frames', list(frames), flush=True)


# ------------------------------------------------------------------------ mocap (deltas)
class MocapDeltas:
    """Importa um FBX (ex.: Kevin Iglesias) e devolve, para um tempo do clipe-fonte, a rotação de cada
    osso no mundo RELATIVA ao quadro de referência. Esse delta independe da pose de repouso do rig,
    então pode ser aplicado por cima de uma pose do rig Synty (mesma orientação: frente -Y, esquerda +X)."""

    def __init__(self, fbx, bones, ref_frame=None):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(fbx))
        self.objs = [o for o in bpy.data.objects if o not in before]
        self.arm = next(o for o in self.objs if o.type == 'ARMATURE')
        self.action = self.arm.animation_data.action
        self.f0, self.f1 = (float(x) for x in self.action.frame_range)
        self.bones = bones
        self.ref = self._world(self.f0 if ref_frame is None else ref_frame)
        self.cache = {}

    def _world(self, f):
        sc = bpy.context.scene
        i = math.floor(f)
        sc.frame_set(i, subframe=f - i)
        M = self.arm.matrix_world
        return {b: (M @ self.arm.pose.bones[b].matrix).to_3x3().normalized().to_quaternion() for b in self.bones}

    def delta(self, f, amp=1.0):
        f = max(self.f0, min(self.f1, f))
        key = round(f, 4)
        if key not in self.cache:
            w = self._world(f)
            self.cache[key] = {b: (w[b] @ self.ref[b].inverted()).normalized() for b in self.bones}
        d = self.cache[key]
        return {b: Quaternion().slerp(q, amp) for b, q in d.items()}

    def remove(self):
        for o in self.objs:
            bpy.data.objects.remove(o, do_unlink=True)


def render_grid(frames, cams, cols, out_png, res=(240, 300)):
    """Folha de contato: blocos de `cols` quadros; dentro de cada bloco, uma linha por câmera."""
    import numpy as np
    sc = bpy.context.scene
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    sc.render.resolution_x, sc.render.resolution_y = res
    tmp = RENDER_DIR / '_tmp.png'
    blocks = []
    for k in range(0, len(frames), cols):
        chunk = frames[k:k + cols]
        for cam in cams:
            sc.camera = cam
            row = []
            for f in chunk:
                sc.frame_set(int(f))
                sc.render.filepath = str(tmp)
                bpy.ops.render.render(write_still=True)
                img = bpy.data.images.load(str(tmp))
                w, h = img.size
                px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
                bpy.data.images.remove(img)
                # marcador do quadro: f pontos claros no canto (contagem visual)
                for j in range(int(f) + 1):
                    x0 = 4 + (j % 15) * 7
                    y0 = h - 8 - (j // 15) * 7
                    px[y0:y0 + 4, x0:x0 + 4, :3] = 0.95
                row.append(px)
            while len(row) < cols:
                row.append(np.zeros_like(row[0]))
            blocks.append(np.concatenate(row, axis=1))
    full = np.concatenate(blocks[::-1], axis=0)
    H, W = full.shape[:2]
    out = bpy.data.images.new('grid', W, H, alpha=True)
    out.pixels = full.ravel().tolist()
    out.filepath_raw = str(out_png)
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)
    if tmp.exists():
        tmp.unlink()
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    print('RENDER GRID', out_png, flush=True)
