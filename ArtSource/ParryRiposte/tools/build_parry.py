"""Gera Parry_01 e Parry_Land_01 (jogador, escudo médio) e Parried_01 (inimigo aparado).

Uso: blender.exe -b --factory-startup --python-exit-code 1 --python build_parry.py [-- --no-export] [-- --render]

Parry_01 / Parry_Land_01: camada "Upperbody Override" (máscara Upperbody); as pernas aqui só seguram a
  guarda para a conferência visual.
  Parry_01: janela lógica 0..0,22 s a partir do input -> escudo projetado de 0,13 a 0,33 s (quadros 4..10),
            pico/batida no quadro 6 (0,2 s).
  Parry_Land_01: começa quando o parry acerta; empurrão do escudo de baixo para cima e para frente, contato no quadro 5 (0,17 s),
            espada recolhida para a estocada até 0,4 s.
Parried_01: começa no MESMO instante (o acerto do parry dispara os dois). Arma arremessada para cima e
  para trás (arremesso nos quadros 4..6, pico no 9), passo curto para trás, cai na pose de atordoado de pr_stances.stunned
  (= quadro 0 do Riposted_01) e respira pesado até 2,8 s. EnableIsRipostable no quadro 15 (0,5 s).
  Root motion: XZ por root motion (recuo ~0,2 m); rotação e altura baked. Quadro 0 recentrado no centro de massa.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector, Matrix
from pr_lib import *
from pr_pose import Kit, KeyClip, shifted
from pr_lib import Track, MocapDeltas
from pr_stances import stunned, guard

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DO_EXPORT = '--no-export' not in ARGS
DO_RENDER = '--render' in ARGS
P_END, L_END, E_END = 26, 18, 84
F_RIPOSTABLE = 15
PAIR_DIST = 1.3   # distância típica de ataque do inimigo comum (alcance da espada) para o render do par
OUT_PLAYER = ROOT / 'Assets/Art/Animations/Player/Combat'
OUT_ENEMY = ROOT / 'Assets/Art/Animations/Humanoid/Enemy'

arm = open_base()
arm.name = 'Jogador'
arm_e = duplicate_character(arm, 'Inimigo', 'Inimigo')
rig, rig_e = Rig(arm), Rig(arm_e)
wp = Weapons()
objs = wp.attach(arm, sword=True, shield=True, tag='_Jogador')
objs_e = wp.attach(arm_e, sword=True, shield=False, tag='_Inimigo')
sw = wp.measure_sword([o for o in objs if o.name.startswith('Espada')])
sh = wp.measure_shield([o for o in objs if o.name.startswith('Escudo')], rig.h0['Hand_L'])
kit, kit_e = Kit(rig, sw, sh), Kit(rig_e, sw, None)
set_character_color(arm, (.26, .44, .78, 1))
set_character_color(arm_e, (.72, .30, .26, 1))
for o in objs + objs_e:
    o.color = (.86, .80, .62, 1)
arm.matrix_world = A_CANON
E_PLACE = Matrix.Translation((0, -PAIR_DIST, 0)) @ Matrix.Rotation(math.pi, 4, 'Z')
arm_e.matrix_world = E_PLACE @ A_CANON
ank = rig.h0['Ankle_L'].z
AS = guard(ank)
VS = stunned(ank)

# ============================================================== JOGADOR: Parry_01 / Parry_Land_01 (v5)
# Base de mocap: Kevin Iglesias HumanM@AttackShield01 (batida lateral de escudo, 23 q a 25 fps). Usamos só
# os DELTAS de rotação do tronco/cabeça/clavículas relativos ao quadro 1 (independem do repouso do rig),
# retimados e com amplitude reduzida, por cima da guarda. O braço do escudo segue um ARCO procedural ao
# redor do ombro esquerdo (ângulo/raio/altura com curvas suaves), com a face do escudo e o cotovelo
# atrasados (quebra sucessiva) e cotovelo sempre dobrado (alcance máx. 0,88).
MOCAP = ROOT / 'Assets/Addons/Kevin Iglesias/Human Animations/Animations/Male/Combat/Shield/HumanM@AttackShield01.fbx'
MAP = {'Hips': 'B-hips', 'Spine_01': 'B-spine', 'Spine_02': 'B-chest', 'Spine_03': 'B-chest',
       'Neck': 'B-neck', 'Head': 'B-head', 'Clavicle_L': 'B-chest', 'Clavicle_R': 'B-shoulder.R'}
mc = MocapDeltas(MOCAP, sorted(set(MAP.values())))
LR = 0.88


def chest_yaw(dq):
    f = dq @ Vector((0, -1, 0))
    return math.degrees(math.atan2(f.x, -f.y))


def arc_clip(warp, amp, arc, base, end):
    """warp: Track quadro->quadro do mocap; arc: Tracks th, r, h, nz; base: KeyClip da pose base."""
    th, r, h, nz = arc
    frames = []
    for f in range(end + 1):
        c = base.at(f)
        d = mc.delta(warp(f), amp(f))
        dd = mc.delta(warp(max(0, f - 2)), amp(f))           # tronco 2 q atrás -> contrapeso do braço direito
        c['addq'] = {b: d[MAP[b]] for b in MAP}
        # contrapeso: a espada recua quando o peito gira para a esquerda (atrasado)
        k = max(-1.0, min(1.0, chest_yaw(dd['B-chest']) / 40.0))
        # braço da espada: acompanha 60% do giro do peito (pivô no quadril) e recua em contrapeso
        q6 = Quaternion().slerp(d['B-chest'], 0.6)
        c['armR'] = dict(c['armR'])
        c['armR']['grip'] = c['hips'] + q6 @ (c['armR']['grip'] - c['hips']) + V(-0.03 * k, 0.12 * k, 0.03 * k)
        c['armR']['blade'] = q6 @ c['armR']['blade']
        c['armR']['edge'] = q6 @ c['armR']['edge']
        # centro do arco: ombro esquerdo da pose base + metade do deslocamento do mocap (sem trancos)
        cb = dict(c)
        cb['addq'] = {}
        Db, hb, _ = kit.build(cb)
        D, hips, _ = kit.build(c)
        Sb = rig.head_of(Db, hb, 'Shoulder_L')
        S = Sb + (rig.head_of(D, hips, 'Shoulder_L') - Sb) * 0.5
        t_pos, t_face, t_pole = th(f), th(f - 1.5), th(f - 0.8)    # face do escudo e cotovelo atrasados
        rad_p = Vector((math.sin(math.radians(t_pos)), -math.cos(math.radians(t_pos)), 0))
        rad_f = Vector((math.sin(math.radians(t_face)), -math.cos(math.radians(t_face)), 0))
        a = math.radians(t_pole + 50)
        center = S + rad_p * r(f) + V(0, 0, h(f))
        normal = rad_f + V(0, 0, nz(f))
        long = V(0, 0, 1) + rad_f * 0.25
        pole = Vector((math.sin(a), -math.cos(a) * 0.4 + 0.5, -0.6))
        c['armL'] = dict(grip=center, normal=normal, long=long, pole=pole, reach=LR)
        D, hips, out = kit.build(c)
        frames.append((D, hips, out))
    return frames


def T(keys):
    return Track(keys)


# --- Parry_01 (whiff): arco médio, pico ~q6 (0,2 s), volta à guarda
p_frames = arc_clip(
    warp=T([(0, 1), (3, 4.5), (6, 10), (9, 12.5), (14, 16.5), (26, 23)]),
    amp=T([(0, 0.28), (3, 0.30), (6, 0.42), (26, 0.42)]),
    arc=(T([(0, 6), (3, -24), (6, 66), (9, 84), (13, 76), (19, 38), (26, 6)]),
         T([(0, .27), (3, .32), (6, .42), (9, .43), (13, .41), (19, .33), (26, .27)]),
         T([(0, -.31), (3, -.22), (6, -.11), (9, -.06), (13, -.10), (19, -.23), (26, -.31)]),
         T([(0, .10), (3, .05), (6, .18), (9, .24), (13, .18), (19, .12), (26, .10)])),
    base=KeyClip([(0, AS), (P_END, AS)]), end=P_END)

# --- Parry_Land_01 (acerto): mesmo arco, mais amplo e violento, sobe no fim; pronto para estocar ~q12
l_frames = arc_clip(
    warp=T([(0, 6), (2, 7.2), (5, 10.5), (7, 12.5), (12, 17.5), (18, 21)]),
    amp=T([(0, 0.45), (2, 0.45), (5, 0.55), (18, 0.50)]),
    arc=(T([(0, 15), (2, -12), (5, 84), (8, 102), (11, 84), (14, 44), (18, 22)]),
         T([(0, .34), (2, .33), (5, .45), (8, .44), (11, .41), (14, .33), (18, .30)]),
         T([(0, -.20), (2, -.20), (5, -.01), (8, .08), (11, -.04), (14, -.20), (18, -.27)]),
         T([(0, .12), (2, .06), (5, .30), (8, .40), (11, .28), (14, .15), (18, .11)])),
    base=KeyClip([
        (0, AS),
        (5, dict(armR=dict(grip=V(-0.29, 0.14, 0.98), blade=V(0.03, -0.97, 0.10), edge=V(-1, 0, 0), pole=V(-0.4, 1, 0.1)))),
        (12, dict(hips=V(0, -0.06, 0.82), pel=(0, 10, 0), spine=(0, 14, 0), neck=(0, -10, 0),
                  armR=dict(grip=V(-0.31, 0.16, 1.00), blade=V(-0.02, -0.98, 0.12)))),
        (L_END, dict(hips=V(0, -0.05, 0.825), pel=(0, 9, 0), spine=(0, 12, 0), neck=(0, -9, 0))),
    ]), end=L_END)
mc.remove()

# -------------------------------------------------------------------------- Parried_01
e_keys = [
    # fim do golpe do inimigo, aparado no escudo: braço da espada estendido à frente
    (0, dict(VS, hips=V(0, -0.20, 0.82), pel=(14, 10, 0), spine=(10, 12, 0), neck=(-10, -4, 0), clavL=(0, 2), clavR=(2, 10),
             armR=dict(grip=V(-0.16, -0.60, 1.18), blade=V(0.12, -0.95, 0.20), edge=V(0, 0, 1), pole=V(-0.6, 0.3, -0.6)),
             armL=dict(wrist=V(0.26, -0.18, 0.95), aim=V(0, -0.5, -1), back=V(1, 0, 0), pole=V(0.5, 1, 0)),
             footL=dict(pos=V(0.15, -0.32, ank), yaw=10), footR=dict(pos=V(-0.16, -0.06, ank), yaw=-14), gripL=0.5)),
    # arremesso: o escudo joga a arma PARA O LADO DIREITO do inimigo e para cima; tronco gira e arqueia
    # segura o golpe no escudo até o contato do empurrão (Parry_Land_01 encosta no q5)
    (4, dict(hips=V(0, -0.19, 0.82), spine=(8, 12, 0))),
    (6, dict(pel=(-6, 0, -2), spine=(-10, -6, -6), neck=(6, -14, 0), hips=V(0, -0.17, 0.83),
             armR=dict(grip=V(-0.44, -0.30, 1.42), blade=V(-0.75, -0.25, 0.60), edge=V(0, 0, 1), pole=V(-0.6, 0.4, -0.5))), 'snap'),
    (9, dict(pel=(-14, -10, -6), spine=(-16, -18, -8), neck=(10, -22, 0), hips=V(0, -0.10, 0.85), clavR=(12, -6), clavL=(6, 0),
             armR=dict(grip=V(-0.55, -0.02, 1.52), blade=V(-0.70, 0.30, 0.65), edge=V(0, 0, 1), pole=V(-0.5, 0.6, -0.4)),
             armL=dict(wrist=V(0.46, -0.06, 1.16), aim=V(0.8, 0, 0.3), back=V(0, 0.3, 1), pole=V(0.3, 1, -0.2)),
             footR=dict(pos=V(-0.17, 0.00, ank + 0.08), pitch=-8)), 'out'),
    # passo cambaleante para trás (direito, depois esquerdo)
    (11, dict(hips=V(0, -0.03, 0.83), pel=(-4, -10, -2), spine=(-4, -18, 0), footR=dict(pos=V(-0.16, 0.10, ank), pitch=0))),
    (14, dict(armR=dict(grip=V(-0.46, 0.02, 1.34), blade=V(-0.60, 0.20, 0.70)), pel=(-6, -6, -2), spine=(-8, -10, -2),
              footL=dict(pos=V(0.15, -0.18, ank + 0.07), pitch=-6), hips=V(0, 0.0, 0.82))),
    (17, dict(footL=dict(pos=V(0.15, -0.05, ank), pitch=0), pel=(-2, 2, 0), spine=(-2, 0, 0), neck=(0, -10, 0),
              hips=V(0, 0.03, 0.81))),
    # desaba na guarda aberta, curvado (passa um pouco do ponto e assenta)
    (24, dict(hips=V(0, 0.06, 0.78), pel=(0, 18, 0), spine=(0, 30, 2), neck=(0, -4, 0), clavL=(-2, 5), clavR=(-2, 5),
              armR=VS['armR'], armL=VS['armL'], gripL=0.35), 'out'),
    (30, VS),
]
# respiração pesada: ombros e tronco sobem e descem (~0,8 s por ciclo), sempre perto da pose de atordoado
f, up = 30, True
while f + 12 <= E_END:
    f += 12
    k = dict(VS)
    if up:
        k.update(hips=V(0, 0.05, 0.805), spine=(0, 21, 0), neck=(0, -12, 0), clavL=(2, 4), clavR=(2, 4))
    e_keys.append((f, k))
    up = not up
if e_keys[-1][0] < E_END:
    e_keys.append((E_END, VS))


def bake(arm_, rig_, kit_, clip, end, name, shift=None):
    arm_.animation_data_create()
    act = bpy.data.actions.new(name)
    arm_.animation_data.action = act
    rig_.prev_q = {}
    for fr in range(end + 1):
        c = clip.at(fr)
        if shift is not None:
            c = shifted(c, shift)
        D, hips, out = kit_.build(c)
        rig_.apply(D, hips, frame=fr)
    act.use_fake_user = True
    return act


def bake_frames(frames, name):
    arm.animation_data_create()
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    rig.prev_q = {}
    prev, prev_v, vmax, jmax = None, {}, {}, {}
    watch = ('Hips', 'Spine_03', 'Head', 'Clavicle_L', 'Shoulder_L', 'Elbow_L', 'Hand_L', 'Shoulder_R', 'Hand_R')
    for fr, (D, hips, out) in enumerate(frames):
        Df = rig.full(D)
        rig.apply(D, hips, frame=fr)
        if prev is not None:
            for b in watch:
                v = math.degrees(prev[b].rotation_difference(Df[b]).angle)
                v = min(v, 360 - v)
                vmax[b] = max(vmax.get(b, 0), v)
                if b in prev_v:
                    jmax[b] = max(jmax.get(b, 0), abs(v - prev_v[b]))
                prev_v[b] = v
        prev = Df
    print('VELOCIDADE', name, ' | '.join('%s máx %.1f°/q salto %.1f' % (b, vmax[b], jmax.get(b, 0)) for b in watch))
    act.use_fake_user = True
    return act


act_p = bake_frames(p_frames, 'Parry_01')
act_l = bake_frames(l_frames, 'Parry_Land_01')
TRAJ = {'Parry_01': [o['shield_center'] for _, _, o in p_frames], 'Parry_Land_01': [o['shield_center'] for _, _, o in l_frames]}
clip_e = KeyClip(e_keys)
D0, h0, _ = kit_e.build(clip_e.at(0))
com0 = center_of_mass(rig_e.heads(D0, h0)[1])
SHIFT_E = Vector((-com0.x, -com0.y, 0))
Dn, hn, _ = kit_e.build(shifted(clip_e.at(E_END), SHIFT_E))
comN = center_of_mass(rig_e.heads(Dn, hn)[1])
print('PARRIED recentrado por', tuple(round(x, 3) for x in SHIFT_E), '| recuo do centro de massa até o fim:',
      tuple(round(x, 3) for x in (comN - Vector((0, 0, comN.z)))))
act_e = bake(arm_e, rig_e, kit_e, clip_e, E_END, 'Parried_01', SHIFT_E)

if DO_EXPORT:
    export_clip(arm, act_p, OUT_PLAYER / 'Parry_01.fbx', P_END)
    export_clip(arm, act_l, OUT_PLAYER / 'Parry_Land_01.fbx', L_END)
    export_clip(arm_e, act_e, OUT_ENEMY / 'Parried_01.fbx', E_END)
arm_e.matrix_world = E_PLACE @ A_CANON

sc = bpy.context.scene
sc.frame_start, sc.frame_end = 0, E_END
setup_render((420, 520))
cf = camera('Cam_Frente', (1.2, -4.5, 1.3), (0.1, 0, 1.0), ortho=2.4)
c34 = camera('Cam_34', (3.4, -3.2, 2.0), (0.1, 0, 1.0), ortho=2.4)
cpl = camera('Cam_Par_Lado', (5.5, -0.65, 1.1), (0, -0.65, 1.0), ortho=3.4)
cp34 = camera('Cam_Par_34', (3.6, -3.4, 2.2), (0, -0.65, 1.0), ortho=3.4)
cel = camera('Cam_Inimigo', (3.0, -4.8, 1.4), (0, -1.3, 1.0), ortho=2.6)
arm.animation_data.action = act_l
arm_e.animation_data.action = act_e
sc.camera = cp34
bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / 'Parry_01.blend'))

if DO_RENDER:
    def show(objects, flag):
        for o in objects:
            o.hide_render = not flag
    player_objs = [arm] + list(arm.children)
    enemy_objs = [arm_e] + list(arm_e.children)
    # par: Parry_Land_01 + Parried_01 começando juntos
    render_strip([0, 2, 4, 5, 7, 9, 12, 30], [cpl, cp34], RENDER_DIR / 'par_parry_land_parried.png')
    # inimigo sozinho
    show(player_objs, False)
    render_strip([0, 4, 6, 9, 11, 14, 17, 24, 30, 84], [cel], RENDER_DIR / 'parried.png')
    show(player_objs, True)
    show(enemy_objs, False)
    arm.animation_data.action = act_p
    cfq = camera('Cam_Frente34', (2.0, -3.6, 1.6), (0.2, -0.2, 1.1), ortho=2.0)
    ctop = camera('Cam_Topo', (0.2, -0.25, 6.0), (0.2, -0.25, 0.0), ortho=1.9)
    for name, act, end in (('Parry_01', act_p, P_END), ('Parry_Land_01', act_l, L_END)):
        arm.animation_data.action = act
        # folha de contato: TODOS os quadros, frente-3/4 e de cima
        render_grid(list(range(end + 1)), [cfq, ctop], 10, RENDER_DIR / ('folha_%s.png' % name.lower()))
        # trajetória do escudo: um ponto por quadro (azul -> amarelo) vista de cima e de frente-3/4
        dots = []
        pts = TRAJ[name]
        for i, ptn in enumerate(pts):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=ptn, segments=12, ring_count=6)
            o = bpy.context.object
            t = i / max(1, len(pts) - 1)
            o.color = (0.2 + 0.8 * t, 0.5 + 0.4 * t, 1.0 - 0.9 * t, 1)
            dots.append(o)
        peak = 6 if name == 'Parry_01' else 5
        render_strip([peak], [ctop, cfq], RENDER_DIR / ('trajetoria_%s.png' % name.lower()))
        for o in dots:
            bpy.data.objects.remove(o, do_unlink=True)
        sp = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
        print('ESPACAMENTO', name, ' '.join('%.3f' % x for x in sp))
    arm.animation_data.action = act_p
    render_strip([0, 3, 5, 6, 8, 11, 17, 26], [cf, c34], RENDER_DIR / 'parry.png')
    arm.animation_data.action = act_l
    render_strip([0, 2, 4, 5, 7, 10, 12, 18], [cf, c34], RENDER_DIR / 'parry_land.png')
print('BUILD PARRY OK', flush=True)
