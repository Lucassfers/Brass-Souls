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
    # arma jogada para CIMA e um pouco à frente (por cima da cabeça), não para trás: de trás até a espada pendurada
    # a mão tinha de rolar 218° em volta do antebraço (estalo de 150° no cotovelo, Forearm Twist invertendo)
    # fim do golpe do inimigo, aparado no escudo: braço da espada estendido à frente, peso na frente
    (0, dict(VS, hips=V(0, -0.20, 0.82), pel=(14, 10, 0), spine=(10, 12, 0), neck=(-10, -4, 0), clavL=(0, 2), clavR=(2, 10),
             armR=dict(grip=V(-0.16, -0.60, 1.18), blade=V(0.12, -0.95, 0.20), edge=V(0, 0, 1), pole=V(-0.6, 0.3, -0.6)),
             armL=dict(wrist=V(0.26, -0.18, 0.95), aim=V(0, -0.5, -1), back=V(1, 0, 0), pole=V(0.5, 1, 0)),
             footL=dict(pos=V(0.15, -0.32, ank), yaw=10), footR=dict(pos=V(-0.16, -0.06, ank), yaw=-14), gripL=0.5)),
    # o golpe trava no escudo até o empurrão do Parry_Land_01 (contato no q5): o corpo comprime um pouco
    (4, dict(hips=V(0, -0.19, 0.81), spine=(8, 14, 0), armR=dict(grip=V(-0.18, -0.56, 1.16)))),
    # mão arremessada a ~0,5 m do ombro: esticado no limite o antebraço não tinha torção definida e girava 149° no q14
    # TRANCO (q5->8, 'out': o grosso no 1º quadro, sem estalar o punho): a arma é jogada para cima e para fora da direita; o peito abre e arqueia forte,
    # a cabeça chicoteia para trás, os joelhos cedem; a mão livre é jogada para fora e para cima (cotovelo dobrado)
    (8, dict(hips=V(0.02, -0.08, 0.80), pel=(-14, -14, -5), spine=(-20, -30, -8), neck=(10, -30, 0), clavR=(18, -10), clavL=(14, -4),
             armR=dict(grip=V(-0.42, -0.06, 1.38), blade=V(-0.30, -0.45, 0.85), edge=V(0, -1, 0), pole=V(-0.5, 0.6, -0.4)),
             armL=dict(wrist=V(0.50, 0.02, 1.12), aim=V(0.7, 0.3, 0.6), back=V(0.1, 0.6, 0.8), pole=V(0.5, 0.8, -0.4)),
             footL=dict(pos=V(0.15, -0.32, ank), yaw=10, pitch=6),
             gripL=0.15), 'out'),
    # pico do arco, desequilibrado: peso no calcanhar de trás, pé direito sai do chão, quadril tomba para a esquerda
    (11, dict(hips=V(0.05, -0.02, 0.81), pel=(-16, -18, -8), spine=(-22, -32, -10), neck=(14, -32, 4),
              armR=dict(grip=V(-0.45, 0.0, 1.38), blade=V(-0.35, -0.40, 0.85)),
              armL=dict(wrist=V(0.54, 0.08, 1.18)),
              footR=dict(pos=V(-0.18, 0.12, ank + 0.12), pitch=-14)), 'out'),
    # 1º passo para trás (direito, largo) e o peso desaba sobre ele; a arma cai pelo lado, o tronco volta
    (13, dict(hips=V(-0.03, 0.10, 0.76), pel=(-8, -4, 6), spine=(-8, -6, 6), neck=(4, -16, -4),
              armR=dict(grip=V(-0.44, 0.04, 1.12), blade=V(-0.60, -0.60, 0.20), edge=V(-1, 0, 0), pole=V(-0.5, 0.7, -0.3)),
              armL=dict(wrist=V(0.44, 0.02, 0.96), aim=V(0.5, 0.1, -0.6)),
              footR=dict(pos=V(-0.19, 0.30, ank), pitch=0),
              footL=dict(pos=V(0.15, -0.24, ank + 0.06), pitch=-10))),
    # 2º passo (esquerdo arrastado), peso volta para a esquerda e o tronco dobra para a frente
    (16, dict(hips=V(0.03, 0.14, 0.76), pel=(-2, 12, -2), spine=(-2, 18, -3), neck=(0, -6, 2),
              armR=dict(grip=V(-0.36, -0.02, 0.90), blade=V(-0.30, -0.30, -0.90), edge=V(-1, 0, 0), pole=V(-0.4, 1, 0)),
              armL=dict(wrist=V(0.30, -0.06, 0.80), aim=V(0.1, -0.2, -1), back=V(1, 0, 0.1), pole=V(0.4, 1, 0)),
              footL=dict(pos=V(0.15, 0.02, ank), pitch=0)), 'in'),
    # desaba e passa do ponto (joelhos cedem, cabeça pende), braços largados
    (20, dict(hips=V(0, 0.07, 0.75), pel=(0, 20, 0), spine=(0, 32, 2), neck=(0, -2, 0), clavL=(-4, 6), clavR=(-4, 6),
              armR=dict(grip=V(-0.27, -0.14, 0.68), blade=V(-0.15, -0.70, -0.70)),
              armL=dict(wrist=V(0.25, -0.12, 0.74)), gripL=0.35), 'out'),
    (27, dict(hips=V(0, 0.055, 0.81), spine=(0, 22, 0), neck=(0, -11, 0))),
    (32, VS),
]
# passos largos que TERMINAM nos pés da pose de atordoado (fixa: = q0 do Riposted_01): o começo do clipe vem
# 12 cm à frente (o centro de massa do q0 é recentrado; vira só mais recuo por root motion) e o pé direito
# pousa no q13 / o esquerdo no q16 exatamente onde o atordoado os quer, sem escorregar depois
_AVANCO = {0: -0.12, 4: -0.12, 8: -0.12, 11: -0.12, 13: -0.12, 16: -0.10}
for _i, _k in enumerate(e_keys):
    _dy = _AVANCO.get(_k[0])
    if _dy is None:
        continue
    _d = dict(_k[1])
    for _n, _sub in (('hips', None), ('armR', 'grip'), ('armL', 'wrist'), ('footL', 'pos'), ('footR', 'pos')):
        if _n not in _d:
            continue
        if _sub is None:
            _d[_n] = _d[_n] + V(0, _dy, 0)
        elif _sub in _d[_n]:
            _d[_n] = dict(_d[_n], **{_sub: _d[_n][_sub] + V(0, _dy, 0)})
    if _k[0] == 13:
        _d['footR'] = dict(_d['footR'], pos=VS['footR']['pos'].copy(), yaw=VS['footR']['yaw'])
        _d['footL'] = dict(_d['footL'], pos=V(0.15, -0.26, ank + 0.07))
    if _k[0] == 16:
        _d['footL'] = dict(_d['footL'], pos=VS['footL']['pos'].copy(), yaw=VS['footL']['yaw'])
    e_keys[_i] = (_k[0], _d) + tuple(_k[2:])

