# Gera Pass_Through_Fog_01 (atravessar a fog wall, estilo Souls) a partir do walk RM do Kevin Iglesias.
# Uso: blender.exe -b --factory-startup --python build_fog_pass.py
import bpy, math, os
from mathutils import Vector, Matrix, Quaternion

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SRC = os.path.join(ROOT, "Assets/Addons/Kevin Iglesias/Human Animations/Animations/Male/Movement/Walk/RootMotion/HumanM@Walk01_Forward [RM].fbx")
OUT_FBX = os.path.join(ROOT, "Assets/Art/Animations/Humanoid/_Core/Interaction/Pass_Through_Fog_01.fbx")
OUT_BLEND = os.path.join(ROOT, "ArtSource/FogWall/Pass_Through_Fog_01.blend")

FPS = 30
DURATION = 2.4        # segundos
SPEED_SCALE = 0.43    # walk original ~2 m/s -> ~0.85 m/s: passo pesado contra a névoa
BLEND_IN, BLEND_OUT = 0.45, 0.35  # segundos do braço/inclinação entrando e saindo

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
src = arm.animation_data.action
sc = bpy.context.scene
f0, f1 = (int(x) for x in src.frame_range)
SRC_FPS = sc.render.fps
PERIOD = f1 - f0
P = arm.pose.bones
names = [b.name for b in arm.data.bones]
# cópia que continua tocando o walk original enquanto o armature principal recebe a action nova
src_arm = arm.copy(); sc.collection.objects.link(src_arm)
SP = src_arm.pose.bones

def sample(frame):
    i = math.floor(frame); sc.frame_set(i, subframe=frame - i)
    return {n: SP[n].matrix_basis.copy() for n in names}

first, last = sample(f0), sample(f1)
root_delta = last["B-root"].translation - first["B-root"].translation  # avanço por ciclo, espaço do osso

assert all(pb.rotation_mode == 'QUATERNION' for pb in P)
up = Vector((0, 1, 0))
sc.frame_set(f1); h1 = P["B-root"].head.copy(); sc.frame_set(f0); h0 = P["B-root"].head.copy()
fwd = (h1 - h0).normalized()
left = up.cross(fwd).normalized()
assert abs(fwd.dot(up)) < 0.05 and left.dot(P["B-upperArm.L"].head - P["B-upperArm.R"].head) > 0, (fwd, left)

def palm_normal(PB, sign=1.0):
    h = PB["B-hand.L"]; hd = (h.tail - h.head).normalized()
    return (hd.cross(PB["B-indexFinger01.L"].head - PB["B-pinky01.L"].head)).normalized() * sign

# sinal calibrado pelos dedos curvados do walk original (curvam para o lado da palma)
sc.frame_set(f0)
_h = SP["B-hand.L"]; _hd = (_h.tail - _h.head).normalized()
_curl = SP["B-middleFinger03.L"].tail - SP["B-middleFinger01.L"].head
PALM_SIGN = 1.0 if palm_normal(SP).dot(_curl - _hd * _curl.dot(_hd)) > 0 else -1.0
_pn = palm_normal
palm_normal = lambda PB: _pn(PB, PALM_SIGN)

def rotate_about_head(pb, q):
    m = pb.matrix.copy(); h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ m
    bpy.context.view_layer.update()

def aim(pb, target, w):
    cur = (pb.tail - pb.head).normalized()
    q = cur.rotation_difference(target.normalized())
    rotate_about_head(pb, Quaternion().slerp(q, w))

def axis_rot(axis, deg, w):
    return Quaternion(axis.normalized(), math.radians(deg * w))

def smooth(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

n_frames = int(round(DURATION * FPS))
out = bpy.data.actions.new("Pass_Through_Fog_01")
arm.animation_data.action = out
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, n_frames

prev_q = {}
for i in range(n_frames + 1):
    t = i / FPS
    w = smooth(t / BLEND_IN) * smooth((DURATION - t) / BLEND_OUT)
    s = t * SRC_FPS * SPEED_SCALE
    cyc, local = divmod(s, PERIOD)
    pose = sample(f0 + local)
    pose["B-root"].translation = pose["B-root"].translation + root_delta * cyc
    for n in names:
        P[n].matrix_basis = pose[n]
    bpy.context.view_layer.update()

    # tronco curvado contra a névoa, cabeça baixa
    for n, deg in (("B-spine", 5), ("B-chest", 6), ("B-neck", 4), ("B-head", 8)):
        rotate_about_head(P[n], axis_rot(left, -deg, w))

    # braço esquerdo estendido à frente, cotovelo levemente dobrado
    aim(P["B-upperArm.L"], fwd - up * 0.12 + left * 0.38, w)
    aim(P["B-forearm.L"], fwd + up * 0.08 + left * 0.10, w)

    # mão aberta: dedos quase retos (repouso do rig), polegar só relaxa
    for n in names:
        if n.endswith(".L") and ("Finger" in n or "pinky" in n or "thumb" in n):
            k = 0.5 if "thumb" in n else 0.85
            mb = P[n].matrix_basis.copy()
            q = mb.to_quaternion().slerp(Quaternion(), k * w)
            P[n].matrix_basis = Matrix.LocRotScale(mb.translation, q, None)
    bpy.context.view_layer.update()

    # prona o antebraço até a palma ficar para baixo/frente
    hand = P["B-hand.L"]
    hdir = (hand.tail - hand.head).normalized()
    palm = palm_normal(P)
    want = -up + fwd * 0.6
    fa = P["B-forearm.L"]; fdir = (fa.tail - fa.head).normalized()
    a = (palm - fdir * palm.dot(fdir)).normalized(); b = (want - fdir * want.dot(fdir)).normalized()
    ang = math.atan2(a.cross(b).dot(fdir), a.dot(b))
    rotate_about_head(fa, Quaternion(fdir, ang * w))
    # punho estendido: dedos para cima, palma tocando a névoa
    hdir = (hand.tail - hand.head).normalized()
    palm = palm_normal(P)
    rotate_about_head(hand, Quaternion(hdir.cross(-palm).normalized(), math.radians(-25 * w)))

    for n in names:
        pb = P[n]
        q = pb.rotation_quaternion.copy()
        if n in prev_q and prev_q[n].dot(q) < 0:  # anti-flip entre frames
            q.negate(); pb.rotation_quaternion = q
        prev_q[n] = q
        pb.keyframe_insert("location", frame=i)
        pb.keyframe_insert("rotation_quaternion", frame=i)

bpy.data.objects.remove(src_arm)
bpy.data.actions.remove(src)
os.makedirs(os.path.dirname(OUT_FBX), exist_ok=True)
os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
# raiz extra: a Unity troca o nó raiz pelo nome do arquivo, e o avatar copiado exige "Rig/B-root"
root = bpy.data.objects.new("HumanM_Root", None); sc.collection.objects.link(root)
arm.parent = root
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); root.select_set(True)
bpy.ops.export_scene.fbx(
    filepath=OUT_FBX, use_selection=True, object_types={'ARMATURE', 'EMPTY'},
    global_scale=0.01,  # o FBX do Kevin entra no Blender 100x maior (quadril a 93 un.)
    add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False,
    bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.0,
    axis_forward='-Z', axis_up='Y')
print("OK", n_frames, "frames ->", OUT_FBX)
