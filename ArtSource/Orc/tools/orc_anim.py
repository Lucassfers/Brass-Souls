# Linha do tempo das ações start_idle_01 (loop) e start_01 (intro do boss), 30 fps.
# Requer orc_core.py executado no mesmo namespace (evaluate, Track, make_action, H, LIMB_REST...).
import math, bpy
from mathutils import Vector, Quaternion

FPS = 30
IDLE_LEN = 150                       # 5 s por respiração
F0 = H["foot.l"]; F0r = H["foot.r"]
KNEE_UP_L, KNEE_UP_R = (0.5, 0.8, 0.3), (-0.5, 0.8, 0.3)
KNEE_FWD_L, KNEE_FWD_R = tuple(LIMB_REST["leg_l"]["f0"]), tuple(LIMB_REST["leg_r"]["f0"])
ELB_REST_L, ELB_REST_R = tuple(LIMB_REST["arm_l"]["f0"]), tuple(LIMB_REST["arm_r"]["f0"])
LH_REST = tuple(H["hand.l"] - H["arm_stretch.l"])

# ---------------- poses-chave completas ----------------
SLEEP = dict(
    hip_pos=(0, -58.5, -7), hip_rot=(-38, 0, 0),
    sp1=(32, 0, 0), sp2=(33, 0, 0), sp3=(16, 0, -2), neck=(24, -3, 4), head=(26, -5, 8),
    clav_l=(-5, 10), clav_r=(-3, 8),
    axe_rot=(92, 0, -15), axe_grip=(-65, 38, 30), axe_contact=1.0, axe_auto=0.0, axe_carry=0.0,
    rh_knee=0.0, rh_knee_off=(-2, 15, 6),
    lh_w=0.0, lh_slide=-27.0, lh_pos=LH_REST, lh_rel=(0, 0, -40), lh_knee=1.0, lh_knee_off=(-7.1, 5, 22.5),
    elbow_l=(0.6, -0.4, -1), elbow_r=(-0.6, -0.4, -1), elbow_auto_l=1.0, elbow_auto_r=1.0,
    foot_l=(42, 18.24, 44), foot_r=(-42, 18.24, 44), footrot_l=(-22, 12, 0), footrot_r=(-22, -12, 0),
    toe_l=-22.0, toe_r=-22.0, lift_l=0.0, lift_r=0.0,
    knee_l=KNEE_UP_L, knee_r=KNEE_UP_R,
    breath_amp=1.0, tremble=0.0, nat_dev=35.0, rh_nat=1.0, nat_err=12.0,
)
REST = dict(
    hip_pos=(0, 0, 0), hip_rot=(0, 0, 0),
    sp1=(0, 0, 0), sp2=(0, 0, 0), sp3=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0),
    clav_l=(0, 0), clav_r=(0, 0),
    axe_rot=AXE_REST_ROT, axe_grip=tuple(GRIP0), axe_contact=0.0, axe_auto=0.0, axe_carry=1.0,
    rh_knee=0.0, rh_knee_off=(-2, 15, 6),
    lh_w=0.0, lh_slide=-27.0, lh_pos=LH_REST, lh_rel=(0, 0, 0), lh_knee=0.0, lh_knee_off=(-7.1, 5, 22.5),
    elbow_l=ELB_REST_L, elbow_r=ELB_REST_R, elbow_auto_l=0.0, elbow_auto_r=0.0,
    foot_l=tuple(F0), foot_r=tuple(F0r), footrot_l=(0, 0, 0), footrot_r=(0, 0, 0),
    toe_l=0.0, toe_r=0.0, lift_l=0.0, lift_r=0.0,
    knee_l=KNEE_FWD_L, knee_r=KNEE_FWD_R,
    breath_amp=0.0, tremble=0.0, nat_dev=35.0, rh_nat=1.0, nat_err=12.0,
)

# pose final = frame 0 real do idle de combate (convertida em parâmetros do solver)
import json, os
TARGET = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), "tools", "target_battle_idle_f0.json")))
BATTLE = dict(REST)
BATTLE.update(controls_from_pose(TARGET["quat"], TARGET["root_loc"]))
BATTLE.update(axe_carry=0.0, axe_auto=0.0, elbow_auto_l=0.0, elbow_auto_r=0.0, axe_chest=0.0)
for _d in (SLEEP, REST):
    _d.update(axe_chest=0.0, axe_grip_c=BATTLE["axe_grip_c"], axe_q_c=BATTLE["axe_q_c"])
TARGET_Q = {n: Quaternion(q) for n, q in TARGET["quat"].items()}
TARGET_LOC = Vector(TARGET["root_loc"])
END_BLEND = 12                       # últimos frames: mistura por osso até a pose exata
# Os clipes do orc na Unity usam Root XZ 'Center of Mass' (sem bake); estes usam bake 'Original' para os pés
# não deslizarem. Este deslocamento horizontal constante (medido na Unity) faz o último frame do start_01
# coincidir com o frame 0 do idle de combate como a Unity o exibe.
ROOT_SHIFT = Vector((6.558, 0.0, -3.555))