# respiração pesada: ombros e tronco sobem e descem (~0,8 s por ciclo), sempre perto da pose de atordoado
f, up = 32, True
while f + 12 <= E_END:
    f += 12
    k = dict(VS)
    if up:
        k.update(hips=V(0, 0.05, 0.805), spine=(0, 21, 0), neck=(0, -12, 0), clavL=(2, 4), clavR=(2, 4))
    e_keys.append((f, k))
    up = not up
if e_keys[-1][0] < E_END:
    e_keys.append((E_END, VS))


def _torcao(kit_, rig_, c, side):
    """Torção (graus, com sinal) que o antebraço precisaria para chegar na orientação da mão pedida."""
    D, hips, _ = kit_.build(c)
    h0 = rig_.h0
    S, E_, W_ = (rig_.head_of(D, hips, b + side) for b in ('Shoulder_', 'Elbow_', 'Hand_'))
    v0 = (h0['Hand_' + side] - h0['Elbow_' + side]).normalized()
    u1, v1 = (E_ - S).normalized(), (W_ - E_).normalized()
    n1 = u1.cross(v1)
    if n1.length < 1e-5:
        return 0.0
    Dlo = frame_rot(v0, v0.cross(FWD).normalized(), v1, n1.normalized())
    _, tw = swing_twist(Dlo.inverted() @ D['Hand_' + side], v0)
    sg = 1 if Vector((tw.x, tw.y, tw.z)).dot(v0) * (1 if tw.w >= 0 else -1) >= 0 else -1
    return sg * math.degrees(2 * math.acos(max(-1.0, min(1.0, abs(tw.w)))))


