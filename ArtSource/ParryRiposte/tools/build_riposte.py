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
from pr_pose import Kit, KeyClip, ground_ankle, heel_up_ankle, shifted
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
DEPTH = 0.36                 # quanto a ponta entra além do ponto de entrada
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
clip_v = KeyClip(v_keys)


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


# direção da lâmina no impacto (espaço da vítima): de frente-esquerda para trás, subindo um pouco
B_V = Vector((-0.10, 1.0, 0.16)).normalized()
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
    return DEPTH + (-0.10 - DEPTH) * smooth(t) if t <= 1 else -0.10 - (f - F_OUT) * 0.06


def attached_sword(f):
    """Pivot/lâmina do atacante (espaço do atacante) presos ao peito da vítima."""
    q, p = victim_chest(min(max(f, 4), F_PULL0))
    if f < F_IMPACT:
        q, p = q_imp, victim_chest(f)[1]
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
    (F_DEEP, dict(hips=V(0, -0.22, 0.795), pel=(14, 6, 0), spine=(14, 6, 0), neck=(-20, -4, 0),
                  footL=dict(pos=V(0.20, -0.40, ankA), pitch=0),
                  footR=dict(pos=heelR, pitch=pitR)), 'out'),
    (F_PULL0, dict(hips=V(0, -0.22, 0.79), pel=(12, 6, 0), spine=(10, 6, 0), neck=(-18, -4, 0),
                   armL=dict(grip=V(0.34, -0.30, 1.05), normal=V(0.35, -0.9, 0.0)))),
    (F_OUT, dict(hips=V(0, -0.17, 0.80), pel=(-8, 4, 0), spine=(-14, 4, 0), neck=(18, -4, 0), clavR=(3, -8),
                 armL=dict(grip=V(0.30, -0.36, 1.10), normal=V(0.3, -0.95, 0.0))), 'snap'),
    # escudo empurra o ombro direito da vítima enquanto a espada é arrancada
    (F_BASH, dict(hips=V(0, -0.28, 0.80), pel=(24, 8, 0), spine=(18, 10, 0), neck=(-30, -4, 0), clavL=(4, 12),
                  armL=dict(grip=V(0.10, -0.74, 1.22), normal=V(-0.05, -1, 0.05), pole=V(0.8, 0.3, -0.5)),
                  armR=dict(grip=V(-0.38, -0.12, 0.98), blade=V(-0.35, -0.90, 0.05), edge=V(0, 0, 1), pole=V(-0.6, 0.6, -0.3))), 'snap'),
    (F_BASH + 2, dict(hips=V(0, -0.26, 0.81), pel=(14, 6, 0), spine=(8, 8, 0), neck=(-14, -4, 0),
                     armL=dict(grip=V(0.18, -0.62, 1.15)))),
    # floreio: sacode a lâmina para o lado e para baixo
    (41, dict(pel=(-10, 5, 0), spine=(-14, 8, 0), neck=(16, -4, 0),
              armR=dict(grip=V(-0.52, -0.34, 0.98), blade=V(-0.70, -0.55, -0.45), edge=V(0, 0, 1), pole=V(-0.6, 0.6, -0.4)),
              armL=dict(grip=V(0.24, -0.38, 1.06), normal=V(0.25, -0.95, 0.1), pole=V(0.7, 0.5, -0.4))), 'snap'),
    # recua o pé esquerdo e volta à guarda
    (45, dict(footL=dict(pos=V(0.18, -0.26, ankA + 0.07), pitch=5), hips=V(0, -0.16, 0.83),
              footR=dict(pos=V(-0.20, 0.14, ankA), pitch=0))),
    (48, dict(footL=dict(pos=V(0.17, -0.10, ankA), pitch=0), hips=V(0, -0.04, 0.84), pel=(4, 4, 0), spine=(-6, 6, 0),
              neck=(2, -6, 0)), 'out'),
    (A_END, AS),
]
clip_a = KeyClip(a_keys)


def solve_attacker():
    frames = {}
    worst = (0.0, -1)
    for f in range(A_END + 1):
        c = clip_a.at(f)
        # peso do encaixe: 0 antes de 4, sobe até 1 em 7..8, mantém até F_OUT, solta até F_OUT+4
        if f <= 4:
            w = 0.0
        elif f <= 8:
            w = smooth((f - 4) / 4.0)
        elif f <= F_OUT:
            w = 1.0
        else:
            w = 1.0 - smooth((f - F_OUT) / 3.0)
        if w > 0:
            piv, B, E, tip = attached_sword(f)
            r = c['armR']
            r['grip'] = r['grip'].lerp(piv, w)
            r['blade'] = r['blade'].lerp(B, w)
            r['edge'] = r['edge'].lerp(E, w)
        D, hips, out = kit_a.build(c)
        if w > 0.999:
            err = (out['pivotR'] - attached_sword(f)[0]).length
            if err > 0.01:
                print('  alcance f%d erro %.3f' % (f, err))
            if err > worst[0]:
                worst = (err, f)
        frames[f] = (c, D, hips, out)
    print('ATACANTE erro máx. do encaixe da lâmina: %.4f m no quadro %d' % worst)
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
