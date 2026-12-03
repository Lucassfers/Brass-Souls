"""Gera Parried_01 (inimigo aparado) a partir de MOCAP do Elden Ring (corpo inteiro).

Uso: blender.exe -b --factory-startup --python-exit-code 1 --python build_parried_mocap.py [-- --no-export] [-- --render]

Fonte: vídeo "Parry in slow-mo" (YouTube XidfUPivg0w, soldado de Godrick aparado em câmera lenta), 0,5..11 s
reamostrado a 30 fps -> RGB MoCap / GEM-X -> ArtSource/ParryRiposte/mocap/er_parried_gemx.fbx.
O feito à mão (build_parry.py) ficava duro; aqui tronco, braços e cabeça copiam a rotação de cada osso do mocap
(os dois repousos são pose T com frente -Y), pernas por IK nos tornozelos do mocap com o pé mais baixo no chão.
Fim: emenda em pr_stances.stunned (= quadro 0 do Riposted_01) de E_BLEND0 a E_END.
EnableIsRipostable no quadro 15 (ParryRiposteAnimationSetup); root motion XZ pelo quadril.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector, Quaternion
from pr_lib import *
from pr_pose import Kit
from pr_stances import stunned

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DO_EXPORT = '--no-export' not in ARGS
DO_RENDER = '--render' in ARGS
E_END = 84
E_BLEND0 = 58                 # começa a emendar no atordoado do Riposted_01
OUT_ENEMY = ROOT / 'Assets/Art/Animations/Humanoid/Enemy'
MOCAP_FBX = ROOT / 'ArtSource/ParryRiposte/mocap/er_parried_gemx.fbx'

# nosso quadro -> quadro do mocap (câmera lenta ~2,6x): contato do parry (86), braços no alto (107), recua
# cambaleando (138), curva no atordoado (160) e balança devagar até 250 (depois vem o riposte do vídeo)
WARP = Track([(0, 86.0), (8, 107.0), (20, 138.0), (28, 160.0), (E_END, 250.0)], mode='lin')

MAP = {'Hips': 'Hips', 'Spine_01': 'Spine1', 'Spine_02': 'Spine2', 'Spine_03': 'Chest', 'Neck': 'Neck1',
       'Head': 'Head', 'Clavicle_L': 'LeftShoulder', 'Shoulder_L': 'LeftArm', 'Elbow_L': 'LeftForeArm',
       'Hand_L': 'LeftHand', 'Clavicle_R': 'RightShoulder', 'Shoulder_R': 'RightArm', 'Elbow_R': 'RightForeArm',
       'Hand_R': 'RightHand', 'Ankle_L': 'LeftFoot', 'Ankle_R': 'RightFoot'}
LEGS = {'L': ('LeftLeg', 'LeftShin', 'LeftFoot'), 'R': ('RightLeg', 'RightShin', 'RightFoot')}

arm = open_base()
arm.name = 'Inimigo'
rig = Rig(arm)
wp = Weapons()
objs = wp.attach(arm, sword=True, shield=False, tag='_Inimigo')
sw = wp.measure_sword([o for o in objs if o.name.startswith('Espada')])
kit = Kit(rig, sw, None)
set_character_color(arm, (.72, .30, .26, 1))
for o in objs:
    o.color = (.86, .80, .62, 1)
arm.matrix_world = A_CANON
ank = rig.h0['Ankle_L'].z
VS = stunned(ank)

# ------------------------------------------------------------------ leitura do mocap
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=str(MOCAP_FBX))
mobjs = [o for o in bpy.data.objects if o not in before]
marm = next(o for o in mobjs if o.type == 'ARMATURE')
mact = marm.animation_data.action
sc = bpy.context.scene
MW = marm.matrix_world
REST = {b.name: (MW.to_3x3() @ b.matrix_local.to_3x3()).normalized().to_quaternion() for b in marm.data.bones}
PTS = ['Hips'] + [n for s in LEGS.values() for n in s]


def sample(m):
    """Rotação no mundo relativa ao repouso (por osso do mocap) e posições, no quadro m (FBX começa em 1)."""
    m = min(max(m, 1.0), mact.frame_range[1])
    i = math.floor(m)
    sc.frame_set(i, subframe=m - i)
    pb = marm.pose.bones
    q = {b: ((MW @ pb[b].matrix).to_3x3().normalized().to_quaternion() @ REST[b].inverted()).normalized()
         for b in set(MAP.values())}
    p = {b: (MW @ pb[b].head).copy() for b in PTS}
    return q, p


def avg_sample(m, step):
    """Média gaussiana em 5 amostras (o GEM-X treme quadro a quadro)."""
    acc_q, acc_p, ws = {}, {}, 0.0
    for k in range(-2, 3):
        wk = math.exp(-(k * k) / 2.0)
        q, p = sample(m + k * step)
        for b, v in q.items():
            v = v.copy()
            if b in acc_q:
                if acc_q[b].dot(v) < 0:
                    v.negate()
                acc_q[b] = acc_q[b] + v * wk
            else:
                acc_q[b] = v * wk
        for b, v in p.items():
            acc_p[b] = acc_p.get(b, Vector()) + v * wk
        ws += wk
    return {b: v.normalized() for b, v in acc_q.items()}, {b: v / ws for b, v in acc_p.items()}


raw = {f: avg_sample(WARP(f), 0.9) for f in range(E_END + 1)}

# frente do personagem: média da frente do quadril no atordoado (160..250) vira -Y
fw = Vector()
for f in range(28, E_END + 1):
    v = raw[f][0]['Hips'] @ Vector((0, -1, 0))
    v.z = 0
    fw += v.normalized()
# giro só em Z: com frentes opostas, rotation_difference escolhe um eixo qualquer (virava o corpo em X)
Rh = Quaternion((0, 0, 1), math.atan2(-fw.x, -fw.y))
REST_HIPS_M = (MW @ marm.data.bones['Hips'].head_local).z
SCALE = rig.h0['Hips'].z / REST_HIPS_M
print('MOCAP escala %.3f, giro da frente %.0f°' % (SCALE, math.degrees(Rh.angle)))
H0 = raw[0][1]['Hips'].copy()


def conv(v):
    return Rh @ (v * SCALE)


# ------------------------------------------------------------------ poses
def pose_mocap(f):
    q, p = raw[f]
    D = {'Root': Quaternion()}
    for ours, theirs in MAP.items():
        D[ours] = (Rh @ q[theirs]).normalized()   # delta desde o repouso (frente -Y nos dois): só gira a frente
    # clavículas do GEM-X passam do limite na Unity: metade do caminho até o peito
    for s in 'LR':
        D['Clavicle_' + s] = D['Spine_03'].slerp(D['Clavicle_' + s], 0.5)
    hips = rig.h0['Hips'] + conv(p['Hips'] - H0)
    hips.z = p['Hips'].z * SCALE
    legs = {}
    for s, (hb, kb, ab) in LEGS.items():
        A = hips + conv(p[ab] - p['Hips'])
        K = hips + conv(p[kb] - p['Hips'])
        Hj = hips + conv(p[hb] - p['Hips'])
        legs[s] = (A, K - (Hj + A) * 0.5)
    return D, hips, legs


frames = [pose_mocap(f) for f in range(E_END + 1)]
# chão: o pé mais baixo encosta no chão (altura de repouso do tornozelo); suaviza a correção no tempo
low = [min(lg['L'][0].z, lg['R'][0].z) - ank for _, _, lg in frames]
low_s = []
for f in range(len(low)):
    acc = ws = 0.0
    for d in range(-3, 4):
        w = math.exp(-(d * d) / 4.0)
        acc += low[min(max(f + d, 0), len(low) - 1)] * w
        ws += w
    low_s.append(acc / ws)

# estalos do GEM-X (cabeça vira ~120° em um quadro): troca o quadro isolado pela média dos vizinhos
for it in range(3):
    for f in range(1, E_END):
        D = frames[f][0]
        for n in list(D):
            a, b, c = frames[f - 1][0][n], D[n], frames[f + 1][0][n]
            s1 = math.degrees(a.rotation_difference(b).angle)
            s2 = math.degrees(b.rotation_difference(c).angle)
            if min(s1, 360 - s1) > 30 and min(s2, 360 - s2) > 30:
                D[n] = a.slerp(c if a.dot(c) >= 0 else -c, 0.5)

# quadril: o GEM-X afunda demais no tropeço (parecia sentar); amortece abaixo de HIPS_MIN
HIPS_MIN = 0.70
hz = []
for f in range(E_END + 1):
    z = frames[f][1].z - low_s[f]
    if z < HIPS_MIN + 0.06:
        z = HIPS_MIN + 0.06 * math.exp((z - HIPS_MIN - 0.06) / 0.06)
    hz.append(z)
print('QUADRIL z', ' '.join('%.2f' % (frames[f][1].z - low_s[f]) for f in range(0, E_END + 1, 3)))

# pés: tornozelo no chão e parado no mocap = apoio -> trava na média do apoio, com 3 quadros de transição
ANK = {}
for s in 'LR':
    A = []
    for f in range(E_END + 1):
        a = frames[f][2][s][0] - Vector((0, 0, low_s[f]))
        a.z = max(a.z, ank)
        A.append(a)
    # o GEM-X arrasta os pés junto com o quadril no cambaleio: vira PASSOS (apoio travado, arco entre apoios)
    planted = [A[f].z < ank + 0.10 and (A[min(f + 1, E_END)].xy - A[max(f - 1, 0)].xy).length < 0.16
               for f in range(E_END + 1)]
    runs = []
    f = 0
    while f <= E_END:
        if not planted[f]:
            f += 1
            continue
        g = f
        while g + 1 <= E_END and planted[g + 1]:
            g += 1
        P = sum((A[k] for k in range(f, g + 1)), Vector()) / (g - f + 1)
        P.z = ank
        if runs and (P.xy - runs[-1][2].xy).length < 0.06 and f - runs[-1][1] <= 3:
            f0, _, P0 = runs.pop()      # dois apoios no mesmo lugar = um só
            P = (P0 + P) * 0.5
            P.z = ank
            f = f0
        if g - f >= 1 or f == 0:   # apoio de 1 quadro é ruído do GEM-X, não passo
            runs.append((f, g, P))
        f = g + 1
    out = list(A)
    for i, (f0, g0, P) in enumerate(runs):
        for k in range(f0, g0 + 1):
            out[k] = P.copy()
        if i + 1 < len(runs):
            f1, _, P1 = runs[i + 1]
            n = f1 - g0
            for k in range(g0 + 1, f1):
                t = smooth((k - g0) / n)
                lift = 0.07 * math.sin(math.pi * (k - g0) / n) * min(1.0, (P1 - P).length / 0.15)
                out[k] = P.lerp(P1, t) + Vector((0, 0, lift))
    print('PASSOS', s, ' '.join('%d-%d' % (a, b) for a, b, _ in runs))
    ANK[s] = out

Dvs, hvs, _ = kit.build(VS)


def final(f):
    D, hips, legs = frames[f]
    D = dict(D)
    hips = Vector((hips.x, hips.y, hz[f]))
    for s in 'LR':
        rig.solve_leg(D, hips, s, ANK[s][f], legs[s][1], D['Ankle_' + s])
    rig.fingers(D, 'R', 1.0)
    rig.fingers(D, 'L', 0.35)
    # emenda no atordoado: mesma pose relativa ao quadril, o deslocamento XY do mocap vira root motion
    t = smooth(min(max((f - E_BLEND0) / (E_END - E_BLEND0), 0.0), 1.0))
    if t > 0:
        off = Vector((hips.x - hvs.x, hips.y - hvs.y, 0)) * 1.0
        Dt = rig.full(D)
        Dv = rig.full(Dvs)
        D = {n: Dt[n].slerp(Dv[n] if Dt[n].dot(Dv[n]) >= 0 else -Dv[n], t) for n in Dt}
        hips = hips.lerp(hvs + off, t)
    return D, hips


arm.animation_data_create()
act = bpy.data.actions.new('Parried_01')
arm.animation_data.action = act
rig.prev_q = {}
prev, worst, slide = None, (0.0, '', 0), {'L': 0.0, 'R': 0.0}
prevA = {}
for f in range(E_END + 1):
    D, hips = final(f)
    Df, head = rig.apply(D, hips, frame=f)
    if prev is not None:
        for b in ('Hips', 'Spine_03', 'Head', 'Shoulder_R', 'Elbow_R', 'Hand_R', 'Shoulder_L', 'Elbow_L', 'Hand_L'):
            a = math.degrees(prev[b].rotation_difference(Df[b]).angle)
            a = min(a, 360 - a)
            if a > worst[0]:
                worst = (a, b, f)
    for s in 'LR':
        A = head['Ankle_' + s]
        if s in prevA and A.z < ank + 0.02 and prevA[s].z < ank + 0.02:
            slide[s] += (A.xy - prevA[s].xy).length
        prevA[s] = A.copy()
    prev = Df
act.use_fake_user = True
print('GIRO máx %.0f°/q (%s, q%d) | pé no chão deslizou L %.0f cm R %.0f cm'
      % (worst[0], worst[1], worst[2], slide['L'] * 100, slide['R'] * 100))

for o in mobjs:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.data.actions.remove(mact)
arm.animation_data.action = act

if DO_EXPORT:
    export_clip(arm, act, OUT_ENEMY / 'Parried_01.fbx', E_END)
arm.matrix_world = A_CANON

sc.frame_start, sc.frame_end = 0, E_END
bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / 'Parried_01.blend'))
if DO_RENDER:
    setup_render((420, 520))
    cl = camera('Cam_Lado', (4.5, -0.3, 1.1), (0, -0.3, 0.95), ortho=2.6)
    cf = camera('Cam_Frente34', (2.6, -3.8, 1.5), (0, -0.3, 0.95), ortho=2.6)
    render_grid(list(range(0, E_END + 1, 3)), [cf, cl], 10, RENDER_DIR / 'parried_mocap.png')
print('BUILD PARRIED OK', flush=True)