TORCAO_LIM = 100.0


def _antebraco(kit_, rig_, c, side):
    D, hips, _ = kit_.build(c)
    return (rig_.head_of(D, hips, 'Hand_' + side) - rig_.head_of(D, hips, 'Elbow_' + side)).normalized()


def _gira_mao(c, side, axis, graus):
    """Gira a orientação pedida da mão em torno do antebraço (pronação/supinação)."""
    q = Quaternion(axis, math.radians(graus))
    c = dict(c)
    if side == 'R':
        a = c['armR']
        c['armR'] = dict(a, blade=q @ a['blade'], edge=q @ a['edge'])
    else:
        a = c['armL']
        c['armL'] = dict(a, aim=q @ a['aim'], back=q @ a['back'])
    return c


def plano_torcao(kit_, rig_, poses):
    """Correção (graus por quadro e lado) da torção do antebraço. As chaves faziam a mão rolar +218° em volta do
    antebraço entre o arremesso e o atordoado: passando de 180° o antebraço estalava (150°/q no q14) e na Unity
    o músculo Forearm Twist inverteria. Desembrulha a torção no tempo, tira 360° (= mesma pose) aos poucos onde
    ela passa do limite, para a mão rolar pelo outro lado, o físico; e suaviza os saltos que sobram."""
    plano = {}
    for side in 'RL':
        u, prev = [], None
        for c in poses:
            t = _torcao(kit_, rig_, c, side)
            if prev is not None:
                t += 360.0 * round((prev - t) / 360.0)
            u.append(t)
            prev = t
        n = len(u)
        k = round(u[-1] / 360.0)   # voltas a mais que o caminho das chaves deu até o fim
        if k:
            # do fim do contato (q4) até a torção das chaves voltar ao limite: caminho direto e suave entre as
            # duas pontas, ignorando o meio (que é justamente o rolamento que dá a volta errada)
            fa = 4
            fb = min(n - 1, max(f for f in range(n) if abs(u[f] - 360.0 * k) > TORCAO_LIM) + 3)
            ua, ub = u[fa], u[fb] - 360.0 * k
            u = [u[f] if f <= fa else (u[f] - 360.0 * k if f >= fb else ua + (ub - ua) * smooth((f - fa) / (fb - fa)))
                 for f in range(n)]
        # suaviza (gaussiana, sigma 1,5 q) sem mexer nas pontas: q0 emenda com o golpe, o fim com o Riposted_01
        d = []
        for f in range(n):
            acc = ws = 0.0
            for o in range(-4, 5):
                g = min(max(f + o, 0), n - 1)
                w = math.exp(-(o * o) / (2 * 1.5 ** 2))
                acc += u[g] * w
                ws += w
            ramp = smooth(min(1.0, f / 4.0)) * smooth(min(1.0, (n - 1 - f) / 8.0))
            d.append(u[f] + (acc / ws - u[f]) * ramp)
        bruto = []
        prev = None
        for c in poses:
            t = _torcao(kit_, rig_, c, side)
            if prev is not None:
                t += 360.0 * round((prev - t) / 360.0)
            bruto.append(t)
            prev = t
        plano[side] = [d[f] - bruto[f] for f in range(n)]
    return plano


