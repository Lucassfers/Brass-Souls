"""Gera Riposte_01 (jogador), Riposted_01 e Get_Up_01 (inimigo) autorados JUNTOS.

Uso: blender.exe -b --factory-startup --python-exit-code 1 --python build_riposte.py [-- --no-export] [-- --only-player] [-- --render]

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
# Ritmo do riposte de espada reta do Elden Ring: entrada relâmpago (~0,2 s), lâmina cravada e sustentada enquanto
# a vítima cede até ajoelhar pendurada nela, arrancada num arco largo com sangue, pose de "zanshin" e volta à guarda.
F_CHAMBER = 4                # fim do preparo (lâmina recolhida, apontada)
F_IMPACT = 7                 # ponta toca o peito (vítima reage aqui; evento ApplyCriticalDamage)
F_DEEP = 11                  # lâmina no fundo
APPROACH = 0.14              # distância da ponta até o peito no fim do preparo (mais que isso joga a mão para trás do corpo)
F_PULL0, F_OUT = 28, 31      # começa a arrancar / ponta sai do peito (evento PlayCriticalRipOutFX)
DEPTH = 0.62                 # quanto a ponta entra além do ponto de entrada (atravessa: estende o braço)
V_TOQUE = APPROACH / (F_IMPACT - F_CHAMBER) * 3  # máx. sem a aproximação voltar para trás
GRIND = 0.05                 # empurra mais um pouco enquanto a vítima cede
A_END = 84                   # Riposte_01: 0..84 (2,8 s)
V_END = 90                   # Riposted_01: 0..90 (3,0 s)
G_END = 72                   # Get_Up_01: 0..72 (2,4 s)
COM_LOCK_END = 15            # 0,5 s de ForceMoveEnemyCharacterToRipostePosition
# a vítima termina deitada mais perto (cai do ajoelhado, não cambaleia para trás): a pose final antiga deslocada;
# o Get_Up_01 desloca as chaves dele igual
S_END = V(0, -0.38, 0)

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

class ChannelClip:
    """Cada canal (folha da pose: 'hips', 'armR.grip', 'footL.pitch'...) tem as PRÓPRIAS chaves. Com uma pose
    inteira por chave o corpo todo chegava e saía junto de cada chave (robótico); aqui cabeça e braços atrasam o
    tronco e cada parte tem o seu tempo. Canal sem chaves fica na pose base; antes da 1ª chave, também."""

    def __init__(self, base, channels):
        self.base = _flatten(base)
        missing = set(channels) - set(self.base)
        assert not missing, missing
        self.tracks = {}
        for k, ks in channels.items():
            keys = [(0, self.base[k])]
            for item in ks:
                f, v = item[0], item[1]
                v = V(v) if isinstance(v, (tuple, list)) else v
                keys.append((f, v) + tuple(item[2:]))
            self.tracks[k] = Track(keys)

    def at(self, f):
        out = {}
        for k, v in self.base.items():
            t = self.tracks.get(k)
            out[k] = t(f) if t else (v.copy() if hasattr(v, 'copy') else v)
        return _unflatten(out)

# pose final antiga (deitada de costas) deslocada por S_END: o Get_Up_01 parte dela
V_LIE = dict(hips=V(0, 0.88, 0.11) + S_END, pel=(0, -88, 0), spine=(0, 5, 0), neck=(6, 4, 0),
             armR=dict(grip=V(-0.58, 1.10, 0.075) + S_END, blade=V(-0.62, -0.78, 0.0), edge=V(0.78, -0.62, 0),
                       pole=V(-0.2, 0.3, 1)),
             armL=dict(wrist=V(0.58, 1.14, 0.06) + S_END, aim=V(0.9, 0.4, 0), back=V(0, 0, -1), pole=V(0.2, 0.3, 1)),
             footL=dict(pos=V(0.19, 0.24, 0.075) + S_END, pitch=40), footR=dict(pos=V(-0.22, 0.12, 0.075) + S_END, pitch=55))
L = V_LIE
VC = {
    # tranco da lâmina (sobe e vai para trás), dobra sobre ela, as pernas cedem até ajoelhar pendurado na espada;
    # na arrancada é puxado junto e desaba de costas
    'hips': [(4, (0, .04, .80)), (F_IMPACT, (0, .05, .80)), (9, (0, .11, .85), 'snap'), (12, (0, .12, .79)),
             (16, (0, .10, .67)), (20, (0, .07, .55)), (25, (0, .05, .49)), (F_OUT, (0, .05, .47)),
             (33, (0, .09, .46), 'snap'), (37, (0, .20, .37)), (41, (0, .34, .22)), (44, (0, .46, .12)),
             (47, L['hips'] + V(0, -0.01, 0.04)), (51, L['hips'])],
    'pel': [(F_IMPACT, (0, 12, 0)), (9, (0, -4, -4), 'snap'), (12, (0, 18, 2)), (16, (0, 26, 0)), (22, (0, 32, 0)),
            (F_OUT, (0, 34, 0)), (33, (8, 28, 4), 'snap'), (37, (4, -6, 2)), (41, (0, -46, 0)), (44, (0, -78, 0)),
            (48, L['pel'])],
    'spine': [(F_IMPACT, (0, 20, 0)), (9, (0, -16, -4), 'snap'), (11, (0, 4, 0)), (14, (0, 26, 4)), (20, (0, 32, 2)),
              (F_OUT, (0, 34, 0)), (33, (10, 22, 6), 'snap'), (37, (6, -4, 4)), (42, (0, 12, 0)), (47, (0, 6, 0)),
              (56, L['spine'])],
    'neck': [(F_IMPACT, (0, -12, 0)), (9, (0, -36, 0), 'snap'), (12, (0, -2, 0)), (15, (-4, 24, 0)), (22, (-4, 34, 0)),
             (30, (-2, 36, 0)), (33, (10, 8, 0), 'snap'), (37, (6, -26, 0)), (42, (2, 18, 0)), (46, (4, 8, 0)),
             (52, L['neck'])],
    'clavL': [(F_IMPACT, (-2, 5)), (9, (10, -6), 'snap'), (14, (4, 10)), (F_OUT, (0, 10)), (37, (10, -4))],
    'clavR': [(F_IMPACT, (-2, 5)), (9, (10, -6), 'snap'), (14, (4, 10)), (F_OUT, (0, 10)), (37, (10, -4))],
    # mão da espada: abre no tranco, cai mole com a lâmina para a frente, vai ao chão na queda
    'armR.grip': [(F_IMPACT, (-0.27, -0.12, 0.74)), (9, (-0.46, -0.02, 0.92), 'snap'), (13, (-0.40, -0.06, 0.78)),
                  (18, (-0.38, -0.10, 0.60)), (24, (-0.36, -0.12, 0.48)), (30, (-0.36, -0.12, 0.46)),
                  (34, (-0.44, -0.02, 0.50)), (39, (-0.52, 0.22, 0.30)), (44, (-0.56, 0.52, 0.12)),
                  (48, L['armR']['grip'])],
    'armR.blade': [(F_IMPACT, (-0.15, -0.77, -0.62)), (9, (-0.5, -0.45, -0.7)), (16, (-0.45, -0.85, -0.25)),
                   (30, (-0.45, -0.85, -0.25)), (40, (-0.6, -0.8, 0.05)), (48, L['armR']['blade'])],
    'armR.edge': [(F_IMPACT, (-1, 0, 0)), (20, (0, 0, 1)), (40, (0.5, -0.4, 0.75)), (48, L['armR']['edge'])],
    'armR.pole': [(F_IMPACT, (-0.4, 1, 0)), (9, (-0.6, 0.6, -0.3)), (20, (-0.5, 0.6, -0.6)), (40, (-0.4, 1, 0.2)),
                  (48, L['armR']['pole'])],
    # mão livre: voa no tranco e agarra a lâmina perto do punho do atacante enquanto afunda
    'armL.wrist': [(F_IMPACT, (0.25, -0.10, 0.80)), (9, (0.42, -0.05, 1.00), 'snap'), (12, (0.16, -0.36, 0.98)),
                   (16, (0.10, -0.40, 0.88)), (20, (0.10, -0.42, 0.76)), (25, (0.10, -0.42, 0.68)),
                   (30, (0.10, -0.42, 0.66)), (34, (0.24, -0.30, 0.70)), (39, (0.46, 0.10, 0.45)),
                   (44, (0.56, 0.42, 0.12)), (48, L['armL']['wrist'])],
    'armL.aim': [(9, (0.5, -0.6, 0.4)), (12, (-0.35, -0.85, 0.1)), (30, (-0.35, -0.85, 0.1)), (48, L['armL']['aim'])],
    'armL.back': [(9, (0.3, -0.2, 0.9)), (12, (0.1, -0.2, 1)), (30, (0.1, -0.2, 1)), (48, L['armL']['back'])],
    'armL.pole': [(9, (0.8, 0.6, -0.3)), (12, (0.7, 0.4, -0.6)), (30, (0.7, 0.4, -0.6)), (40, (0.5, 1, 0.2)),
                  (48, L['armL']['pole'])],
    'gripL': [(9, 0.1), (12, 0.8), (F_OUT, 0.8), (36, 0.3)],
    # pé direito recua e o joelho vai ao chão (dedos apoiados); na queda as pernas desdobram para a frente
    'footR.pos': [(14, (-0.16, 0.10, ank)), (17, (-0.17, 0.20, ank + 0.07)), (20, (-0.17, 0.28, ank + 0.05)),
                  (33, (-0.17, 0.28, ank + 0.05)), (40, (-0.20, 0.0, 0.10)), (46, L['footR']['pos'])],
    'footR.pitch': [(14, 0.0), (17, -20.0), (20, -55.0), (33, -55.0), (40, 10.0), (46, 55.0)],
    'footL.pos': [(33, (0.15, -0.05, ank)), (40, (0.17, -0.12, ank + 0.02)), (46, L['footL']['pos'])],
    'footL.pitch': [(33, 0.0), (40, 15.0), (46, 40.0)],
}
del L
clip_v = ChannelClip(VS, VC)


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
# leva a empunhadura para fora do corpo do atacante (com -0.10 a mão ficava colada no quadril dele; com -0.30 a mão
# ia 34 cm para o lado e o braço abria em "asa" no jogo)
# sobe ~20°: a estocada sai da altura do quadril; quase horizontal, a mão chegava ao toque colada no ombro (braço dobrado)
B_V = Vector((-0.16, 1.0, 0.28)).normalized()
E_V = B_V.cross(UPV).normalized()          # gume na horizontal (estocada com a palma para baixo)
q_imp, p_imp = victim_chest(F_IMPACT)
B_LOCAL = q_imp.inverted() @ B_V
E_LOCAL = q_imp.inverted() @ E_V
L_TIP = (sw['tip'] - sw['origin']).length
# cravada a lâmina nivela (o atacante ergue a empunhadura, alavancando no peito): inclinada até o fim, a mão
# descia com a vítima ajoelhando e saía do alcance na arrancada
B_V_PLANA = Vector((-0.16, 1.0, 0.0)).normalized()
B_LOCAL_PLANA = q_imp.inverted() @ B_V_PLANA
E_LOCAL_PLANA = q_imp.inverted() @ B_V_PLANA.cross(UPV).normalized()


def depth_at(f):
    if f <= F_CHAMBER:
        return -APPROACH
    # Hermite com a MESMA velocidade no toque: as curvas antigas davam 7,8 -> 35,8 cm/quadro em 7->8 (braço quebrava)
    if f <= F_IMPACT:
        T = F_IMPACT - F_CHAMBER
        t = (f - F_CHAMBER) / T
        return -APPROACH + APPROACH * (-2 * t ** 3 + 3 * t * t) + V_TOQUE * T * (t ** 3 - t * t)
    if f <= F_DEEP:
        T = F_DEEP - F_IMPACT
        t = (f - F_IMPACT) / T
        return V_TOQUE * T * (t ** 3 - 2 * t * t + t) + DEPTH * (-2 * t ** 3 + 3 * t * t)
    full = DEPTH + GRIND
    if f <= F_PULL0:
        return DEPTH + GRIND * smooth((f - F_DEEP) / (F_PULL0 - F_DEEP))
    t = (f - F_PULL0) / (F_OUT - F_PULL0)
    # arrancada: parte do repouso e SAI do peito ainda em movimento (derivada 1 em t=1), emendando no arco de depois
    s = t * t * (2 - t)
    return full + (-0.10 - full) * s if t <= 1 else -0.10 - (f - F_OUT) * 0.08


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
    k = smooth(min(max((f - F_DEEP) / (F_PULL0 - 4 - F_DEEP), 0.0), 1.0))
    B = (q @ B_LOCAL.lerp(B_LOCAL_PLANA, k)).normalized()
    E = (q @ E_LOCAL.lerp(E_LOCAL_PLANA, k)).normalized()
    tip = p + B * depth_at(f)
    pivot = tip - B * L_TIP
    return v2a_p(pivot), v2a_d(B), v2a_d(E), v2a_p(tip)


# ------------------------------------------------------------------------- ATACANTE
ankA = rig_a.h0['Ankle_L'].z
AS = guard(ankA)

pivO, BO, EO, _ = attached_sword(F_PULL0)  # direção em que a mão solta a lâmina
heelR2, pitR2 = heel_up_ankle(rig_a, 'R', (-0.21, 0.12), -30, 40)
AC = {
    # enrola rápido (peso atrás), entra com passo longo e crava no q7; o peso empurra até o fundo e o corpo
    # acompanha a vítima para baixo; arranca girando para a direita e fica na pose de zanshin; volta à guarda
    'hips': [(3, (0, 0.04, 0.82)), (5, (0, 0.02, 0.80)), (F_IMPACT, (0, 0.0, 0.77), 'in'), (F_DEEP, (0, -0.15, 0.72)),
             (17, (0, -0.19, 0.66)), (23, (0, -0.20, 0.61)), (F_PULL0, (0, -0.19, 0.61)), (F_OUT, (0, -0.13, 0.66)),
             (36, (0, -0.06, 0.73)), (46, (0, -0.05, 0.75)), (56, (0, -0.06, 0.80)), (66, (0, -0.03, 0.84)),
             (A_END, AS['hips'])],
    'pel': [(3, (-20, -2, 0)), (5, (-24, -2, 0)), (F_IMPACT, (-6, 6, 0)), (F_DEEP, (14, 14, 0)), (18, (14, 20, 0)),
            (26, (12, 22, 0)), (F_PULL0 + 1, (16, 20, 0)), (F_OUT, (-10, 8, 0)), (35, (-30, 4, 0)), (42, (-28, 4, 0)),
            (50, (-20, 4, 0)), (64, (0, 4, 0)), (A_END, AS['pel'])],
    'spine': [(3, (-26, -4, 2)), (5, (-28, -4, 2)), (F_IMPACT, (-10, 6, -2)), (F_DEEP, (16, 18, -2)), (18, (16, 26, -2)),
              (26, (14, 28, 0)), (F_PULL0 + 1, (18, 24, 0)), (F_OUT, (-12, 10, 2)), (35, (-34, 4, 4)), (42, (-30, 6, 2)),
              (50, (-22, 6, 0)), (64, (-8, 6, 0)), (A_END, AS['spine'])],
    # a cabeça contra-gira e fica na vítima o tempo todo (atrasa o tronco 1-2 quadros)
    'neck': [(4, (28, -2, 0)), (6, (30, -2, 0)), (F_IMPACT + 1, (10, -6, 0)), (F_DEEP + 1, (-16, -14, 0)),
             (19, (-16, -18, 0)), (27, (-14, -22, 0)), (F_OUT + 1, (12, -10, 0)), (36, (26, -4, 0)), (46, (24, 0, 0)),
             (64, (6, -6, 0)), (A_END, AS['neck'])],
    'clavR': [(3, (2, -6)), (F_IMPACT, (2, -2)), (F_DEEP, (2, 0)), (F_OUT, (2, -4)), (37, (0, 0)), (A_END, AS['clavR'])],
    'footL.pos': [(3, (0.17, -0.12, ankA + 0.03)), (5, (0.19, -0.28, ankA + 0.09)), (F_IMPACT, (0.20, -0.44, ankA), 'in'),
                  (48, (0.20, -0.44, ankA)), (51, (0.19, -0.28, ankA + 0.07)), (54, (0.17, -0.10, ankA))],
    'footL.pitch': [(3, 4.0), (5, 10.0), (F_IMPACT, 0.0), (48, 0.0), (51, 5.0), (54, 0.0)],
    'footR.pos': [(F_IMPACT, AS['footR']['pos']), (F_DEEP, heelR2), (F_PULL0, heelR2), (F_OUT + 2, AS['footR']['pos'])],
    'footR.pitch': [(F_IMPACT, 0.0), (F_DEEP, pitR2), (F_PULL0, pitR2), (F_OUT + 2, 0.0)],
    # zanshin com o cotovelo meio dobrado: com a mão 12 cm mais à frente o braço travava esticado no q37
    # espada fora do peito: arco largo para a direita e para baixo (tira o sangue), zanshin, volta à guarda
    'armR.grip': [(2, AS['armR']['grip']), (F_OUT, V(-0.36, -0.34, 0.90)), (35, (-0.44, -0.16, 0.92)),
                  (44, (-0.45, -0.14, 0.90)), (56, (-0.40, -0.10, 0.92)), (70, AS['armR']['grip'])],
    # lâmina sacudida para baixo e para a frente (ponta perto do chão, como no Elden Ring); para trás o antebraço
    # torcia além do limite (Right Forearm Twist 2,1)
    'armR.blade': [(2, AS['armR']['blade']), (F_OUT, BO), (36, AS['armR']['blade'].lerp(V(-0.30, -0.80, -0.52), 0.55)), (44, AS['armR']['blade'].lerp(V(-0.30, -0.80, -0.52), 0.5)),
                   (56, AS['armR']['blade'].lerp(V(-0.30, -0.80, -0.52), 0.3)), (70, AS['armR']['blade'])],
}
clip_a = ChannelClip(AS, AC)


def _deg(q):
    return math.degrees(2 * math.acos(min(1.0, abs(q.w))))


# cotovelo fora do tronco, mas sem abrir em "asa": com 0,20 m e polo quase lateral, no jogo o cotovelo ficava
# aberto para o lado e para cima. Agora 10..20 cm para fora e abaixo do ombro, polo para baixo/trás.
ELBOW_OUT = 0.05             # afastamento lateral mínimo do cotovelo em relação ao ombro (m)
ELBOW_OUT_MAX = 0.24         # afastamento máximo (acima disso vira asa)
ELBOW_DROP = 0.20            # cotovelo pelo menos isto abaixo do ombro (m)
ELBOW_POLE = V(-0.35, 0.55, -0.75).normalized()
POLE_CRAVADO = V(-0.85, 0.45, -0.25).normalized()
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
                                 + (max(0, el.x + ELBOW_OUT) / 0.05) ** 2 + (max(0, -el.x - ELBOW_OUT_MAX) / 0.05) ** 2
                                 + (max(0, el.z + ELBOW_DROP) / 0.05) ** 2 + (miss / 0.02) ** 2)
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


# BRAÇO DO ESCUDO: a guarda do jogo (Assets/Art/Animations/Player/Shield/Shield_Guard_L.anim, ver ShieldPoseBuilder.cs)
# tem o antebraço deitado na frente do peito, passado nas alças. O escudo do Blender não tem o pivô novo do prefab,
# então mirar pelo centro do escudo dava, no jogo, cotovelo 32 cm abaixo do ombro e antebraço inclinado (escudo torto
# e baixo). Aqui a MÃO segue a guarda do jogo presa ao peito (medida na Unity, ombro -> punho/cotovelo), com empurrão
# leve no empurrão da cravada. Do q0 ao fim (o parry dispara com o escudo erguido nessa guarda; Parry_01 e Parry_Land_01
# usam a mesma pose do braço esquerdo: build_parry_jogador.py lê o q0 deste clipe).
SH_HAND = V(0.055, -0.256, -0.056)          # punho em relação ao ombro esquerdo (tronco em repouso)
SH_AIM = V(-0.898, -0.430, 0.093)           # antebraço: cruza o peito para a direita e para a frente
SH_POLE = V(0.299, -0.140, -0.082)          # cotovelo para fora, um pouco à frente e abaixo
SH_ROLL = -40.0                             # giro da mão em torno do antebraço: face do escudo como na guarda
SH_BACK = Quaternion(SH_AIM.normalized(), math.radians(SH_ROLL)) @ V(0.0, 0.0, 1.0)  # dorso da mão
SH_PUSH = Track([(0, 0.0), (F_IMPACT, 0.0), (F_DEEP, 0.05), (F_PULL0, 0.05), (F_OUT + 3, 0.0), (A_END, 0.0)])
SH_LIFT = Track([(0, 0.0), (A_END, 0.0)])


def shield_hold(cs):
    for f in range(A_END + 1):
        c = cs[f][0]
        D, hips, out = kit_a.build(c)
        qc = D['Spine_03']
        S = rig_a.head_of(D, hips, 'Shoulder_L')
        wrist = S + qc @ (SH_HAND + V(0, -SH_PUSH(f), SH_LIFT(f)))
        aim, back, pole = qc @ SH_AIM, qc @ SH_BACK, qc @ SH_POLE
        c['armL'] = dict(wrist=wrist, aim=aim, back=back, pole=pole)


# ------------------------------------------------------------------ MOCAP (Elden Ring)
# Quadril e tronco vêm do mocap do riposte de espada reta do Elden Ring (tomada de costas, RGB MoCap / GEM-X;
# ver ArtSource/ParryRiposte/mocap). Só quadril, coluna, cabeça e clavículas: o braço da espada continua preso à
# vítima, o do escudo ao peito e os pés procedurais (no mocap os pés flutuam 10-30 cm).
MOCAP_FBX = ROOT / 'ArtSource/ParryRiposte/mocap/er_riposte_costas_gemx.fbx'
MOCAP_MAP = {'Hips': 'Hips', 'Spine1': 'Spine_01', 'Spine2': 'Spine_02', 'Chest': 'Spine_03', 'Neck1': 'Neck',
             'Head': 'Head'}   # clavículas do GEM-X passavam do limite na Unity (Right Shoulder Front-Back 2,0)
# nosso quadro -> quadro do mocap (0 = 2,0 s da tomada): fim da aproximação (22), agacha e crava (33), segura sobre a
# vítima (40..100); depois do quadro 120 o GEM-X passa a seguir a vítima
MOCAP_WARP = Track([(0, 22.0), (4, 28.0), (F_IMPACT, 33.0), (F_DEEP, 40.0), (F_PULL0, 100.0), (F_OUT + 5, 112.0),
                    (A_END, 112.0)], mode='lin')
MOCAP_W = Track([(0, 0.0), (3, 1.0), (F_PULL0, 1.0), (F_OUT + 5, 0.0)])
MOCAP_SCALE = 0.955          # quadril do Synty (0,876 m) / do mocap (0,917 m)


def _load_mocap():
    md = MocapDeltas(MOCAP_FBX, list(MOCAP_MAP), ref_frame=MOCAP_WARP(0) + 1.0)   # quadros do FBX começam em 1
    sc = bpy.context.scene

    def hips_at(m):
        i = math.floor(m + 1.0)
        sc.frame_set(i, subframe=m + 1.0 - i)
        return (md.arm.matrix_world @ md.arm.pose.bones['Hips'].head).copy()

    # direção da caminhada até a vítima vira a frente do atacante (-Y)
    walk = hips_at(MOCAP_WARP(0)) - hips_at(0.0)
    walk.z = 0
    Rh = walk.normalized().rotation_difference(Vector((0, -1, 0)))
    h_ref = hips_at(MOCAP_WARP(0))
    out = {}
    for f in range(A_END + 1):
        m = MOCAP_WARP(f)
        # média gaussiana em +-1,5 quadro do mocap: o GEM-X treme de um quadro para o outro
        acc_q, acc_h, ws = {}, Vector((0, 0, 0)), 0.0
        for k in range(-2, 3):
            mk = m + k * 0.75
            wk = math.exp(-(k * k) / 2.0)
            d = md.delta(mk + 1.0)
            for b, q in d.items():
                q = q.copy()
                if b in acc_q:
                    if acc_q[b].dot(q) < 0:
                        q.negate()
                    acc_q[b] = acc_q[b] + q * wk
                else:
                    acc_q[b] = q * wk
            acc_h += hips_at(mk) * wk
            ws += wk
        dq = {MOCAP_MAP[b]: (Rh @ q.normalized() @ Rh.inverted()).normalized() for b, q in acc_q.items()}
        hp = V(AS['hips']) + Rh @ ((acc_h / ws - h_ref) * MOCAP_SCALE)
        out[f] = (hp, dq)
    act = md.action
    md.remove()
    bpy.data.actions.remove(act)
    sc.frame_set(0)
    return out


MOCAP = _load_mocap()


def _calma_retencao(mc, sigma=4.0):
    # o mocap do ER mergulha o tronco 8°->37° em 3 quadros no meio da retenção (q20-23: ombro cai 25 cm, punho
    # vira 50°, "segunda empurrada"). Suaviza no tempo e reduz o resto em F_DEEP..F_PULL0; fora disso, intacto.
    out = dict(mc)
    for f in range(F_DEEP - 4, F_PULL0 + 5):
        hp, dq = mc[f]
        novo = {}
        for b, q0 in dq.items():
            acc, ws = Quaternion((0, 0, 0, 0)), 0.0
            for d in range(-8, 9):
                q = mc[min(max(f + d, 0), A_END)][1][b].copy()
                if q.dot(q0) < 0:
                    q.negate()
                w = math.exp(-(d * d) / (2 * sigma ** 2))
                acc = Quaternion((acc.w + q.w * w, acc.x + q.x * w, acc.y + q.y * w, acc.z + q.z * w))
                ws += w
            acc.normalize()
            k = smooth(min(1.0, (f - F_DEEP + 4) / 4.0)) * smooth(min(1.0, (F_PULL0 + 4 - f) / 4.0))
            novo[b] = q0.slerp(Quaternion().slerp(acc, 0.55), k)
        out[f] = (hp, novo)
    return out


MOCAP = _calma_retencao(MOCAP)


def mocap_layer(f, c):
    """Mistura o quadril do mocap e troca o tronco procedural pela guarda + deltas do mocap (peso MOCAP_W)."""
    w = MOCAP_W(f)
    if w <= 0:
        return c
    hp, dq = MOCAP[f]
    # altura do quadril fica a procedural: vista de costas o GEM-X erra a altura (0,9 m de pé na sustentação) e a mão
    # não alcançava a lâmina na vítima ajoelhada
    hp = V((hp.x, hp.y, c['hips'][2]))
    c['hips'] = V(c['hips']).lerp(hp, w)
    for k in ('pel', 'spine', 'neck'):
        if k in c and k in AS:
            c[k] = V(c[k]).lerp(V(AS[k]), w)
    dq = dict(dq)
    # clavículas seguem o peito do mocap (as do GEM-X são ruidosas; sem isto ficavam paradas e o ombro torcia)
    dq['Clavicle_L'] = dq['Clavicle_R'] = dq['Spine_03']
    c['addq'] = {n: Quaternion().slerp(q, w) for n, q in dq.items()}
    return c


# recua o quadril no toque e avança na cravada (+y = para trás): o mocap só andava 9 cm e o braço fazia tudo
LUNGE = Track([(2, 0.0), (F_CHAMBER, 0.04), (F_IMPACT, 0.08), (F_DEEP, -0.06), (20, -0.12), (F_PULL0, -0.16), (F_OUT + 6, 0.0)])


def solve_attacker():
    frames = {}
    worst = (0.0, -1)
    cs = {}
    for f in range(A_END + 1):
        c = mocap_layer(f, clip_a.at(f))
        c['hips'] = V(c['hips']) + V((0, LUNGE(f), 0))
        # peso do encaixe: sobe de 1 a F_CHAMBER (entrada relâmpago), mantém até F_OUT, solta em 5 quadros
        if f <= 1:
            w = 0.0
        elif f <= F_CHAMBER:
            w = smooth((f - 1) / (F_CHAMBER - 1.0))
        elif f <= F_PULL0:
            w = 1.0
        else:
            # a arrancada sai do alcance do braço se a mão seguir a lâmina até a ponta sair: solta já ao puxar
            w = 1.0 - smooth(min(1.0, (f - F_PULL0) / 5.0))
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
    for f in range(F_OUT, F_OUT + 16):
        ramp = smooth(min(1.0, (f - F_OUT + 1) / 4.0))
        r = cs[f][0]['armR']
        for k in ('grip', 'blade', 'edge'):
            acc, ws = Vector((0, 0, 0)), 0.0
            for d in range(-5, 6):
                g = min(max(f + d, F_OUT - 2), F_OUT + 19)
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
        # na arrancada o cotovelo saía de "para fora" para "para trás" num quadro (q31-32): vira devagar até q40
        pole = POLE_CRAVADO.lerp(ELBOW_POLE, smooth(min(max((f - F_PULL0) / 12.0, 0.0), 1.0))).normalized()
        c['armR']['pole'] = c['armR']['pole'].normalized().lerp(pole, ramp)

    shield_hold(cs)

    for f in range(A_END + 1):
        c, w = cs[f]
        D, hips, out = kit_a.build(c)
        if w > 0.999:
            err = (out['pivotR'] - attached_sword(f)[0]).length
            if err > 0.01:
                print('  alcance f%d erro %.3f' % (f, err))
            if err > worst[0]:
                worst = (err, f)
        gap = (out['pivotR'] - c['armR']['grip']).length
        if gap > 0.03:
            print('  mão fora do alcance f%d %.3f' % (f, gap))
        frames[f] = (c, D, hips, out)
    print('ATACANTE erro máx. do encaixe da lâmina: %.4f m no quadro %d' % worst)

    # ALCANCE: em 32..35 o tronco avança no empurrão e a mão (que recua com a lâmina) sai do alcance; o IK
    # corta e a mão é arrastada pelo ombro (pico de velocidade em 33). Suaviza a trajetória ALCANÇADA e refaz.
    for _ in range(3):
        P = {f: frames[f][3]['pivotR'].copy() for f in frames}
        for f in range(F_OUT, F_OUT + 16):
            acc, ws = Vector((0, 0, 0)), 0.0
            for d in range(-4, 5):
                g = min(max(f + d, F_OUT - 2), F_OUT + 19)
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
# chaves autoradas para a pose deitada antiga: deslocadas junto com ela (S_END)
g_keys = [g_keys[0]] + [(k[0], shifted(k[1], S_END)) + tuple(k[2:]) for k in g_keys[1:]]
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
    if '--only-player' not in ARGS:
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
    render_strip([0, 3, 5, 7, 9, 11, 16, 22], [cam_side, cam_34], RENDER_DIR / 'riposte_par_a.png')
    render_strip([26, 29, 31, 33, 36, 41, 48, 66], [cam_side, cam_34], RENDER_DIR / 'riposte_par_b.png')
    render_strip([4, 7, 11, 20, 28, 31], [cam_close], RENDER_DIR / 'riposte_contato.png')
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
