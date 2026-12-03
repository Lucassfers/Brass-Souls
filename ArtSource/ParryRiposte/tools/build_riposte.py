"""Gera Riposte_01 (jogador), Riposted_01 e Get_Up_01 (inimigo) autorados JUNTOS.

Uso: blender.exe -b --factory-startup --python-exit-code 1 --python build_riposte.py [-- --no-export] [-- --render]

Encaixe (mesmo do jogo): o atacante fica no ponto local (DX, 0, DZ) da vítima (Unity), girado para
encará-la (LookRotation(-victim.forward)). Ver WorldUtilityManager.GetRipostingPositionBasedOnWeaponClass.
Root motion:
  Riposte_01  -> tudo "bake into pose" (Original): o corpo fica exatamente como autorado.
  Riposted_01 -> rotação e altura baked; XZ por root motion (centro de massa travado nos 0,5 s de
                 posicionamento forçado, para o atacante preso à vítima não escorregar).
  Get_Up_01   -> idem; começa na pose final do Riposted (recentrada no centro de massa).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector, Matrix, Quaternion
from pr_lib import *
from pr_pose import Kit, KeyClip, ground_ankle, heel_up_ankle, shifted, _flatten, _unflatten
from pr_stances import stunned, guard

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DO_EXPORT = '--no-export' not in ARGS
DO_RENDER = '--render' in ARGS or '--only-render' in ARGS

# ------------------------------------------------------------------ encaixe / tempos
DX, DZ = 0.1, 1.1            # posição do atacante no espaço local da vítima (Unity)
F_IMPACT = 12                # quadro em que a ponta toca o peito (vítima reage aqui)
F_DEEP = 18                  # lâmina no fundo
F_CHAMBER = 8                # fim do preparo (lâmina recolhida, apontada)
APPROACH = 0.24              # distância da ponta até o peito no fim do preparo
F_PULL0, F_OUT = 28, 32      # começa a puxar / ponta sai do peito
F_BASH = 35                  # escudo encontra a vítima
DEPTH = 0.44                 # quanto a ponta entra além do ponto de entrada
A_END = 60                   # Riposte_01: 0..60 (2,0 s)
V_END = 66                   # Riposted_01: 0..66 (2,2 s)
G_END = 72                   # Get_Up_01: 0..72 (2,4 s)
COM_LOCK_END = 15            # 0,5 s de ForceMoveEnemyCharacterToRipostePosition

OUT_PLAYER = ROOT / 'Assets/Art/Animations/Player/Combat'
OUT_ENEMY = ROOT / 'Assets/Art/Animations/Humanoid/Enemy'


def v2a_p(q):
    return Vector((-(q.x + DX), -(q.y + DZ), q.z))


def v2a_d(d):
    return Vector((-d.x, -d.y, d.z))


# ------------------------------------------------------------------------------ cena
arm_a = open_base()
arm_a.name = 'Jogador'
arm_v = duplicate_character(arm_a, 'Vitima', 'Vitima')
rig_a, rig_v = Rig(arm_a), Rig(arm_v)
wp = Weapons()
objs_a = wp.attach(arm_a, sword=True, shield=True, tag='_Jogador')
objs_v = wp.attach(arm_v, sword=True, shield=False, tag='_Vitima')
sw = wp.measure_sword([o for o in objs_a if o.name.startswith('Espada')])
sh = wp.measure_shield([o for o in objs_a if o.name.startswith('Escudo')], rig_a.h0['Hand_L'])
kit_a, kit_v = Kit(rig_a, sw, sh), Kit(rig_v, sw, None)
set_character_color(arm_a, (.26, .44, .78, 1))
set_character_color(arm_v, (.72, .30, .26, 1))
for o in objs_a + objs_v:
    o.color = (.86, .80, .62, 1)
arm_v.matrix_world = A_CANON
arm_a.matrix_world = Matrix.Translation((-DX, -DZ, 0)) @ Matrix.Rotation(math.pi, 4, 'Z') @ A_CANON

# ponto de entrada: frente da malha do tronco da vítima, na altura do esterno baixo
ENTRY_Z = 1.20
torso = [o for o in arm_v.children if o.type == 'MESH' and 'Torso' in o.name]
cand = [A_CANON @ v.co for o in torso for v in o.data.vertices]
cand = [p for p in cand if abs(p.x) < 0.06 and abs(p.z - ENTRY_Z) < 0.05]
ENTRY_REST = Vector((0.0, min(p.y for p in cand) - 0.005, ENTRY_Z))
print('ENTRY_REST', tuple(round(x, 3) for x in ENTRY_REST))

ank = rig_v.h0['Ankle_L'].z
UPV = Vector((0, 0, 1))

# ------------------------------------------------------------------------- VÍTIMA
VS = stunned(ank)  # atordoado (fim do Parried_01)

v_keys = [
    (0, VS),
    (6, dict(hips=V(0, 0.05, 0.79), spine=(0, 26, 2), neck=(3, -8, 0))),
    (F_IMPACT, dict(hips=V(0, 0.05, 0.80), spine=(0, 24, 0), neck=(0, -10, 0))),
    # tranco: a lâmina entra, o tronco ergue de uma vez, cabeça vai para trás
    (F_IMPACT + 2, dict(hips=V(0, 0.03, 0.83), pel=(0, 6, 0), spine=(0, 2, -3), neck=(0, -28, 0),
                        clavL=(8, 0), clavR=(8, 0),
                        armR=dict(grip=V(-0.42, -0.06, 0.86), blade=V(-0.45, -0.55, -0.70), pole=V(-0.5, 1, 0.2)),
                        armL=dict(wrist=V(0.24, -0.26, 1.02), aim=V(-0.3, -0.7, 0.4), back=V(0.4, -0.3, 0.8), pole=V(0.8, 0.6, -0.3)),
                        gripL=0.1), 'snap'),
    # curva-se sobre a lâmina e agarra a espada do atacante
    (F_IMPACT + 8, dict(hips=V(0, 0.10, 0.77), pel=(0, 12, 0), spine=(0, 22, 4), neck=(-4, 24, 0),
                        clavL=(2, 8), clavR=(-2, 6),
                        armR=dict(grip=V(-0.30, -0.04, 0.74), blade=V(-0.25, -0.75, -0.55), pole=V(-0.4, 1, 0)),
                        armL=dict(wrist=V(0.10, -0.37, 1.02), aim=V(-0.35, -0.85, 0.1), back=V(0.1, -0.2, 1), pole=V(0.7, 0.4, -0.6)),
                        gripL=0.75), 'out'),
    (F_PULL0, dict(hips=V(0, 0.11, 0.745), pel=(0, 14, 0), spine=(0, 26, 4), neck=(-4, 28, 0),
                   armR=dict(grip=V(-0.30, -0.03, 0.72)))),
    (F_OUT, dict(hips=V(0, 0.09, 0.76), pel=(0, 18, 0), spine=(0, 30, 2), neck=(-4, 30, 0)), 'snap'),
    # empurrão do escudo + lâmina sai: tronco joga para trás
    (F_BASH + 1, dict(hips=V(0, 0.16, 0.80), pel=(0, -8, -4), spine=(0, -14, -6), neck=(6, -26, 0),
                      clavL=(10, -4), clavR=(10, -4),
                      armR=dict(grip=V(-0.45, -0.22, 1.02), blade=V(-0.35, -0.55, 0.40), edge=V(0, 0, 1), pole=V(-0.6, 0.6, -0.4)),
                      armL=dict(wrist=V(0.38, -0.25, 1.22), aim=V(0.3, -0.8, 0.3), back=V(0.2, 0.3, 1), pole=V(0.7, 0.6, -0.3)),
                      gripL=0.2), 'snap'),
    # passo para trás com o pé direito
    (38, dict(footR=dict(pos=V(-0.18, 0.30, ank + 0.11), pitch=-10), hips=V(0, 0.28, 0.80))),
    (40, dict(footR=dict(pos=V(-0.19, 0.50, ank), pitch=0), hips=V(0, 0.38, 0.77), pel=(0, -12, -2),
              spine=(0, -10, -2), neck=(0, -12, 0)), 'out'),
    # passo com o esquerdo, joelhos cedendo
    (43, dict(footL=dict(pos=V(0.16, 0.20, ank + 0.10), pitch=-8), hips=V(0, 0.48, 0.72))),
    (46, dict(footL=dict(pos=V(0.16, 0.42, ank), pitch=0), hips=V(0, 0.58, 0.64), pel=(0, -16, 2),
              spine=(0, -2, 0), neck=(0, 6, 0),
              armR=dict(grip=V(-0.50, 0.10, 0.82), blade=V(-0.55, -0.70, 0.0), edge=V(0, 0, 1), pole=V(-0.4, 0.4, -0.8)),
              armL=dict(wrist=V(0.48, 0.05, 0.92), aim=V(0.6, -0.4, -0.2), back=V(0.3, 0.2, 1), pole=V(0.5, 0.8, -0.2))), 'out'),
    # cai sentado
    (51, dict(hips=V(0, 0.74, 0.30), pel=(0, -32, 0), spine=(0, 14, 0), neck=(0, 22, 0),
              armR=dict(grip=V(-0.55, 0.55, 0.40), blade=V(-0.6, -0.8, 0.05), pole=V(-0.4, 1, 0.2)),
              armL=dict(wrist=V(0.52, 0.65, 0.42), aim=V(0.5, 0.4, -0.6), back=V(0.3, 0.6, 0.6), pole=V(0.5, 1, 0.2))), 'in'),
    (54, dict(hips=V(0, 0.82, 0.13), pel=(0, -58, 0), spine=(0, 16, 0), neck=(0, 28, 0),
              footL=dict(pos=V(0.17, 0.36, ank)), footR=dict(pos=V(-0.20, 0.42, ank))), 'in'),
    # costas no chão
    (58, dict(hips=V(0, 0.88, 0.11), pel=(0, -88, 0), spine=(0, 6, 0), neck=(0, 8, 0),
              armR=dict(grip=V(-0.58, 1.10, 0.075), blade=V(-0.62, -0.78, 0.0), edge=V(0.78, -0.62, 0), pole=V(-0.2, 0.3, 1)),
              armL=dict(wrist=V(0.58, 1.12, 0.06), aim=V(0.9, 0.4, 0), back=V(0, 0, -1), pole=V(0.2, 0.3, 1)),
              footL=dict(pos=V(0.18, 0.28, 0.075), pitch=35), footR=dict(pos=V(-0.21, 0.20, 0.075), pitch=40),
              gripL=0.3), 'in'),
    # quique
    (61, dict(hips=V(0, 0.88, 0.13), spine=(0, 10, 0), neck=(0, -6, 0),
              armL=dict(wrist=V(0.60, 1.08, 0.12)), armR=dict(grip=V(-0.59, 1.06, 0.12))), 'out'),
    (V_END, dict(hips=V(0, 0.88, 0.11), spine=(0, 5, 0), neck=(6, 4, 0),
                 armL=dict(wrist=V(0.58, 1.14, 0.06)), armR=dict(grip=V(-0.58, 1.10, 0.075)),
                 footL=dict(pos=V(0.19, 0.24, 0.075), pitch=40), footR=dict(pos=V(-0.22, 0.12, 0.075), pitch=55)), 'smooth'),
]
clip_v_poses = KeyClip(v_keys)

# ------------------------------------------------------------------- QUEDA CONTÍNUA
# De F_OUT ao fim as chaves acima só dão a pose inicial e a final. Com uma pose inteira por chave e easing em cada
# uma, o corpo parava 6 vezes na queda (36, 40, 46, 52, 55, 61). Aqui cada canal tem as próprias chaves, em tempos
# diferentes (sobreposição), e a curva atravessa as chaves sem zerar a velocidade; só pé plantado fica parado.
FALL = {
    'hips': [(36, V(0, 0.17, 0.80)), (40, V(0, 0.36, 0.775)), (44, V(0, 0.52, 0.72)), (47, V(0, 0.63, 0.62)),
             (50, V(0, 0.72, 0.44)), (53, V(0, 0.80, 0.21)), (55, V(0, 0.84, 0.135)), (59, V(0, 0.875, 0.115))],
    'pel': [(36, V(0, -7, -4)), (40, V(0, -11, -2)), (44, V(0, -14, 1)), (47, V(0, -19, 2)), (50, V(0, -28, 1)),
            (53, V(0, -43, 0)), (56, V(0, -65, 0)), (59, V(0, -83, 0)), (62, V(0, -88, 0))],
    'spine': [(37, V(0, -14, -6)), (41, V(0, -9, -3)), (46, V(0, 3, 0)), (51, V(0, 14, 0)), (55, V(0, 17, 0)),
              (60, V(0, 8, 0))],
    'neck': [(37, V(6, -25, 0)), (41, V(4, -14, 0)), (46, V(1, 4, 0)), (51, V(0, 19, 0)), (55, V(0, 27, 0)),
             (59, V(2, 10, 0)), (61, V(4, 0, 0))],
    'clavL': [(37, V(10, -4))], 'clavR': [(37, V(10, -4))],
    'armR.grip': [(37, V(-0.45, -0.20, 1.02)), (42, V(-0.50, -0.02, 0.93)), (47, V(-0.53, 0.26, 0.72)),
                  (51, V(-0.55, 0.57, 0.43)), (55, V(-0.57, 0.88, 0.19)), (59, V(-0.58, 1.08, 0.085))],
    'armR.blade': [(37, V(-0.35, -0.55, 0.40)), (45, V(-0.52, -0.70, 0.05)), (52, V(-0.60, -0.80, 0.05))],
    # o gume vira 180 graus entre a pose inicial e a final: passa pela vertical, senão inverte num quadro só
    'armR.edge': [(38, V(-0.70, 0, 0.70)), (46, V(0, 0, 1)), (53, V(0.50, -0.40, 0.75))],
    'armR.pole': [(37, V(-0.6, 0.6, -0.4)), (45, V(-0.4, 0.5, -0.7)), (52, V(-0.4, 1, 0.2))],
    'armL.wrist': [(37, V(0.40, -0.13, 1.20)), (42, V(0.45, -0.04, 1.04)), (47, V(0.50, 0.30, 0.74)),
                   (51, V(0.53, 0.66, 0.42)), (55, V(0.56, 0.94, 0.18)), (59, V(0.58, 1.10, 0.075)),
                   (62, V(0.585, 1.12, 0.08))],
    'armL.aim': [(37, V(0.3, -0.8, 0.3)), (45, V(0.6, -0.3, -0.2)), (51, V(0.5, 0.4, -0.6))],
    'armL.back': [(37, V(0.2, 0.3, 1)), (45, V(0.3, 0.2, 1)), (51, V(0.4, 0.5, 0.4)), (55, V(-0.2, 0.9, 0.0)), (59, V(-0.2, 0.6, -0.7))],
    'armL.pole': [(37, V(0.7, 0.6, -0.3)), (45, V(0.5, 0.8, -0.2)), (51, V(0.5, 1, 0.2))],
    'gripL': [(37, 0.2), (58, 0.3)],
    # passo atrás com o direito, depois com o esquerdo; os dois deslizam quando as costas descem
    'footR.pos': [(34, V(-0.16, 0.10, ank)), (37, V(-0.18, 0.29, ank + 0.10)), (40, V(-0.19, 0.50, ank)),
                  (51, V(-0.19, 0.50, ank)), (56, V(-0.20, 0.36, ank)), (61, V(-0.21, 0.19, 0.078))],
    'footR.pitch': [(34, 0.0), (37, -10.0), (40, 0.0), (51, 0.0), (56, 15.0), (61, 43.0)],
    'footL.pos': [(40, V(0.15, -0.05, ank)), (43, V(0.16, 0.18, ank + 0.09)), (46, V(0.16, 0.42, ank)),
                  (51, V(0.16, 0.42, ank)), (56, V(0.17, 0.34, ank)), (61, V(0.18, 0.27, 0.078))],
    'footL.pitch': [(40, 0.0), (43, -8.0), (46, 0.0), (51, 0.0), (56, 12.0), (61, 33.0)],
}


class FallClip:
    def __init__(self):
        a, b = _flatten(clip_v_poses.at(F_OUT)), _flatten(clip_v_poses.at(V_END))
        assert set(FALL) <= set(a), set(FALL) - set(a)
        self.tracks = {k: Track([(F_OUT, a[k])] + FALL.get(k, []) + [(V_END, b[k])]) for k in a}

    def at(self, f):
        if f <= F_OUT:
            return clip_v_poses.at(f)
        return _unflatten({k: t(f) for k, t in self.tracks.items()})


clip_v = FallClip()


def solve_victim():
    """Resolve todos os quadros da vítima; trava o centro de massa XZ nos primeiros 0,5 s."""
    frames = {}
    com0 = None
    for f in range(V_END + 1):
        c = clip_v.at(f)
        D, hips, out = kit_v.build(c)
        _, head = rig_v.heads(D, hips)
        com = center_of_mass(head)
        if com0 is None:
            com0 = com.copy()
        w = 1.0 if f <= COM_LOCK_END else max(0.0, 1.0 - (f - COM_LOCK_END) / 4.0)
        if w > 0 and f > 0:
            for _ in range(3):
                d = com - com0
                d.z = 0
                c = shifted(c, -d * w)
                # pés continuam plantados: desfaz o deslocamento dos pés
                for k in ('footL', 'footR'):
                    c[k] = dict(c[k]); c[k]['pos'] = c[k]['pos'] + d * w
                D, hips, out = kit_v.build(c)
                _, head = rig_v.heads(D, hips)
                com = center_of_mass(head)
        frames[f] = (c, D, hips, out, head, com)
    return frames, com0


vf, com0 = solve_victim()
print('VITIMA COM f0', tuple(round(x, 3) for x in vf[0][5]), 'f15', tuple(round(x, 3) for x in vf[15][5]),
      'fim', tuple(round(x, 3) for x in vf[V_END][5]))


def victim_chest(f):
    """Matriz (rotação delta) e posição do ponto de entrada no quadro f da vítima (mundo = espaço vítima)."""
    _, D, hips, _, head, _ = vf[min(f, V_END)]
    Df = rig_v.full(D)
    q = Df['Spine_02']
    p = head['Spine_02'] + q @ (ENTRY_REST - rig_v.h0['Spine_02'])
    return q, p


# direção da lâmina no impacto (espaço da vítima): de frente-esquerda para trás, subindo um pouco. A diagonal em X
# é o que leva a empunhadura para FORA do corpo do atacante (com -0.10 a mão ficava colada no quadril dele)
B_V = Vector((-0.30, 1.0, 0.16)).normalized()
E_V = B_V.cross(UPV).normalized()          # gume na horizontal (estocada com a palma para baixo)
q_imp, p_imp = victim_chest(F_IMPACT)
B_LOCAL = q_imp.inverted() @ B_V
E_LOCAL = q_imp.inverted() @ E_V
L_TIP = (sw['tip'] - sw['origin']).length


def depth_at(f):
    if f <= F_CHAMBER:
        return -APPROACH
    if f <= F_IMPACT:
        t = (f - F_CHAMBER) / (F_IMPACT - F_CHAMBER)
        return -APPROACH * (1 - t * t)
    if f <= F_DEEP:
        t = (f - F_IMPACT) / (F_DEEP - F_IMPACT)
        return DEPTH * (1 - (1 - t) ** 2)
    if f <= F_PULL0:
        return DEPTH + 0.02 * math.sin((f - F_DEEP) / (F_PULL0 - F_DEEP) * math.pi)
    t = (f - F_PULL0) / (F_OUT - F_PULL0)
    # parte do repouso e SAI do peito ainda em movimento (derivada 1 em t=1), emendando no recuo de depois;
    # com smooth(t) a lâmina parava exatamente na saída e arrancava de novo (tranco ao tirar).
    s = t * t * (2 - t)
    return DEPTH + (-0.10 - DEPTH) * s if t <= 1 else -0.10 - (f - F_OUT) * 0.06


# A lâmina acompanha só parte da rotação do peito da vítima e a posição dele suavizada no tempo.
# Antes ela era rígida no peito: no tranco da vítima (F_IMPACT+2, 'snap') o peito girava ~25° e a
# empunhadura do atacante (a ~0,9 m da ponta) era arrastada ~0,5 m num quadro: a mão "pulava" ao cravar.
CHEST_FOLLOW = 0.2
CHEST_SIGMA = 2.0


def _chest_q(f):
    # média no tempo (nlerp ponderado) das rotações do peito, depois só uma fração dela
    acc, ws = Quaternion((0, 0, 0, 0)), 0.0
    for d in range(-4, 5):
        g = min(max(f + d, F_IMPACT), F_PULL0)
        q = victim_chest(g)[0].copy()
        if q.dot(q_imp) < 0:
            q.negate()
        w = math.exp(-(d * d) / (2 * CHEST_SIGMA ** 2))
        acc = Quaternion((acc.w + q.w * w, acc.x + q.x * w, acc.y + q.y * w, acc.z + q.z * w))
        ws += w
    acc.normalize()
    return q_imp.slerp(acc, CHEST_FOLLOW)


def _chest_p(f):
    acc, ws = Vector((0, 0, 0)), 0.0
    for d in range(-4, 5):
        g = min(max(f + d, F_IMPACT), F_PULL0)
        w = math.exp(-(d * d) / (2 * CHEST_SIGMA ** 2))
        acc += victim_chest(g)[1] * w
        ws += w
    return acc / ws


def attached_sword(f):
    """Pivot/lâmina do atacante (espaço do atacante) presos ao peito da vítima."""
    fc = min(max(f, 4), F_PULL0)
    q, p = _chest_q(fc), _chest_p(fc)
    if f < F_IMPACT:
        # antes do toque: mira no ponto de entrada; emenda sem degrau com a posição suavizada do impacto
        q, p = q_imp, victim_chest(f)[1] + (_chest_p(F_IMPACT) - victim_chest(F_IMPACT)[1]) * smooth(max(0.0, (f - 4) / (F_IMPACT - 4)))
    B = (q @ B_LOCAL).normalized()
    E = (q @ E_LOCAL).normalized()
    tip = p + B * depth_at(f)
    pivot = tip - B * L_TIP
    return v2a_p(pivot), v2a_d(B), v2a_d(E), v2a_p(tip)


# ------------------------------------------------------------------------- ATACANTE
ankA = rig_a.h0['Ankle_L'].z
AS = guard(ankA)

piv8, B8, E8, _ = attached_sword(F_CHAMBER)
heelR, pitR = heel_up_ankle(rig_a, 'R', (-0.20 + 0.0, 0.14 - 0.09), -30, 28)
a_keys = [
    (0, AS),
    # preparo: gira o tronco para a direita e recolhe a espada atrás do quadril
    (F_CHAMBER, dict(hips=V(0, 0.03, 0.83), pel=(-18, 3, 0), spine=(-20, 4, 0), neck=(22, -4, 0), clavR=(2, -6),
             armR=dict(grip=piv8 + V(0, 0.02, 0), blade=B8, edge=E8, pole=V(-0.5, 0.9, -0.1)),
             armL=dict(grip=V(0.26, -0.40, 1.08), normal=V(0.05, -1, 0.1)))),
    # estocada com avanço do pé esquerdo
    (10, dict(footL=dict(pos=V(0.19, -0.20, ankA + 0.06), pitch=6), hips=V(0, -0.02, 0.82))),
    (F_IMPACT, dict(hips=V(0, -0.08, 0.81), pel=(-4, 6, 0), spine=(-6, 6, 0), neck=(10, -4, 0), clavR=(4, 10),
                    footL=dict(pos=V(0.19, -0.30, ankA + 0.03), pitch=4),
                    armR=dict(pole=V(-0.7, 0.2, -0.8)),
                    armL=dict(grip=V(0.30, -0.42, 1.02), normal=V(0.25, -0.95, 0.0))), 'in'),
    # avança o peso e empurra a lâmina até o fundo
    (F_DEEP, dict(hips=V(0, -0.07, 0.795), pel=(14, 6, 0), spine=(14, 6, 0), neck=(-20, -4, 0),
                  footL=dict(pos=V(0.20, -0.40, ankA), pitch=0),
                  footR=dict(pos=heelR, pitch=pitR)), 'out'),
    (F_PULL0, dict(hips=V(0, -0.07, 0.79), pel=(12, 6, 0), spine=(10, 6, 0), neck=(-18, -4, 0),
                   armL=dict(grip=V(0.34, -0.30, 1.05), normal=V(0.35, -0.9, 0.0)))),
    (F_OUT, dict(hips=V(0, -0.08, 0.80), pel=(-8, 4, 0), spine=(-14, 4, 0), neck=(18, -4, 0), clavR=(3, -8),
                 armL=dict(grip=V(0.30, -0.36, 1.10), normal=V(0.3, -0.95, 0.0))), 'snap'),
    # escudo empurra o ombro direito da vítima enquanto a espada é arrancada ('in': acelera até o contato em
    # F_BASH; com 'snap' o tronco explodia no quadro 33 com o braço da espada esticado e a mão dava tranco)
    # o ombro ESQUERDO (do escudo) vai à frente; antes o tronco girava ao contrário e prendia a mão da espada atrás
    (F_BASH, dict(hips=V(0, -0.28, 0.80), pel=(-16, 8, 0), spine=(-18, 10, 0), neck=(28, -4, 0), clavL=(4, 12),
                  armL=dict(grip=V(0.10, -0.74, 1.22), normal=V(-0.05, -1, 0.05), pole=V(0.8, 0.3, -0.5)),
                  armR=dict(grip=V(-0.44, -0.06, 0.98), blade=V(-0.08, -0.98, 0.08), pole=V(-0.6, 0.6, -0.3))), 'in'),
    # a espada NÃO fica parada de 35 a 37 (antes herdava a chave 35 e depois chicoteava até 41): segue andando
    (F_BASH + 2, dict(hips=V(0, -0.26, 0.81), pel=(-14, 6, 0), spine=(-16, 8, 0), neck=(24, -4, 0),
                     armL=dict(grip=V(0.18, -0.62, 1.15)),
                     armR=dict(grip=V(-0.43, -0.10, 0.97), blade=V(-0.12, -0.97, -0.05), pole=V(-0.6, 0.6, -0.35))), 'lin'),
    # baixa a lâmina para a guarda, sem floreio lateral (entortava a espada logo depois de sair do peito)
    (41, dict(pel=(-10, 5, 0), spine=(-14, 8, 0), neck=(16, -4, 0),
              armR=dict(grip=V(-0.39, -0.14, 0.93), blade=V(-0.20, -0.88, -0.35), pole=V(-0.6, 0.7, -0.3)),
              armL=dict(grip=V(0.24, -0.38, 1.06), normal=V(0.25, -0.95, 0.1), pole=V(0.7, 0.5, -0.4))), 'out'),
    # recua o pé esquerdo e volta à guarda
    (45, dict(footL=dict(pos=V(0.18, -0.26, ankA + 0.07), pitch=5), hips=V(0, -0.16, 0.83),
              footR=dict(pos=V(-0.20, 0.14, ankA), pitch=0))),
    (48, dict(footL=dict(pos=V(0.17, -0.10, ankA), pitch=0), hips=V(0, -0.04, 0.84), pel=(4, 4, 0), spine=(-6, 6, 0),
              neck=(2, -6, 0)), 'out'),
    (A_END, AS),
]
clip_a = KeyClip(a_keys)


def _deg(q):
    return math.degrees(2 * math.acos(min(1.0, abs(q.w))))


ELBOW_OUT = 0.20             # afastamento lateral mínimo desejado do cotovelo em relação ao ombro (m)
ELBOW_POLE = V(-0.85, 0.50, -0.10).normalized()
BODY_KEYS = ('hips', 'pel', 'spine', 'neck', 'clavR')
BODY_SIGMA = 1.4


def natural_wrist(frames):
    """PULSO: a direção da lâmina e a empunhadura são do clipe, mas o GIRO da mão em torno da lâmina (gume) e o
    lado do cotovelo são livres. Com o gume fixo nas chaves o pulso dobrava 120-170 graus (mão virada para dentro
    na Unity). Escolhe os dois por programação dinâmica (dobra do pulso, torção do antebraço, cotovelo fora do
    tronco, continuidade entre quadros), suaviza e refaz os quadros."""
    import numpy as np
    v0 = (rig_a.h0['Hand_R'] - rig_a.h0['Elbow_R']).normalized()
    rolls = [math.radians(k) for k in range(0, 360, 10)]
    swivels = [math.radians(k) for k in range(-90, 91, 15)]
    n = len(frames)

    # gume de referência: transportado em paralelo ao longo da lâmina (sem giro próprio)
    ref, prev = {}, None
    for f in range(n):
        b = frames[f][0]['armR']['blade'].normalized()
        e = UPV.cross(b) if prev is None else prev
        e = (e - b * e.dot(b)).normalized()
        ref[f], prev = e, e

    def pose(f, roll, swivel):
        c, D, hips, _ = frames[f]
        r = c['armR']
        b = r['blade'].normalized()
        edge = Quaternion(b, roll) @ ref[f]
        hq = kit_a.sword_q(b, edge)
        wrist = r['grip'] - hq @ (sw['origin'] - rig_a.h0['Hand_R'])
        S = rig_a.head_of(D, hips, 'Shoulder_R')
        pole = Quaternion((wrist - S).normalized(), swivel) @ r['pole']
        D = dict(D)
        E, W = rig_a.solve_arm(D, hips, 'R', wrist, pole, hq)
        sw_h, _ = swing_twist(D['Elbow_R'].inverted() @ hq, v0)
        _, tw_f = swing_twist(D['Shoulder_R'].inverted() @ D['Elbow_R'], v0)
        # cotovelo no referencial do tronco: x > 0 = para dentro do corpo
        el = D['Spine_03'].inverted() @ (E - S)
        return edge, pole, _deg(sw_h), _deg(tw_f), el, (W - wrist).length

    cost = np.zeros((n, len(rolls), len(swivels)))
    for f in range(n):
        for i, ro in enumerate(rolls):
            for j, sv in enumerate(swivels):
                _, _, bend, twist, el, miss = pose(f, ro, sv)
                cost[f, i, j] = ((max(0, bend - 20) / 15) ** 2 + (max(0, twist - 60) / 15) ** 2 + (sv / 1.0) ** 2
                                 + (max(0, el.x + ELBOW_OUT) / 0.05) ** 2 + (max(0, el.z - 0.02) / 0.05) ** 2 + (miss / 0.02) ** 2)
    di = np.abs(np.subtract.outer(np.arange(len(rolls)), np.arange(len(rolls))))
    di = np.minimum(di, len(rolls) - di) * 10.0
    dj = np.abs(np.subtract.outer(np.arange(len(swivels)), np.arange(len(swivels)))) * 15.0
    trans = (di[:, None, :, None] / 8) ** 2 + (dj[None, :, None, :] / 10) ** 2
    m = len(rolls) * len(swivels)
    trans = trans.reshape(m, m)
    best, back = cost[0].reshape(m), []
    for f in range(1, n):
        t = best[:, None] + trans
        k = t.argmin(0)
        back.append(k)
        best = t[k, np.arange(m)] + cost[f].reshape(m)
    k = int(best.argmin())
    path = [k]
    for b in reversed(back):
        k = int(b[k])
        path.append(k)
    path.reverse()
    ro = np.unwrap([rolls[k // len(swivels)] for k in path])
    sv = np.array([swivels[k % len(swivels)] for k in path])
    ker = np.exp(-np.arange(-6, 7) ** 2 / (2 * 2.0 ** 2))
    ker /= ker.sum()
    ro, sv = (np.convolve(np.pad(a, 6, mode='edge'), ker, 'valid') for a in (ro, sv))
    worst = (0, 0)
    for f in range(n):
        edge, pole, bend, twist, el, miss = pose(f, float(ro[f]), float(sv[f]))
        c = frames[f][0]
        c['armR']['edge'], c['armR']['pole'] = edge, pole
        D, hips, out = kit_a.build(c)
        frames[f] = (c, D, hips, out)
        worst = max(worst, (bend, f))
        if '--debug-wrist' in ARGS:
            print('PULSO f%02d dobra %5.1f torcao %5.1f giro %6.1f cotovelo %6.1f fora_alcance %.3f el %s' % (
                f, bend, twist, math.degrees(ro[f]), math.degrees(sv[f]), miss, tuple(round(x, 2) for x in el)))
    print('PULSO dobra máx. %.1f graus no quadro %d' % worst)


def solve_attacker():
    frames = {}
    worst = (0.0, -1)
    cs = {}
    for f in range(A_END + 1):
        c = clip_a.at(f)
        # peso do encaixe: 0 antes de 4, sobe até 1 em 7..8, mantém até F_OUT, solta até F_OUT+6
        if f <= 4:
            w = 0.0
        elif f <= 8:
            w = smooth((f - 4) / 4.0)
        elif f <= F_OUT:
            w = 1.0
        else:
            # solta em 6 quadros (antes 3): a lâmina girava 60° num quadro logo depois de sair do peito
            w = 1.0 - smooth(min(1.0, (f - F_OUT) / 6.0))
        if w > 0:
            piv, B, E, tip = attached_sword(f)
            r = c['armR']
            r['grip'] = r['grip'].lerp(piv, w)
            r['blade'] = r['blade'].lerp(B, w)
            r['edge'] = r['edge'].lerp(E, w)
        cs[f] = (c, w)

    # RETIRADA SEM TRANCOS: depois que a ponta sai do peito (F_OUT) a mira da espada mistura o recuo preso à
    # vítima com as chaves 'snap' do empurrão; isso dava freada e arrancada (5,4 -> 1,2 -> 3,3 m/s em 33..36).
    # Suaviza no tempo só a mira da mão da espada de F_OUT+1 a 46 (sem contato com a vítima nesse trecho).
    raw = {f: {k: cs[f][0]['armR'][k].copy() for k in ('grip', 'blade', 'edge')} for f in cs}
    for f in range(F_OUT, 47):
        ramp = smooth(min(1.0, (f - F_OUT + 1) / 4.0))
        r = cs[f][0]['armR']
        for k in ('grip', 'blade', 'edge'):
            acc, ws = Vector((0, 0, 0)), 0.0
            for d in range(-5, 6):
                g = min(max(f + d, F_OUT - 2), 50)
                wg = math.exp(-(d * d) / (2 * 2.0 ** 2))
                acc += raw[g][k] * wg
                ws += wg
            r[k] = raw[f][k].lerp(acc / ws, ramp)

    # TRONCO: as chaves 'in'/'snap'/'out' giravam ombro e quadril quase tudo num quadro (12 e 29) e o cotovelo pulava
    # junto. A espada é presa à vítima, então suavizar só o corpo não muda o tempo do golpe.
    body = {f: {k: V(cs[f][0][k]) for k in BODY_KEYS} for f in cs}
    for f in range(A_END + 1):
        c = cs[f][0]
        ramp = smooth(f / 5.0) * smooth((A_END - f) / 10.0)
        for k in BODY_KEYS:
            acc, ws = V(body[f][k]) * 0, 0.0
            for d in range(-5, 6):
                wg = math.exp(-(d * d) / (2 * BODY_SIGMA ** 2))
                acc += body[min(max(f + d, 0), A_END)][k] * wg
                ws += wg
            c[k] = body[f][k].lerp(acc / ws, ramp)
        # cotovelo aponta sempre para fora e para trás; os polos das chaves passavam perto da linha ombro-punho e
        # o cotovelo trocava de lado num quadro só
        c['armR']['pole'] = c['armR']['pole'].normalized().lerp(ELBOW_POLE, ramp)

    for f in range(A_END + 1):
        c, w = cs[f]
        D, hips, out = kit_a.build(c)
        if w > 0.999:
            err = (out['pivotR'] - attached_sword(f)[0]).length
            if err > 0.01:
                print('  alcance f%d erro %.3f' % (f, err))
            if err > worst[0]:
                worst = (err, f)
        frames[f] = (c, D, hips, out)
    print('ATACANTE erro máx. do encaixe da lâmina: %.4f m no quadro %d' % worst)

    # ALCANCE: em 32..35 o tronco avança no empurrão e a mão (que recua com a lâmina) sai do alcance; o IK
    # corta e a mão é arrastada pelo ombro (pico de velocidade em 33). Suaviza a trajetória ALCANÇADA e refaz.
    for _ in range(3):
        P = {f: frames[f][3]['pivotR'].copy() for f in frames}
        for f in range(F_OUT, 47):
            acc, ws = Vector((0, 0, 0)), 0.0
            for d in range(-4, 5):
                g = min(max(f + d, F_OUT - 2), 50)
                wg = math.exp(-(d * d) / (2 * 1.8 ** 2))
                acc += P[g] * wg
                ws += wg
            c = frames[f][0]
            c['armR']['grip'] = c['armR']['grip'].lerp(acc / ws, smooth(min(1.0, (f - F_OUT + 1) / 4.0)))
            D, hips, out = kit_a.build(c)
            frames[f] = (c, D, hips, out)
    natural_wrist(frames)
    return frames


af = solve_attacker()

# diagnósticos de contato
for f in (F_IMPACT - 1, F_IMPACT, F_IMPACT + 1, F_DEEP, F_OUT):
    _, p = victim_chest(f)
    tip_a = af[f][3]['tip']
    tip_w = Vector((-tip_a.x - DX, -tip_a.y - DZ, tip_a.z))
    print('CONTATO f%02d ponta(mundo)=%s entrada=%s dist=%.3f' % (f, tuple(round(x, 3) for x in tip_w),
          tuple(round(x, 3) for x in p), (tip_w - p).length))
low = min((vf[f][3].get('tip').z, f) for f in vf if vf[f][3].get('tip') is not None)
print('VITIMA ponta da espada mais baixa: z=%.3f no quadro %d' % low)

# ------------------------------------------------------------------ keyframes / actions
def bake(rig, arm, frames, name, end):
    arm.animation_data_create()
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    rig.prev_q = {}
    for f in range(end + 1):
        fr = frames[f]
        rig.apply(fr[1], fr[2], frame=f)
    return act


act_v = bake(rig_v, arm_v, vf, 'Riposted_01', V_END)
act_a = bake(rig_a, arm_a, af, 'Riposte_01', A_END)

# ------------------------------------------------------------------------- GET UP
end_c = vf[V_END][0]
end_com = vf[V_END][5].copy()
SHIFT = Vector((-end_com.x, -end_com.y, 0))
print('GET_UP recentrado por', tuple(round(x, 3) for x in SHIFT))
GS = dict(  # guarda do inimigo no fim (espada à frente)
    hips=V(0, 0.32, 0.84), pel=(4, 5, 0), spine=(-4, 8, 0), neck=(0, -8, 0), clavL=(0, 3), clavR=(0, 3),
    armR=dict(grip=V(-0.28, 0.08, 0.98), blade=V(-0.05, -0.85, 0.30), edge=V(0, 0, 1), pole=V(-0.6, 0.7, -0.3)),
    armL=dict(wrist=V(0.26, 0.12, 0.92), aim=V(0.1, -0.4, -1), back=V(1, -0.2, 0.2), pole=V(0.5, 1, 0)),
    footL=dict(pos=V(0.17, 0.18, ank), yaw=10, pitch=0, toe=0),
    footR=dict(pos=V(-0.18, 0.46, ank), yaw=-22, pitch=0, toe=0),
    gripL=0.4, gripR=1.0)
g_keys = [
    (0, end_c),
    # puxa os joelhos, ergue a cabeça
    (10, dict(hips=V(0, 0.88, 0.11), pel=(0, -86, 0), spine=(0, 16, 0), neck=(0, 30, 0),
              footL=dict(pos=V(0.18, 0.52, ank), pitch=0), footR=dict(pos=V(-0.20, 0.48, ank), pitch=0),
              armL=dict(wrist=V(0.40, 1.02, 0.06), aim=V(0.2, 0.9, 0), back=V(0, 0, 1)),
              armR=dict(grip=V(-0.52, 0.95, 0.10)))),
    # senta apoiado na mão esquerda
    (22, dict(hips=V(0, 0.86, 0.12), pel=(0, -42, 0), spine=(0, 26, 0), neck=(0, 18, 0),
              armL=dict(wrist=V(0.32, 1.02, 0.07), aim=V(0.3, 0.9, 0), back=V(0.1, -0.4, 1), pole=V(0.4, 1, 0.5)),
              armR=dict(grip=V(-0.40, 0.66, 0.42), blade=V(-0.3, -0.9, 0.15), edge=V(0, 0, 1), pole=V(-0.8, 0.6, -0.2)))),
    # balança para a frente até agachar sobre os pés
    (36, dict(hips=V(0, 0.62, 0.44), pel=(0, 32, 0), spine=(0, 28, 0), neck=(0, -18, 0),
              armL=dict(wrist=V(0.30, 0.66, 0.30), aim=V(0.2, -0.6, -0.8), back=V(1, 0, 0.2), pole=V(0.6, 0.8, 0)),
              armR=dict(grip=V(-0.34, 0.30, 0.62), blade=V(-0.2, -0.9, 0.1), pole=V(-0.6, 0.8, -0.2)))),
    # levanta; pé direito recua para a guarda
    (46, dict(hips=V(0, 0.50, 0.70), pel=(0, 20, 0), spine=(0, 16, 0), neck=(0, -10, 0),
              footR=dict(pos=V(-0.19, 0.48, ank + 0.04), pitch=-5))),
    (52, dict(hips=V(0, 0.38, 0.82), pel=(2, 8, 0), spine=(-2, 10, 0), neck=(0, -8, 0),
              footR=dict(pos=GS['footR']['pos'], pitch=0, yaw=-22), footL=dict(pos=GS['footL']['pos'], yaw=10),
              armR=dict(grip=V(-0.30, 0.12, 0.92), blade=V(-0.1, -0.9, 0.2), pole=V(-0.6, 0.7, -0.3)),
              armL=dict(wrist=V(0.26, 0.14, 0.90), aim=V(0.1, -0.4, -1), back=V(1, -0.2, 0.2), pole=V(0.5, 1, 0))), 'out'),
    (G_END, GS),
]
clip_g = KeyClip(g_keys)
gf = {}
for f in range(G_END + 1):
    c = shifted(clip_g.at(f), SHIFT)
    D, hips, out = kit_v.build(c)
    gf[f] = (c, D, hips, out)
_, h0g = rig_v.heads(gf[0][1], gf[0][2])
print('GET_UP COM f0', tuple(round(x, 3) for x in center_of_mass(h0g)))
act_g = bake(rig_v, arm_v, gf, 'Get_Up_01', G_END)
arm_v.animation_data.action = act_v

# ------------------------------------------------------------------------- export / blend
if DO_EXPORT and '--only-render' not in ARGS:
    export_clip(arm_a, act_a, OUT_PLAYER / 'Riposte_01.fbx', A_END)
    export_clip(arm_v, act_v, OUT_ENEMY / 'Riposted_01.fbx', V_END)
    export_clip(arm_v, act_g, OUT_ENEMY / 'Get_Up_01.fbx', G_END)
    arm_v.animation_data.action = act_v

sc = bpy.context.scene
sc.frame_start, sc.frame_end = 0, V_END
for a in (act_a, act_v, act_g):
    a.use_fake_user = True
setup_render((440, 520))
cam_side = camera('Cam_Lado', (5.5, 0.0, 1.0), (0, 0.0, 0.8), ortho=4.0)
cam_34 = camera('Cam_34', (3.6, -3.0, 2.1), (0, 0.0, 0.8), ortho=4.0)
cam_close = camera('Cam_Perto', (2.2, -1.2, 1.4), (0, -0.45, 1.1), ortho=1.6)
sc.camera = cam_side
OUT_DIR.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / 'Riposte_Riposted_01.blend'))

if DO_RENDER:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    render_strip([0, 8, 11, 12, 14, 18, 24, 30], [cam_side, cam_34], RENDER_DIR / 'riposte_par_a.png')
    render_strip([32, 35, 37, 40, 46, 51, 58, 66], [cam_side, cam_34], RENDER_DIR / 'riposte_par_b.png')
    render_strip([8, 12, 18, 26, 32, 35], [cam_close], RENDER_DIR / 'riposte_contato.png')
    # get up
    arm_v.animation_data.action = act_g
    arm_v.matrix_world = Matrix.Translation(-SHIFT) @ A_CANON
    arm_a.hide_render = True
    for o in objs_a:
        o.hide_render = True
    for o in arm_a.children:
        o.hide_render = True
    render_strip([0, 10, 22, 30, 36, 46, 52, 72], [cam_side, cam_34], RENDER_DIR / 'get_up.png')
print('BUILD RIPOSTE OK', flush=True)