def bake(arm_, rig_, kit_, clip, end, name, shift=None):
    arm_.animation_data_create()
    act = bpy.data.actions.new(name)
    arm_.animation_data.action = act
    rig_.prev_q = {}
    poses = [shifted(clip.at(fr), shift) if shift is not None else clip.at(fr) for fr in range(end + 1)]
    plano = plano_torcao(kit_, rig_, poses)
    print('TORCAO correção R máx %.0f° L máx %.0f°' % (max(map(abs, plano['R'])), max(map(abs, plano['L']))))
    for fr in range(end + 1):
        c = clip.at(fr)
        if shift is not None:
            c = shifted(c, shift)
        for side in 'RL':
            if abs(plano[side][fr]) > 0.05:
                c = _gira_mao(c, side, _antebraco(kit_, rig_, c, side), plano[side][fr])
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


class Solto:
    """Tira a rigidez do Parried_01: cada parte chega na chave num tempo (cabeça e braços atrasam o tronco),
    os braços largados balançam como pêndulo ao desabar e o atordoado oscila em vez de ficar parado."""
    ATRASO = {'neck': 1.5, 'armR': 1.0, 'armL': 2.5, 'clavL': 1.0, 'clavR': 0.7, 'gripL': 2.0}

    def __init__(self, base):
        self.base = base

    def at(self, f):
        c = self.base.at(f)
        for k, d in self.ATRASO.items():
            if k in c and f > 4:  # 0..4 intacto: emenda com o golpe do inimigo
                c[k] = self.base.at(f - d * min(1.0, (f - 4) / 2.0))[k]
        # pêndulo dos braços depois que desaba (q18+), amortecido; o esquerdo atrasado meio ciclo
        if f > 18:
            t = f - 18
            amp = math.exp(-t / 10.0)
            sw = amp * math.sin(t * 2 * math.pi / 16.0)
            c['armR'] = dict(c['armR'], grip=c['armR']['grip'] + V(0.015 * sw, -0.05 * sw, 0.01 * abs(sw)))
            sl = amp * math.sin((t - 4) * 2 * math.pi / 16.0)
            c['armL'] = dict(c['armL'], wrist=c['armL']['wrist'] + V(0.01 * sl, -0.045 * sl, 0.01 * abs(sl)))
        # atordoado: balança de lado e a cabeça pende atrasada (ciclo ~2,2 s); some no fim para emendar
        if f > 26:
            env = smooth(min(1.0, (f - 26) / 10.0)) * smooth(min(1.0, (E_END - f) / 10.0))
            ph = (f - 26) * 2 * math.pi / 66.0
            c['hips'] = c['hips'] + V(0.022 * math.sin(ph) * env, 0, 0)
            p, s_, n = c['pel'], c['spine'], c['neck']
            c['pel'] = (p[0], p[1], p[2] + 3.0 * math.sin(ph) * env)
            c['spine'] = (s_[0] + 3.0 * math.sin(ph - 0.5) * env, s_[1], s_[2] - 4.0 * math.sin(ph - 0.4) * env)
            c['neck'] = (n[0] + 5.0 * math.sin(ph - 1.0) * env, n[1] + 3.0 * math.sin(2 * ph) * env, n[2] - 6.0 * math.sin(ph - 1.1) * env)
        return c


clip_e = Solto(KeyClip(e_keys))
D0, h0, _ = kit_e.build(clip_e.at(0))
com0 = center_of_mass(rig_e.heads(D0, h0)[1])
SHIFT_E = Vector((-com0.x, -com0.y, 0))
Dn, hn, _ = kit_e.build(shifted(clip_e.at(E_END), SHIFT_E))
comN = center_of_mass(rig_e.heads(Dn, hn)[1])
print('PARRIED recentrado por', tuple(round(x, 3) for x in SHIFT_E), '| recuo do centro de massa até o fim:',
      tuple(round(x, 3) for x in (comN - Vector((0, 0, comN.z)))))
act_e = bake(arm_e, rig_e, kit_e, clip_e, E_END, 'Parried_01', SHIFT_E)

# Parried_01 agora sai de build_parried_mocap.py (mocap do Elden Ring); este só gera o .blend de comparação.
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