# ---------------- camadas procedurais ----------------
def _smooth(a, b, t):
    t = max(0.0, min(1.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)

def breath(phase):
    """Respiração de sono: inspira 0-42%, expira 42-90%, pausa no fim. 0 = expirado."""
    p = phase % 1.0
    return _smooth(0.0, 0.42, p) if p < 0.42 else 1.0 - _smooth(0.42, 0.90, p)

def add(P, k, d):
    P[k] = [a + b for a, b in zip(P[k], d)]

def apply_breath(P, fr, amp):
    if amp <= 0.0: return
    ph = (fr - 1) / IDLE_LEN
    b = breath(ph) * amp
    s1 = math.sin(2 * math.pi * ph); s2 = math.sin(2 * math.pi * ph + 1.3)
    add(P, "sp1", (-0.8 * b, 0, 0)); add(P, "sp2", (-2.4 * b, 0, 0)); add(P, "sp3", (-1.4 * b, 0, 0))
    add(P, "hip_rot", (-0.6 * b, 0, 0))
    add(P, "clav_l", (2.2 * b, -0.8 * b)); add(P, "clav_r", (2.2 * b, -0.8 * b))
    add(P, "neck", (-0.8 * b, 0.6 * s1 * amp, 0))
    add(P, "head", (-1.0 * b + 0.6 * s2 * amp, 1.0 * s1 * amp, 0.7 * s2 * amp))
    add(P, "lh_rel", (0, 0, 2.0 * math.sin(2 * math.pi * ph - 0.8) * amp))

def apply_tremble(P, fr, a):
    if a <= 0.0: return
    t = fr / FPS
    n1 = math.sin(2 * math.pi * 5.3 * t) * 0.65 + math.sin(2 * math.pi * 8.1 * t + 1.1) * 0.35
    n2 = math.sin(2 * math.pi * 4.7 * t + 2.0) * 0.6 + math.sin(2 * math.pi * 7.6 * t + 0.4) * 0.4
    add(P, "sp2", (a * n1, 0, a * 0.5 * n2)); add(P, "sp3", (a * 0.7 * n2, 0, 0))
    add(P, "neck", (a * 0.8 * n2, a * 0.6 * n1, 0)); add(P, "head", (a * n1, 0, a * 0.6 * n2))
    add(P, "clav_l", (a * 0.8 * n2, 0)); add(P, "clav_r", (a * 0.8 * n1, 0))

# ---------------- construção de trilhas ----------------
def build_tracks(keys):
    params = {}
    for fr, d in keys:
        dm = d.get("_m", "S")
        for k, v in d.items():
            if k.startswith("_"): continue
            name, _, mode = k.partition("@")
            params.setdefault(name, {})[fr] = (fr, v, mode or dm)   # mesmo frame: a última definição vence
    return {n: Track(list(ks.values())) for n, ks in params.items()}

def sample(tracks, fr):
    return {n: tr(fr) for n, tr in tracks.items()}

# ======================================================================================
# start_idle_01
# ======================================================================================
def pose_idle(fr):
    P = {k: (list(v) if isinstance(v, tuple) else v) for k, v in SLEEP.items()}
    apply_breath(P, fr, 1.0)
    q, loc, info = evaluate(P)
    return q, loc + ROOT_SHIFT, info

# ======================================================================================
# start_01
# ======================================================================================
END = 560
STRIKES = (306, 349, 399)            # frames de impacto

K = []
def key(fr, **d): K.append((fr, d))

key(1, **SLEEP)

# ---- Fase 1: despertar irritado -----------------------------------------------------
key(26, breath_amp=1.0)
key(40, breath_amp=0.0)
key(32, sp2=(33, 0, 0), sp3=(16, 0, -2), head=(26, -5, 8), clav_l=(-5, 10), clav_r=(-3, 8))
key(37, _m="O", sp2=(29, 0, 0), sp3=(13, 0, -1), head=(17, -3, 5), clav_l=(3, 12), clav_r=(5, 10))       # espasmo / ronco
key(52, sp2=(31.5, 0, 0), sp3=(15, 0, -2), head=(23, -4, 7), clav_l=(-3, 10), clav_r=(-1, 8))
key(60, neck=(24, -3, 4), sp1=(32, 0, 0), hip_rot=(-38, 0, 0), lh_rel=(0, 0, -40), axe_rot=(92, 0, -15))
key(64, head=(23, -4, 7))
key(92, _m="IO", neck=(6, -2, 1), sp1=(27, 0, 0), hip_rot=(-35, 0, 0), sp3=(11, 0, 0))
key(96, head=(-6, -2, 1), sp2=(25, 0, 0), clav_l=(4, 6), clav_r=(5, 6))                                   # encara o invasor
key(100, lh_rel=(0, 0, -8), axe_rot=(92, 0, -9))
key(122, axe_rot=(90, -8, -12))                                                            # punhos se fecham
key(103, head=(-9, 6, 3), neck=(4, 3, 2), sp2=(21, 0, 0))                                                    # inspira, irritado
key(108, head=(-4, -7, -2), neck=(6, -4, -1))
key(113, head=(-7, 3, 1), neck=(5, 1, 0), sp2=(26, 0, 0), clav_l=(2, 6), clav_r=(3, 6))                   # bufa
key(118, head=(-5, 0, 0), neck=(6, 0, 0), sp1=(27, 0, 0), sp3=(11, 0, 0), hip_rot=(-35, 0, 0))

# ---- Fase 2: levantamento pesado ----------------------------------------------------
# pés recolhidos (um de cada vez)
key(120, foot_r=(-42, 18.24, 44), footrot_r=(-22, -12, 0), toe_r=-22.0, lift_r=0.0)
key(126, foot_r=(-40, 18.24, 32), footrot_r=(-6, -10, 0), toe_r=-4.0, lift_r=7.0)
key(132, _m="O", foot_r=(-36, 18.24, 18), footrot_r=(0, -8, 0), toe_r=0.0, lift_r=0.0)
key(128, foot_l=(42, 18.24, 44), footrot_l=(-22, 12, 0), toe_l=-22.0, lift_l=0.0)
key(134, foot_l=(40, 18.24, 32), footrot_l=(-6, 10, 0), toe_l=-4.0, lift_l=7.0)
key(140, _m="O", foot_l=(36, 18.24, 18), footrot_l=(0, 8, 0), toe_l=0.0, lift_l=0.0)
# inclina: a mão esquerda segue apoiada à frente do joelho (cotovelo ~85°, sem dobrar o braço todo)
key(122, lh_knee_off=(-7.1, 5, 22.5), lh_rel=(0, 0, -8), axe_grip=(-65, 38, 30))
key(140, lh_knee_off=(-7.1, 5, 22.5), lh_rel=(25, 0, 0))
key(176, lh_knee_off=(-8, 9, 14))
key(134, hip_pos=(0, -58.5, -6), hip_rot=(-33, 0, 0), sp1=(32, 0, 0), sp2=(30, 0, 0), sp3=(15, 0, 0),
    neck=(10, 0, 0), head=(6, 0, 0), knee_l=KNEE_UP_L, knee_r=KNEE_UP_R, elbow_l=(1, 0.1, -0.3), elbow_r=(-1, 0.1, -0.3))
key(150, hip_pos=(0, -54, 4), hip_rot=(-24, 0, 0), sp1=(38, 0, 0), sp2=(34, 0, 0), sp3=(16, 0, 0),
    neck=(16, 0, 0), head=(10, 0, 0), clav_l=(6, 8), clav_r=(7, 8))                                           # balança para a frente
key(164, _m="IO", hip_pos=(0, -44, 9), hip_rot=(-18, 0, 0), sp1=(37, 0, 0), sp2=(30, 0, 0), sp3=(14, 0, 0),
    neck=(12, 0, 0), head=(4, 0, 0), knee_l=(0.45, 0.4, 0.8), knee_r=(-0.45, 0.4, 0.8),
    elbow_l=(0.9, 0.0, -0.6), elbow_r=(-0.9, 0.0, -0.6))                                                      # sai do chão
key(170, clav_l=(9, 6), clav_r=(10, 6))
key(182, hip_pos=(0, -29, 14), hip_rot=(-10, 0, 0), sp1=(30, 0, 0), sp2=(24, 0, 0), sp3=(10, 0, 0),
    neck=(4, 0, 0), head=(-8, 0, 0), knee_l=KNEE_FWD_L, knee_r=KNEE_FWD_R)                                    # empurra os joelhos
key(188, lh_knee=1.0, lh_pos=LH_REST)
key(198, hip_pos=(0, -10, 18), hip_rot=(-2, 0, 0), sp1=(14, 0, 0), sp2=(10, 0, 0), sp3=(5, 0, 0),
    neck=(0, 0, 0), head=(-6, 0, 0), lh_knee=0.0, lh_pos=(36, -50, 14), lh_rel=(10, 0, -10),
    axe_grip=(-69, 55, 22), axe_rot=AXE_REST_ROT, elbow_l=ELB_REST_L, elbow_r=ELB_REST_R, clav_l=(4, 2), clav_r=(5, 2))
key(208, _m="O", hip_pos=(0, -2, 20), hip_rot=(3, 0, 0), sp1=(-3, 0, 0), sp2=(-6, 0, 0), sp3=(-3, 0, 0),
    neck=(-4, 0, 0), head=(-7, 0, 0), clav_l=(3, -4), clav_r=(4, -4))                                         # ergue-se por inteiro
key(218, hip_pos=(0, -5, 19), hip_rot=(0, 0, 0), sp1=(3, 0, 0), sp2=(1, 0, 0), sp3=(0, 0, 0),
    neck=(2, 0, 0), head=(-3, 0, 0), clav_l=(1, 0), clav_r=(2, 0), axe_grip=(-69, 60, 23), axe_rot=AXE_REST_ROT,
    lh_pos=(36, -52, 8), lh_rel=(0, 0, -6))

# braço direito em FK no levantar: o braço é autoral e o machado (preso à mão) acompanha.
# Bengala: a ponta do cabo fica parada no chão enquanto ele se inclina e empurra; depois ergue o machado
# e entra na pose de carregar. rh_anat = (torção, flexão, desvio) do punho; rh_swivel = giro do cotovelo.
# Valores-chave buscados para manter os músculos previstos da Unity abaixo de ~0,7.
PIVOT = (-65.37, 0.58, 32.48)                        # ponta do cabo no chão (posição do sono)
key(100, rh_fk=0.0); key(108, rh_fk=1.0); key(207, rh_fk=1.0); key(213, rh_fk=0.0)
key(104, rh_pos=(-27.23, -20.03, 35.21), rh_anat=(30.5, -14.53, 17.23), rh_swivel=15.29, rh_pivot=1.0, pivot_pt=PIVOT, axe_contact=1.0)
key(108, rh_anat=(30.5, -14.53, 17.23), rh_swivel=15.29, axe_contact=0.0)
key(116, rh_anat=(22.5, -13.75, -1.25), rh_swivel=26.25)
key(124, rh_anat=(20.0, -11.25, -7.5), rh_swivel=30.0)
key(132, rh_anat=(25.0, -10.0, -12.5), rh_swivel=30.0)
key(140, rh_anat=(33.75, -6.25, -13.75), rh_swivel=30.0)
key(148, rh_anat=(40.0, -8.75, -12.5), rh_swivel=30.0)
key(156, rh_anat=(36.25, -20.0, -15.0), rh_swivel=28.12)
key(164, rh_pos=(-25.11, -9.12, 35.2), rh_anat=(28.75, -26.25, -5.0), rh_swivel=35.62, rh_pivot=1.0)
key(174, rh_pivot=0.0)                                                                         # quadril sai do chão: ergue o machado
key(176, rh_pos=(-26.24, -15.12, 42.27), rh_anat=(22.0, -30.0, 0.0), rh_swivel=30.0)
key(186, rh_pos=(-27.06, -24.16, 40.14), rh_anat=(16.0, -24.0, 0.0), rh_swivel=22.0)
key(193, rh_pos=(-28.94, -29.38, 25.67), rh_anat=(12.0, -18.0, 0.0), rh_swivel=12.0)
key(199, rh_pos=(-30.39, -34.63, 13.83), rh_anat=(7.0, -8.0, 0.0), rh_swivel=-4.0)            # gira o machado para a frente já no alto
key(207, rh_pos=(-30.86, -52.97, 5.3), rh_anat=(3.42, -0.82, 0.07), rh_swivel=-17.32)          # = carregar

# ---- Fase 3: exibição do machado + passo de base ------------------------------------
# O orc ergue o machado com a mão direita na relação braço/machado do idle de combate (natural nesse rig),
# punho esquerdo livre e cerrado; a mão esquerda só agarra o cabo no wind-up do 1º golpe.
key(224, foot_r=(-36, 18.24, 18), footrot_r=(0, -8, 0), lift_r=0.0)
key(230, foot_r=(-38, 18.24, 2), footrot_r=(0, -14, 0), lift_r=8.0)
key(237, _m="O", foot_r=(-38, 18.24, -14), footrot_r=(0, -18, 0), lift_r=0.0)
key(226, hip_pos=(0, -6, 18), axe_grip=(-66, 64, 26), axe_rot=AXE_REST_ROT, lh_w=0.0, lh_pos=(36, -52, 8),
    lh_rel=(0, 0, -6), sp1=(4, 0, 0), sp2=(2, 0, 0), sp3=(0, 0, 0), axe_chest=0.0)
key(233, hip_pos=(0, -9, 11), sp1=(8, -8, 0), sp2=(5, -6, 0), sp3=(2, -3, 0), head=(-4, 4, 0),
    clav_r=(10, 2), lh_pos=(34, -46, 18), lh_rel=(20, 0, 0))                                                  # içamento: o ombro puxa o peso
key(240, _m="O", hip_pos=(0, -12, 8), sp1=(10, 4, 0), sp2=(-2, 4, 0), sp3=(-4, 2, 0), head=(-6, -2, 0), neck=(0, -2, 0),
    clav_l=(5, -4), clav_r=(7, -4), footrot_l=(0, 8, 0), axe_chest=1.0,
    lh_pos=BATTLE["lh_pos"], lh_rel=(25, 0, 0), elbow_l=BATTLE["elbow_l"], elbow_r=BATTLE["elbow_r"])        # machado erguido, peito aberto
key(250, sp2=(-1, 4, 0), sp3=(-3, 2, 0), clav_l=(3, -4), clav_r=(4, -4), head=(-4, -2, 0))
key(262, sp1=(14, 4, 0), sp2=(3, 3, 0), head=(4, 1, -4), neck=(4, 1, -2))                                   # inclina, encara, queixo baixo
key(272, sp2=(1, 3, 0), head=(6, 2, -6), neck=(5, 1, -3), clav_l=(3, -3), clav_r=(4, -3))
key(280, _m="O", sp2=(-4, 3, 0), sp3=(-4, 2, 0), head=(2, 1, -3), neck=(2, 0, -1), clav_l=(7, -2), clav_r=(8, -2))  # bufa
key(284, hip_pos=(0, -11, 8), sp1=(10, 4, 0), axe_chest=1.0, lh_w=0.0)
key(296, axe_chest=0.0)
# trilha autoral coerente com o modo relativo ao peito (valores absolutos equivalentes), p/ misturas suaves
key(240, axe_grip=(-46.7, 100.2, 71.3), axe_rot=(59.4, 80.2, -70.4))
key(284, axe_grip=(-50.3, 107.0, 69.8), axe_rot=(59.9, 83.7, -78.2))
key(291, axe_grip=(-28, 140, 60), axe_rot=(85, 40, -35))                                                      # meio do wind-up
key(287, lh_w=0.0)
key(298, lh_w=1.0)                                                                                             # agarra o cabo no wind-up

# ---- Fase 4: três pancadas -----------------------------------------------------------
S1, S2, S3 = STRIKES
# Pancada 1 — teste de força
key(298, hip_pos=(0, -4, 4), hip_rot=(-2, 0, 0), sp1=(-4, 0, 0), sp2=(-7, 0, 0), sp3=(-4, 0, 0),
    neck=(-2, 0, 0), head=(-8, 0, 0), clav_l=(10, 0), clav_r=(11, 0),
    axe_grip=(0, 168, 44), axe_rot=(104, 0, 0), elbow_l=(0.7, -0.5, 0.2), elbow_r=(-0.7, -0.5, 0.2))
key(301, _m="I", axe_rot=(110, 0, 0), axe_grip=(0, 172, 46), sp2=(-8, 0, 0))
key(S1 - 2, _m="L", axe_rot=(70, -12, 15), axe_grip=(-2, 132, 80), elbow_l=(0.5, -0.6, 0.4), elbow_r=(-0.5, -0.6, 0.4))
key(S1, _m="O", hip_pos=(0, -17, 0), hip_rot=(-6, 0, 0), sp1=(38, 0, 0), sp2=(20, 0, 0), sp3=(8, 0, 0),
    neck=(-4, 0, 0), head=(-8, 0, 0), clav_l=(2, 6), clav_r=(3, 6),
    axe_grip=(0, 70, 66), axe_rot=(2, -20, 30), axe_contact=1.0, elbow_l=(0.8, -0.4, 0.1), elbow_r=(-0.8, -0.4, 0.1))
key(S1 + 3, hip_pos=(0, -19, -4), sp2=(22, 0, 0), head=(-4, 0, 0), neck=(-2, 0, 0))
key(S1 + 8, axe_contact=1.0)
key(S1 + 12, axe_contact=0.0)
key(S1 + 9, hip_pos=(0, -17, -2), sp1=(34, 0, 0), sp2=(18, 0, 0), head=(-6, 0, 0), neck=(-2, 0, 0))
key(328, hip_pos=(0, -9, 6), hip_rot=(-2, 0, 0), sp1=(8, 0, 0), sp2=(6, 0, 0), sp3=(2, 0, 0), neck=(0, 0, 0), head=(-4, 0, 0),
    clav_l=(4, 0), clav_r=(5, 0), axe_grip=(-12, 112, 62), axe_rot=(50, 4, -10))
# Pancada 2 — agressividade crescente
key(342, hip_pos=(0, -4, 3), hip_rot=(-3, -6, 0), sp1=(-6, -6, 0), sp2=(-10, -8, 0), sp3=(-5, -4, 0),
    neck=(-2, 6, 0), head=(-10, 8, 0), clav_l=(12, 0), clav_r=(13, 0),
    axe_grip=(-2, 166, 44), axe_rot=(108, -10, 0), elbow_l=(0.7, -0.5, 0.2), elbow_r=(-0.7, -0.5, 0.2))
key(344, _m="I3", axe_rot=(114, -10, 0), axe_grip=(-2, 169, 46))
key(S2 - 2, _m="L", axe_rot=(70, -12, 15), axe_grip=(-2, 132, 80), elbow_l=(0.5, -0.6, 0.4), elbow_r=(-0.5, -0.6, 0.4))
key(S2, _m="O", hip_pos=(0, -21, 0), hip_rot=(-8, 3, 0), sp1=(30, 3, 0), sp2=(20, 2, 0), sp3=(8, 0, 0),
    neck=(-4, 0, 0), head=(-8, -2, 0), clav_l=(2, 8), clav_r=(3, 8),
    axe_grip=(0, 70, 66), axe_rot=(2, -20, 30), axe_contact=1.0, elbow_l=(0.8, -0.4, 0.1), elbow_r=(-0.8, -0.4, 0.1))
key(S2 + 3, hip_pos=(0, -23, -4), sp2=(23, 2, 0), head=(-2, -2, 0), neck=(0, 0, 0))
key(S2 + 6, axe_contact=1.0)
key(S2 + 10, axe_contact=0.0)
key(S2 + 8, hip_pos=(0, -20, -2), sp1=(28, 2, 0), sp2=(18, 1, 0), head=(-6, 0, 0), neck=(-2, 0, 0))
key(S2 + 12, head=(-4, 9, 2), neck=(2, 5, 0))                                                                # sacode a cabeça
key(S2 + 16, head=(-6, -7, -2), neck=(2, -4, 0))
key(366, hip_pos=(0, -9, 6), hip_rot=(-2, 0, 0), sp1=(9, 0, 0), sp2=(7, 0, 0), sp3=(2, 0, 0), neck=(0, 0, 0), head=(-5, 0, 0),
    clav_l=(5, 0), clav_r=(6, 0), axe_grip=(-12, 112, 62), axe_rot=(50, 4, -10))
# Pancada 3 — impacto máximo
key(386, _m="IO", hip_pos=(0, -4, 2), hip_rot=(-4, 0, 0), sp1=(-9, 0, 0), sp2=(-13, 0, 0), sp3=(-8, 0, 0),
    neck=(-6, 0, 0), head=(-16, 0, 0), clav_l=(16, -2), clav_r=(17, -2),
    axe_grip=(0, 171, 42), axe_rot=(112, 0, 0), elbow_l=(0.7, -0.5, 0.2), elbow_r=(-0.7, -0.5, 0.2))
key(394, _m="I3", sp2=(-15, 0, 0), axe_rot=(118, 0, 0), axe_grip=(0, 175, 44), head=(-18, 0, 0))
key(S3 - 2, _m="L", axe_rot=(70, -12, 15), axe_grip=(-4, 128, 72), elbow_l=(0.5, -0.6, 0.4), elbow_r=(-0.5, -0.6, 0.4))
key(S3, _m="O", hip_pos=(0, -26, 0), hip_rot=(-10, 0, 0), sp1=(30, 0, 0), sp2=(20, 0, 0), sp3=(8, 0, 0),
    neck=(-2, 0, 0), head=(-6, 0, 0), clav_l=(0, 10), clav_r=(1, 10),
    axe_grip=(0, 70, 66), axe_rot=(2, -20, 30), axe_contact=1.0, elbow_l=(0.8, -0.4, 0.1), elbow_r=(-0.8, -0.4, 0.1))
key(S3 + 3, hip_pos=(0, -28, -4), sp2=(23, 0, 0), head=(0, 0, 0), neck=(2, 0, 0))
key(S3 + 10, hip_pos=(0, -25, -3), sp2=(20, 0, 0), head=(-4, 0, 0), neck=(0, 0, 0))
key(418, hip_pos=(0, -26, -3), sp2=(19, 0, 0), sp1=(30, 0, 0), head=(-14, 0, 0), neck=(-4, 0, 0))            # domínio: olha o jogador
key(426, axe_contact=1.0, axe_grip=(0, 70, 66), axe_rot=(2, -20, 30), lh_w=1.0)

# ---- Fase 5: rugido -----------------------------------------------------------------
key(430, axe_contact=0.0)
key(427, lh_w=1.0)
key(435, axe_grip=(-50, 80, 72), axe_rot=(-4, -10, -12))                     # solta o machado do chão, para fora da coxa
key(440, hip_pos=(0, -14, 6), hip_rot=(-4, 0, 0), sp1=(18, 0, 0), sp2=(12, 0, 0), sp3=(5, 0, 0),
    neck=(2, 0, 0), head=(-8, 0, 0), lh_w=0.0, lh_pos=(26, -44, 26), lh_rel=(10, 0, 0), clav_l=(4, 4), clav_r=(5, 4),
    axe_grip=(-60, 76, 30), axe_rot=(-10, -30, -12), elbow_l=(0.8, -0.3, -0.6), elbow_r=(-0.8, -0.3, -0.6))
key(451, _m="IO", hip_pos=(0, -16, 6), hip_rot=(-6, 0, 0), sp1=(22, 0, 0), sp2=(20, 0, 0), sp3=(10, 0, 0),
    neck=(16, 0, 0), head=(12, 0, 0), clav_l=(12, 12), clav_r=(13, 12), lh_pos=(-2, -40, 30), lh_rel=(12, 0, 0),
    axe_grip=(-54, 78, 34), axe_rot=(-14, -8, -12), elbow_l=(0.9, -0.2, -0.4), elbow_r=(-0.9, -0.2, -0.4))   # contrai, inspira
key(459, _m="O", hip_pos=(0, -10, 3), hip_rot=(5, 0, 0), sp1=(-4, 0, 0), sp2=(-14, 0, 0), sp3=(-10, 0, 0),
    neck=(-18, 0, 0), head=(-20, 0, 0), clav_l=(10, -14), clav_r=(11, -14),
    lh_pos=(46, -24, 2), lh_rel=(14, 0, 4), axe_grip=(-66, 74, 18), axe_rot=(-6, -30, -12),
    elbow_l=(0.7, -0.4, -0.8), elbow_r=(-0.7, -0.4, -0.8))                                                    # explode: peito aberto, cabeça ao céu
key(452, tremble=0.0)
key(460, tremble=1.8)
key(468, hip_pos=(0, -11, 4), sp1=(-2, 0, 0), sp2=(-13, 0, 0), sp3=(-9, 0, 0), neck=(-16, 2, 0), head=(-17, 2, 0))
key(480, _m="IO", hip_pos=(0, -13, 8), hip_rot=(0, 0, 0), sp1=(12, 0, 0), sp2=(-4, 0, 0), sp3=(-8, 0, 0),
    neck=(-8, 0, 0), head=(-2, 0, 0), clav_l=(12, -10), clav_r=(13, -10), lh_pos=(46, -22, 6),
    axe_grip=(-66, 74, 18), axe_rot=(-6, -30, -12))                                                                                   # ruge na direção do jogador
key(490, neck=(-8, 7, 0), head=(-2, 6, 3))
key(500, neck=(-8, -6, 0), head=(-2, -5, -3))
key(504, tremble=1.8)
key(510, tremble=0.0, neck=(-6, 0, 0), head=(-1, 0, 0))
key(516, _m="IO", hip_pos=(0, -8, 6), hip_rot=(0, 0, 0), sp1=(6, 0, 0), sp2=(3, 0, 0), sp3=(0, 0, 0), neck=(4, 0, 0), head=(2, 0, 0),
    clav_l=(3, -2), clav_r=(4, -2), lh_pos=(36, -48, 8), lh_rel=(0, 0, 0), axe_grip=(-58, 76, 22), axe_rot=(-14, -16, -12))

# ---- Fase 6: postura de combate = frame 0 REAL do 05_Orc_Warrior_Idle_Battle1 ---------
# (pose extraída do FBX do projeto em target_battle_idle_f0.json; o clipe termina exatamente nela)
key(522, foot_r=(-38, 18.24, -14), footrot_r=(0, -18, 0), lift_r=0.0, foot_l=(36, 18.24, 18), footrot_l=(0, 8, 0))
key(529, foot_r=(-37, 18.24, -24), footrot_r=(0, -23, 0), lift_r=7.0)
key(536, _m="O", foot_r=BATTLE["foot_r"], footrot_r=BATTLE["footrot_r"], lift_r=0.0)
key(540, foot_l=BATTLE["foot_l"], footrot_l=BATTLE["footrot_l"])
key(530, hip_pos=(-2, -10, 0), hip_rot=(1, -10, -2), sp1=(10, -6, 1), sp2=(6, 0, 0), sp3=(0, 0, 0),
    neck=(-4, 12, -2), head=(-2, 2, 0), knee_l=KNEE_FWD_L, knee_r=KNEE_FWD_R)
key(542, _m="O", hip_pos=(-4.4, -13.6, -2.2), hip_rot=(2.4, -21, -4.6), sp1=(16.4, -13.2, 2.5), sp2=(12, 0, 0),
    neck=(-11.5, 26.5, -4), head=(-5.8, 4.2, -1))                                                            # assenta na base (leve overshoot)
key(END, **BATTLE)

# ---- braço direito em FK nas fases 3–6 (fora dos frames com o machado cravado no chão) -------
# Chaves geradas por orc_fkfit.py: em cada frame-chave, a pose de braço natural (limites anatômicos apertados)
# que deixa o machado mais perto do planejado. As bordas reproduzem exatamente a pose dos impactos/holds.
# preparação do 1º golpe (do machado erguido ao impacto)
key(285, rh_fk=0.0); key(286, rh_fk=1.0); key(306, rh_fk=1.0); key(307, rh_fk=0.0)
key(286, rh_pos=(-22.36, -21.93, 36.08), rh_anat=(7.9, -14.2, 0.8), rh_swivel=-11.8)   # = pose real (borda)
key(289, rh_pos=(-18.22, -19.28, 36.90), rh_anat=(10.0, -12.9, -4.4), rh_swivel=-9.9)
key(292, rh_pos=(-6.51, -12.92, 39.56), rh_anat=(12.0, -14.2, -15.1), rh_swivel=-3.5)
key(295, rh_pos=(10.76, -3.36, 42.39), rh_anat=(9.0, -20.4, -23.4), rh_swivel=-3.9)
key(298, rh_pos=(21.98, 5.64, 44.67), rh_anat=(3.0, -27.9, -23.4), rh_swivel=-11.9)
key(301, rh_pos=(22.76, 16.92, 40.17), rh_anat=(3.0, -27.9, -17.4), rh_swivel=-27.4)
key(304, rh_pos=(22.76, 27.42, 39.45), rh_anat=(3.0, -24.9, -21.8), rh_swivel=-20.9)
key(306, rh_pos=(25.63, 15.88, 54.17), rh_anat=(29.8, -19.2, -41.6), rh_swivel=-10.4)   # = pose real (borda)
# recuperação do 1º golpe + preparação do 2º
key(313, rh_fk=0.0); key(314, rh_fk=1.0); key(349, rh_fk=1.0); key(350, rh_fk=0.0)
key(314, rh_pos=(25.72, 10.02, 59.73), rh_anat=(49.8, -5.6, -36.1), rh_swivel=-23.8)   # = pose real (borda)
key(317, rh_pos=(23.44, 8.46, 52.95), rh_anat=(40.8, -10.2, -34.5), rh_swivel=-25.7)
key(320, rh_pos=(21.94, 3.24, 51.51), rh_anat=(31.8, -16.0, -34.5), rh_swivel=-21.7)
key(324, rh_pos=(19.98, -3.18, 47.00), rh_anat=(20.2, -30.8, -34.4), rh_swivel=-21.2)
key(328, rh_pos=(20.70, -5.40, 43.22), rh_anat=(2.3, -44.4, -27.0), rh_swivel=-13.2)
key(333, rh_pos=(26.70, -5.34, 41.00), rh_anat=(-6.6, -44.4, -22.6), rh_swivel=-11.3)
key(338, rh_pos=(37.98, -1.62, 41.72), rh_anat=(-6.6, -43.0, -18.0), rh_swivel=-17.3)
key(342, rh_pos=(40.77, 2.86, 43.77), rh_anat=(-3.6, -37.0, -14.8), rh_swivel=-19.3)
key(344, rh_pos=(34.26, 13.38, 43.22), rh_anat=(-3.6, -31.0, -11.9), rh_swivel=-23.3)
key(346, rh_pos=(22.98, 26.88, 33.50), rh_anat=(-9.6, -20.4, -13.4), rh_swivel=-1.2)
key(347, rh_pos=(19.98, 30.66, 38.00), rh_anat=(-5.0, -25.0, -21.0), rh_swivel=10.1)
key(349, rh_pos=(16.28, 8.71, 57.46), rh_anat=(15.8, -23.9, -43.8), rh_swivel=22.8)   # = pose real (borda)
# recuperação do 2º golpe + preparação do 3º
key(354, rh_fk=0.0); key(355, rh_fk=1.0); key(399, rh_fk=1.0); key(400, rh_fk=0.0)
key(355, rh_pos=(20.10, 8.20, 60.62), rh_anat=(40.1, -9.7, -36.6), rh_swivel=-4.1)   # = pose real (borda)
key(358, rh_pos=(19.94, 7.06, 52.63), rh_anat=(28.7, -14.6, -34.6), rh_swivel=-7.2)
key(361, rh_pos=(20.00, 1.06, 47.47), rh_anat=(16.6, -29.6, -33.0), rh_swivel=-9.3)
key(366, rh_pos=(19.22, -4.22, 42.19), rh_anat=(3.2, -42.9, -28.6), rh_swivel=-11.4)
key(371, rh_pos=(20.66, -5.72, 40.69), rh_anat=(-2.5, -44.3, -25.7), rh_swivel=-9.4)
key(376, rh_pos=(23.66, -5.66, 42.25), rh_anat=(-4.0, -44.3, -24.2), rh_swivel=-9.4)
key(381, rh_pos=(27.44, -4.16, 46.75), rh_anat=(-5.6, -44.3, -21.2), rh_swivel=-9.4)
key(386, rh_pos=(29.68, -4.16, 51.19), rh_anat=(-4.0, -44.3, -15.2), rh_swivel=-9.4)
key(390, rh_pos=(29.88, 7.01, 50.08), rh_anat=(-2.1, -43.0, -12.2), rh_swivel=-17.4)
key(394, rh_pos=(26.16, 21.23, 41.80), rh_anat=(-3.7, -29.6, -1.6), rh_swivel=-32.4)
key(396, rh_pos=(22.44, 30.23, 37.36), rh_anat=(-11.1, -19.0, -10.5), rh_swivel=-14.1)
key(397, rh_pos=(22.44, 24.95, 44.86), rh_anat=(-3.7, -28.0, -22.5), rh_swivel=-10.3)
key(399, rh_pos=(25.40, 12.97, 55.91), rh_anat=(21.9, -23.8, -42.8), rh_swivel=2.8)   # = pose real (borda)
# machado cravado -> rugido -> base de combate
key(425, rh_fk=0.0); key(426, rh_fk=1.0)
key(426, rh_pos=(25.64, 2.01, 61.44), rh_anat=(33.4, -14.4, -35.4), rh_swivel=-3.6)   # = pose real (borda)
key(429, rh_pos=(21.00, 6.14, 62.76), rh_anat=(27.4, -16.0, -35.4), rh_swivel=-1.7)
key(432, rh_pos=(8.42, 6.06, 65.45), rh_anat=(13.7, -31.3, -34.9), rh_swivel=4.7)
key(435, rh_pos=(-7.07, 0.18, 65.02), rh_anat=(5.4, -24.0, -15.0), rh_swivel=8.7)
key(440, rh_pos=(-18.22, -24.34, 44.02), rh_anat=(7.0, -16.6, -6.0), rh_swivel=16.6)
key(445, rh_pos=(-19.72, -27.34, 32.92), rh_anat=(8.4, -15.0, -6.0), rh_swivel=24.4)
key(451, rh_pos=(-16.72, -25.84, 25.48), rh_anat=(11.4, -13.4, -6.0), rh_swivel=30.4)
key(455, rh_pos=(-17.50, -36.34, 17.98), rh_anat=(6.9, -14.9, -4.6), rh_swivel=26.4)
key(459, rh_pos=(-22.09, -46.94, 6.31), rh_anat=(5.6, -15.0, -4.4), rh_swivel=21.2)
key(464, rh_pos=(-24.31, -51.38, 0.31), rh_anat=(5.6, -15.0, -3.0), rh_swivel=15.3)
key(468, rh_pos=(-25.09, -52.16, -1.91), rh_anat=(5.6, -15.0, -3.0), rh_swivel=11.3)
key(474, rh_pos=(-25.09, -49.10, -1.19), rh_anat=(7.0, -15.0, -3.0), rh_swivel=9.2)
key(480, rh_pos=(-24.31, -46.10, -0.47), rh_anat=(7.0, -15.0, -3.0), rh_swivel=7.3)
key(490, rh_pos=(-23.53, -43.88, 1.75), rh_anat=(7.0, -15.0, -3.0), rh_swivel=5.2)
key(500, rh_pos=(-21.25, -43.88, 4.75), rh_anat=(7.0, -15.0, -3.0), rh_swivel=3.3)
key(510, rh_pos=(-19.03, -42.38, 7.75), rh_anat=(7.0, -15.0, -3.0), rh_swivel=3.3)
key(516, rh_pos=(-18.97, -42.38, 8.47), rh_anat=(7.0, -15.0, -3.0), rh_swivel=7.5)
key(522, rh_pos=(-17.47, -42.38, 13.75), rh_anat=(7.0, -15.0, -3.0), rh_swivel=7.5)
key(530, rh_pos=(-18.19, -39.38, 24.31), rh_anat=(7.0, -13.6, -3.0), rh_swivel=7.5)
key(536, rh_pos=(-13.69, -36.44, 33.25), rh_anat=(7.0, -13.6, -3.0), rh_swivel=9.4)
key(542, rh_pos=(-13.03, -25.22, 35.53), rh_anat=(5.6, -15.0, -3.0), rh_swivel=-0.7)
key(548, rh_pos=(-16.75, -22.94, 36.25), rh_anat=(7.0, -15.0, -3.0), rh_swivel=-6.6)
key(554, rh_pos=(-19.75, -22.22, 36.25), rh_anat=(7.0, -15.0, -3.0), rh_swivel=-8.5)
key(560, rh_pos=(-21.31, -21.44, 36.25), rh_anat=(7.0, -15.0, -3.0), rh_swivel=-10.6)

# alcance do punho com saturação suave (cotovelo nunca travado) fora dos impactos; nas bordas, braço exato
for _s, _e in ((S1, S1 + 8), (S2, S2 + 6), (S3, 426)):
    key(_s - 3, rh_soft=1.0); key(_s, rh_soft=0.0); key(_e, rh_soft=0.0); key(_e + 3, rh_soft=1.0)

# ---- holds de parâmetros "chave liga/desliga" -----------------------------------------
key(S1 - 1, axe_contact=0.0)
key(S1 + 8, axe_grip=(0, 70, 66), axe_rot=(2, -20, 30))
key(S2 - 1, axe_contact=0.0)
key(S2 + 6, axe_grip=(0, 70, 66), axe_rot=(2, -20, 30))
key(S3 - 1, axe_contact=0.0)
key(198, lh_knee_off=(-4, 16, -2))
key(530, elbow_auto_l=1.0, elbow_auto_r=1.0)
key(188, axe_carry=0.0); key(200, axe_carry=1.0); key(226, axe_carry=1.0); key(240, axe_carry=0.0)
# pegada natural automática (desligada no sono/levantar e nos impactos)
key(284, axe_auto=0.0)
key(292, axe_auto=1.0)
for _s, _h in ((S1, 8), (S2, 6)):
    key(_s - 3, axe_auto=1.0); key(_s, axe_auto=0.0); key(_s + _h, axe_auto=0.0); key(_s + _h + 8, axe_auto=1.0)
key(S3 - 3, axe_auto=1.0); key(S3, axe_auto=0.0)
# carregar (relação de repouso com o peito, já anatômica): sem projeção
key(188, rh_nat=1.0); key(198, rh_nat=0.0); key(289, rh_nat=0.0); key(296, rh_nat=1.0)
# nos impactos a orientação autoral já é anatômica: usa-a exata (contato preciso)
for _s, _e in ((S1, S1 + 8), (S2, S2 + 6), (S3, 426)):
    key(_s - 2, rh_nat=1.0); key(_s, rh_nat=0.0); key(_e, rh_nat=0.0); key(_e + 4, rh_nat=1.0)
# desvio ulnar maior permitido só ao redor dos impactos (como nos golpes do próprio rig)
for _s, _e in ((S1, S1 + 14), (S2, S2 + 12), (S3, 430)):
    key(_s - 4, nat_dev=35.0); key(_s - 1, nat_dev=45.0); key(_e, nat_dev=45.0); key(_e + 6, nat_dev=35.0)

TRACKS = build_tracks(K)

def pose_start(fr):
    P = sample(TRACKS, fr)
    apply_breath(P, fr, P["breath_amp"])
    apply_tremble(P, fr, P["tremble"])
    q, loc, info = evaluate(P)
    if fr > END - END_BLEND:
        w = _smooth(END - END_BLEND, END, fr)
        q = {n: qq.slerp(TARGET_Q[n] if qq.dot(TARGET_Q[n]) >= 0 else -TARGET_Q[n], w) for n, qq in q.items()}
        loc = loc.lerp(TARGET_LOC, w)
    return q, loc + ROOT_SHIFT, info

def key_frames_start():
    fs = set(range(1, END + 1, 2)) | {f for f, _ in K} | {END}
    for s in STRIKES:
        fs |= set(range(s - 12, s + 16))    # preparação rápida, impacto e arranque do chão: um key por frame
    fs |= set(range(424, 442))
    fs |= set(range(450, 514))     # tremor do rugido: um key por frame
    fs |= set(range(END - END_BLEND - 2, END + 1))   # mistura final
    return sorted(f for f in fs if 1 <= f <= END)

def key_frames_idle():
    return sorted(set(range(1, IDLE_LEN + 2, 3)) | {IDLE_LEN + 1})
