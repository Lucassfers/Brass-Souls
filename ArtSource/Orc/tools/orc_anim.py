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
# Sentinela dormente: joelho direito no chão, pé esquerdo à frente e peso sobre o calcanhar.
# A pegada foi obtida pelo braço anatômico; sem reprojeção automática, o cabo não desliza.
SLEEP = dict(
    hip_pos=(-5, -44.6, -15), hip_rot=(4, 0, 0),
    sp1=(6, 0, 0), sp2=(6, 0, 0), sp3=(4, 0, -2), neck=(18, -3, 2), head=(20, -5, 4),
    clav_l=(-10, 10), clav_r=(-12, 8),
    axe_rot=(77.684, -39.012, 39.150), axe_grip=(-61.183, 38.107, 37.009), axe_contact=1.0, axe_auto=0.0, axe_carry=0.0,
    rh_knee=0.0, rh_knee_off=(-2, 15, 6),
    lh_w=0.0, lh_slide=-27.0, lh_pos=LH_REST, lh_rel=(0, 0, -8), lh_knee=1.0, lh_knee_off=(-7, 8, 12),
    elbow_l=(0.6, -0.4, -1), elbow_r=(0.43548, -0.64954, -0.62326), elbow_auto_l=1.0, elbow_auto_r=0.0,
    foot_l=(24, 18.24, 20), foot_r=(-21, 18.24, -22.5), footrot_l=(0, 5, 0), footrot_r=(120, 0, 0),
    toe_l=0.0, toe_r=0.0, lift_l=0.0, lift_r=0.0,
    knee_l=(0.1, 1, 0.5), knee_r=(0, -0.4, 1),
    breath_amp=1.0, tremble=0.0, nat_dev=35.0, rh_nat=0.0, nat_err=12.0,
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
    # Pegada autorada pelo braço anatômico, com o machado rígido na mão.
    # O apoio fica fixo durante a respiração; ombro e cotovelo acompanham o peito.
    apply_breath(P, 1 + (fr - 1) % IDLE_LEN, P["breath_amp"])
    q, loc, info = evaluate(P)
    return q, loc + ROOT_SHIFT, info

# ======================================================================================
# start_01
# ======================================================================================
END = 190                          # 6,3 s a 30 fps
STRIKES = (71,)                     # uma pancada, seis frames de descida
PIVOT = (-56.10336, 0.35386, 31.99335)  # ponta medida da pose SLEEP atual, em cm
WAKE_BEATS = (("estalo", 1, 6), ("encarada", 6, 18), ("levantada", 18, 48),
              ("subida", 40, 59), ("topo", 59, 65), ("pancada", 65, 71),
              ("impacto", 71, 86), ("inspiracao", 86, 110),
              ("rugido", 110, 152), ("base", 152, END))

K = []
def key(fr, **d): K.append((fr, d))

# Ease pertence ao frame de saída. FK novo ajustado com orc_fkfit.fit_segment.
# As poses da antiga terceira pancada/rugido/base permanecem como referência;
# os contatos e as bordas FK foram ajustados para a nova cadência e alcance.


# ---- Estalo e encarada: SLEEP exata, cabeça no jogador, peito enchendo. ----
key(1, _m="O", **SLEEP)
key(1, rh_fk=1.0, rh_pivot=1.0, pivot_pt=PIVOT, rh_soft=0.0, rh_pos=(-21.16387, -34.16092, 38.82005),
    rh_anat=(1.04122, 22.12833, 21.16078), rh_swivel=48.70405, rh_pivot_steps=160, rh_pivot_damp=0.35,
    lh_muscle_weight=12.0, lh_muscle_limit=0.82)
key(2, breath_amp=0.0)
key(6, sp2=(5, 0, 0), neck=(-10, 0, 0), head=(-12, 0, 0), clav_l=(-6, 10), clav_r=(-8, 8),
    rh_pos=(-20.24, -36.71, 39.17), rh_anat=(-1.96, 20.57, 22.6), rh_swivel=48.7)

# ---- Transferência para a perna esquerda; tronco sobre o cabo até f38. ----
key(18, hip_pos=SLEEP['hip_pos'], hip_rot=SLEEP['hip_rot'], sp1=(5, 0, 0), sp2=(3, 0, 0), sp3=(3, 0, -2),
    neck=(-14, 0, 0), head=(-14, 0, 0), clav_l=(-5, 10), clav_r=(-7, 8), lh_knee=1.0, foot_r=SLEEP['foot_r'],
    footrot_r=SLEEP['footrot_r'], knee_l=SLEEP['knee_l'], knee_r=SLEEP['knee_r'], rh_soft=0.0,
    rh_pos=(-19.81, -39.72, 37.68), rh_anat=(-3.52, 22.01, 25.6), rh_swivel=48.7)
key(24, hip_pos=(0, -35, -10), hip_rot=(-6, 0, 0), sp1=(18, 0, 0), sp2=(16, 0, 0), sp3=(7, 0, 0),
    neck=(-10, 0, 0), head=(-12, 0, 0), foot_r=(-25, 18.24, -25), footrot_r=(85, -8, 0), lift_r=7.0,
    knee_l=KNEE_FWD_L, knee_r=(-0.3, 0, 1), rh_pos=(-17.95, -38.85, 38.1), rh_anat=(-3.64, 22.01, 33.04),
    rh_swivel=50.78)
key(28, rh_pos=(-17.17, -38.13, 38.1), rh_anat=(-2.08, 23.57, 33.04), rh_swivel=54.78)
key(32, hip_pos=(0, -30, -4), hip_rot=(-6, 0, 0), sp1=(28, 0, 0), sp2=(26, 0, 0), sp3=(12, 0, 0),
    neck=(-28, 0, 0), head=(-28, 0, 0), lh_pos=(26, -40, 20), lh_rel=SLEEP['lh_rel'], lh_knee=0.0,
    elbow_l=(0.8, -0.3, -0.6), foot_r=(-32, 18.24, -20), footrot_r=(25, -16, 0), lift_r=12.0, knee_r=KNEE_FWD_R,
    rh_pos=(-15.67, -37.35, 38.82), rh_anat=(-2.08, 25.01, 33.04), rh_swivel=58.78)
key(36, rh_pos=(-13.45, -36.57, 39.54), rh_anat=(-3.52, 24.89, 34.48), rh_swivel=60.7)
key(38, hip_pos=(0, -24, 0), hip_rot=(-5, 0, 0), sp1=(32, 0, 0), sp2=(30, 0, 0), sp3=(12, 0, 0),
    neck=(-30, 0, 0), head=(-30, 0, 0), axe_rot=SLEEP['axe_rot'], axe_grip=SLEEP['axe_grip'], axe_contact=1.0,
    lh_w=0.0, lh_pos=(26, -40, 20), lh_knee=0.0, elbow_l=(0.8, -0.3, -0.6), foot_r=(-37, 18.24, -15),
    footrot_r=(0, -18, 0), lift_r=4.0, rh_soft=0.0, rh_pos=(-21.525, -11.439, 54.38),
    rh_anat=(-7.96, 24.77, 35.92), rh_swivel=60.7)
key(38, _m='C', rh_pivot=1.0)

# ---- Solta o apoio, abre o pé direito e levanta o machado com as duas mãos. ----
key(39, rh_pivot=0.0)
key(40, rh_pos=(-20, -18, 48), rh_anat=(-11.08, 26.45, 35.92), rh_swivel=56.86)
key(42, rh_pos=(-15, -24, 42), rh_anat=(-5.08, 25.01, 34.36), rh_swivel=56.86)
key(44, hip_pos=(0, -10, 2), hip_rot=(-3, 0, 0), sp1=(18, 0, 0), sp2=(14, 0, 0), sp3=(5, 0, 0), neck=(-16, 0, 0),
    head=(-20, 0, 0), axe_contact=0.0, foot_l=SLEEP['foot_l'], foot_r=(-38, 18.24, -14),
    footrot_l=SLEEP['footrot_l'], footrot_r=(0, -18, 0), lift_r=0.0, knee_r=KNEE_FWD_R, rh_pivot=0.0,
    rh_soft=1.0, rh_pos=(-7, -30, 34), rh_anat=(-6.64, 14.57, 28.36), rh_swivel=48.86)
key(46, rh_pivot=0.0, rh_pos=(2.12, -26.54, 25.98), rh_anat=(-11.2, 0.89, 19.48), rh_swivel=34.78)
key(48, hip_pos=(0, -5, 2))
key(49, hip_pos=(0, -6, 2), hip_rot=(-4, 0, 0), sp1=(0, 0, 0), sp2=(-6, 0, 0), sp3=(-3, 0, 0), lh_w=0.6,
    lh_pos=(26, -35, 30), lh_rel=(10, 0, 0))
key(50, rh_pos=(16.86, -14.3, 37.89), rh_anat=(-15.18, -24.77, 2.93), rh_swivel=11.26)
key(54, hip_pos=(0, -10, 2), sp1=(0, 0, 0), sp2=(-4, 0, 0), sp3=(-2, 0, 0), neck=(-4, 0, 0), head=(-12, 0, 0),
    axe_auto=1.0, lh_w=1.0, lh_slide=-15, lh_pos=(25.82, -43.59, 26.64), lh_rel=(10.65, 0, 0), lh_knee=0.0,
    elbow_l=(0.8, -0.6, -0.3), elbow_auto_l=0.0, elbow_auto_r=0.0, rh_nat=1.0, rh_fk=1.0, rh_pivot=0.0,
    rh_pos=(28, -20, 44), rh_anat=(-4.0, -44.3, -15.2), rh_swivel=-9.4)
key(54, _m='IO', hip_rot=(-4, 0, 0), clav_l=(16, -2), clav_r=(17, -2), axe_rot=(112, 0, 0),
    axe_grip=(0, 171, 42), elbow_r=(-0.7, -0.5, 0.2))

# ---- Seis frames no topo; cotovelos baixos e lâmina acima da cabeça. ----
key(59, hip_pos=(0, -12, 2), sp1=(-5, 0, 0), sp2=(-8, 0, 0), sp3=(-4, 0, 0), lh_slide=-15,
    elbow_l=(0.8, -0.6, -0.3), elbow_auto_l=0.0, rh_pos=(35, -16.16, 46), rh_anat=(-4.0, -44.3, -15.2),
    rh_swivel=-9.4)
key(59, _m='C', hip_rot=(-4.0, 0.0, 0.0), neck=(-6.0, 0.0, 0.0), head=(-16.0, 0.0, 0.0), clav_l=(16.0, -2.0),
    clav_r=(17.0, -2.0), axe_rot=(89.05068186444127, -4.172603297374313, 6.25890494606147),
    axe_grip=(0.0, 149.92835334825972, 47.00712395684918), axe_contact=0.5829903978052127,
    axe_auto=0.7913698351312843, axe_carry=0.0, rh_knee=0.0, rh_knee_off=BATTLE['rh_knee_off'], lh_w=1.0,
    lh_pos=(25.82591764609189, -43.69934542636189, 26.47319704132011), lh_rel=(10.62863072244596, 0.0, 0.0),
    lh_knee=0.0, lh_knee_off=(-7.058510062600773, 6.2446981219768185, 18.143556573081135),
    elbow_r=(-0.7208630164868716, -0.47913698351312844, 0.17913698351312846), elbow_auto_r=0.1661707623103668,
    foot_l=(24.0, 18.24, 20.000000000000004), foot_r=(-38.0, 18.24, -14.0),
    footrot_l=(0.0, 5.000000000000001, 0.0), footrot_r=(0.0, -18.0, 0.0), toe_l=-0.00013934790791542798,
    toe_r=3.192632204572107e-05, lift_l=0.0, lift_r=0.0, knee_l=KNEE_FWD_L, knee_r=KNEE_FWD_R, breath_amp=0.0,
    tremble=0.0, nat_dev=44.3622248225438, rh_nat=0.7913698351312843, nat_err=12.0, axe_chest=0.0,
    axe_grip_c=BATTLE['axe_grip_c'], axe_q_c=BATTLE['axe_q_c'], rh_fk=1.0, rh_pivot=0.0, pivot_pt=PIVOT,
    rh_soft=0.41700960219478733)
key(64, hip_pos=(0, -12, 2), lh_slide=-15, elbow_l=(0.8, -0.6, -0.3), rh_pos=(35, -16.16, 46))
key(64, _m='C', hip_rot=(-4.0, 0.0, 0.0), sp1=(-5.0, 0.0, 0.0), sp2=(-8.0, 0.0, 0.0), sp3=(-4.0, 0.0, 0.0),
    neck=(-6.0, 0.0, 0.0), head=(-16.0, 0.0, 0.0), clav_l=(16.0, -2.0), clav_r=(17.0, -2.0),
    axe_rot=(89.05068186444127, -4.172603297374313, 6.25890494606147),
    axe_grip=(0.0, 149.92835334825972, 47.00712395684918), axe_contact=0.5829903978052127,
    axe_auto=0.7913698351312843, axe_carry=0.0, rh_knee=0.0, rh_knee_off=BATTLE['rh_knee_off'], lh_w=1.0,
    lh_pos=(25.82591764609189, -43.69934542636189, 26.47319704132011), lh_rel=(10.62863072244596, 0.0, 0.0),
    lh_knee=0.0, lh_knee_off=(-7.058510062600773, 6.2446981219768185, 18.143556573081135),
    elbow_r=(-0.7208630164868716, -0.47913698351312844, 0.17913698351312846), elbow_auto_l=0.0,
    elbow_auto_r=0.1661707623103668, foot_l=(24.0, 18.24, 20.000000000000004), foot_r=(-38.0, 18.24, -14.0),
    footrot_l=(0.0, 5.000000000000001, 0.0), footrot_r=(0.0, -18.0, 0.0), toe_l=-0.00013934790791542798,
    toe_r=3.192632204572107e-05, lift_l=0.0, lift_r=0.0, knee_l=KNEE_FWD_L, knee_r=KNEE_FWD_R, breath_amp=0.0,
    tremble=0.0, nat_dev=44.3622248225438, rh_nat=0.7913698351312843, nat_err=12.0, axe_chest=0.0,
    axe_grip_c=BATTLE['axe_grip_c'], axe_q_c=BATTLE['axe_q_c'], rh_fk=1.0, rh_pivot=0.0, pivot_pt=PIVOT,
    rh_soft=0.41700960219478733, rh_anat=(-4.0, -44.3, -15.2), rh_swivel=-9.4, rh_pivot_steps=160,
    rh_pivot_damp=0.35, lh_muscle_weight=12.0, lh_muscle_limit=0.82)

# ---- Descida linear em seis frames; quadril e peito acompanham a lâmina. ----
key(65, _m='L', hip_pos=(0, -12, 2), hip_rot=(-4.0, 0.0, 0.0), sp1=(-5.0, 0.0, 0.0), sp2=(-8.0, 0.0, 0.0),
    sp3=(-4.0, 0.0, 0.0), neck=(-6.0, 0.0, 0.0), head=(-16.0, 0.0, 0.0), clav_l=(16.0, -2.0),
    clav_r=(17.0, -2.0), axe_rot=(89.05068186444127, -4.172603297374313, 6.25890494606147),
    axe_grip=(0.0, 149.92835334825972, 47.00712395684918), axe_contact=0.5829903978052127,
    axe_auto=0.7913698351312843, axe_carry=0.0, rh_knee=0.0, rh_knee_off=BATTLE['rh_knee_off'], lh_w=1.0,
    lh_slide=-15, lh_pos=(25.82591764609189, -43.69934542636189, 26.47319704132011),
    lh_rel=(10.62863072244596, 0.0, 0.0), lh_knee=0.0,
    lh_knee_off=(-7.058510062600773, 6.2446981219768185, 18.143556573081135), elbow_l=(0.8, -0.6, -0.3),
    elbow_r=(-0.7208630164868716, -0.47913698351312844, 0.17913698351312846), elbow_auto_l=0.0,
    elbow_auto_r=0.1661707623103668, foot_l=(24.0, 18.24, 20.000000000000004), foot_r=(-38.0, 18.24, -14.0),
    footrot_l=(0.0, 5.000000000000001, 0.0), footrot_r=(0.0, -18.0, 0.0), toe_l=-0.00013934790791542798,
    toe_r=3.192632204572107e-05, lift_l=0.0, lift_r=0.0, knee_l=KNEE_FWD_L, knee_r=KNEE_FWD_R, breath_amp=0.0,
    tremble=0.0, nat_dev=44.3622248225438, rh_nat=0.7913698351312843, nat_err=12.0, axe_chest=0.0,
    axe_grip_c=BATTLE['axe_grip_c'], axe_q_c=BATTLE['axe_q_c'], rh_fk=1.0, rh_pivot=0.0, pivot_pt=PIVOT,
    rh_soft=0.41700960219478733, rh_pos=(35, -16.16, 46), rh_anat=(-4.0, -44.3, -15.2), rh_swivel=-9.4,
    rh_pivot_steps=160, rh_pivot_damp=0.35, lh_muscle_weight=12.0, lh_muscle_limit=0.82)
key(70, axe_contact=0.0)

# ---- Impacto fixo, afundamento por três frames e olhar sobre o machado. ----
key(71, hip_pos=(0, -22, 0), axe_grip=(0, 70, 58), axe_auto=0.0, lh_slide=-20, elbow_l=(0.8, -0.7, -0.5),
    elbow_auto_l=0.0, elbow_auto_r=1.0, rh_nat=0.0, rh_fk=1.0, rh_soft=0.0, rh_pos=(25.4013, 4.3484, 53.5274),
    rh_anat=(26.3188, -22.872, -49.1647), rh_swivel=-3.1596)
key(71, _m='O', hip_rot=(-10, 0, 0), sp1=(30, 0, 0), sp2=(20, 0, 0), sp3=(8, 0, 0), neck=(-2, 0, 0),
    head=(-6, 0, 0), clav_l=(0, 10), clav_r=(1, 10), axe_rot=(2, -20, 30), axe_contact=1.0,
    elbow_r=(-0.8, -0.4, 0.1))
key(72, rh_fk=0.0)
key(74, hip_pos=(0, -23, -1), sp2=(23, 0, 0), neck=(2, 0, 0), head=(0, 0, 0))
key(78, hip_pos=(0, -23, -2), sp2=(20, 0, 0), neck=(0, 0, 0), head=(-4, 0, 0))
key(82, hip_pos=(0, -23, -2), sp1=(30, 0, 0), sp2=(19, 0, 0), neck=(-4, 0, 0), head=(-14, 0, 0))
key(85, rh_fk=0.0)

# ---- Arranque do chão e inspiração do rugido. ----
key(86, hip_pos=(0, -23, -2), axe_rot=(2, -20, 30), axe_grip=(0, 70, 58), axe_contact=1.0, lh_w=1.0,
    lh_slide=-20, elbow_l=(0.8, -0.7, -0.5), elbow_auto_l=0.0, elbow_auto_r=1.0, nat_dev=45.0, rh_nat=0.0,
    rh_fk=1.0, rh_soft=0.0, rh_pos=(25.6302, 1.1779, 54.8508), rh_anat=(23.9305, -23.1277, -43.4949),
    rh_swivel=0.8237)
key(87, lh_w=1.0)
key(89, rh_soft=1.0, rh_pos=(21, 4.5, 55.5), rh_anat=(22, -25, -40), rh_swivel=1.7)
key(90, axe_contact=0.0, rh_nat=1.0)
key(92, rh_pos=(8.42, 6.06, 65.45), rh_anat=(13.7, -31.3, -34.9), rh_swivel=4.7)
key(95, axe_rot=(-4, -10, -12), axe_grip=(-50, 80, 72), rh_pos=(-7.07, 0.18, 65.02), rh_anat=(5.4, -24.0, -15.0),
    rh_swivel=8.7)
key(96, elbow_auto_l=1.0, nat_dev=35.0)
key(100, hip_pos=(0, -14, 6), hip_rot=(-4, 0, 0), sp1=(18, 0, 0), sp2=(12, 0, 0), sp3=(5, 0, 0), neck=(2, 0, 0),
    head=(-8, 0, 0), clav_l=(4, 4), clav_r=(5, 4), axe_rot=(-10, -30, -12), axe_grip=(-60, 76, 30), lh_w=0.0,
    lh_slide=-27.0, lh_pos=(26, -44, 26), lh_rel=(10, 0, 0), elbow_l=(0.8, -0.3, -0.6),
    elbow_r=(-0.8, -0.3, -0.6), rh_pos=(-18.22, -24.34, 44.02), rh_anat=(7.0, -16.6, -6.0), rh_swivel=16.6)
key(105, rh_pos=(-19.72, -27.34, 32.92), rh_anat=(8.4, -15.0, -6.0), rh_swivel=24.4)

# ---- Explosão do rugido até f116, tremor e varredura curta da cabeça. ----
key(110, _m='IO', hip_pos=(0, -16, 6), hip_rot=(-6, 0, 0), sp1=(22, 0, 0), sp2=(20, 0, 0), sp3=(10, 0, 0),
    neck=(16, 0, 0), head=(12, 0, 0), clav_l=(12, 12), clav_r=(13, 12), axe_rot=(-14, -8, -12),
    axe_grip=(-54, 78, 34), lh_rel=(12, 0, 0), elbow_l=(0.9, -0.2, -0.4), elbow_r=(-0.9, -0.2, -0.4))
key(110, lh_pos=(32, -28, 14), rh_pos=(-16.72, -25.84, 25.48), rh_anat=(11.4, -13.4, -6.0), rh_swivel=30.4)
key(111, tremble=0.0)
key(113, rh_pos=(-17.5, -36.34, 17.98), rh_anat=(6.9, -14.9, -4.6), rh_swivel=26.4)
key(116, _m='O', hip_pos=(0, -10, 3), hip_rot=(5, 0, 0), sp1=(-4, 0, 0), sp2=(-14, 0, 0), sp3=(-10, 0, 0),
    neck=(-18, 0, 0), head=(-20, 0, 0), clav_l=(10, -14), clav_r=(11, -14), axe_rot=(-6, -30, -12),
    axe_grip=(-66, 74, 18), lh_pos=(46, -24, 2), lh_rel=(14, 0, 4), elbow_l=(0.7, -0.4, -0.8),
    elbow_r=(-0.7, -0.4, -0.8))
key(116, rh_pos=(-22.09, -46.94, 6.31), rh_anat=(5.6, -15.0, -4.4), rh_swivel=21.2)
key(117, tremble=1.8)
key(119, rh_pos=(-24.31, -51.38, 0.31), rh_anat=(5.6, -15.0, -3.0), rh_swivel=15.3)
key(122, hip_pos=(0, -11, 4), sp1=(-2, 0, 0), sp2=(-13, 0, 0), sp3=(-9, 0, 0), neck=(-16, 2, 0),
    head=(-17, 2, 0), rh_pos=(-25.09, -52.16, -1.91), rh_anat=(5.6, -15.0, -3.0), rh_swivel=11.3)
key(126, rh_pos=(-25.09, -49.1, -1.19), rh_anat=(7.0, -15.0, -3.0), rh_swivel=9.2)
key(130, _m='IO', hip_pos=(0, -13, 8), hip_rot=(0, 0, 0), sp1=(12, 0, 0), sp2=(-4, 0, 0), sp3=(-8, 0, 0),
    neck=(-8, 0, 0), head=(-2, 0, 0), clav_l=(12, -10), clav_r=(13, -10), axe_rot=(-6, -30, -12),
    axe_grip=(-66, 74, 18), lh_pos=(46, -22, 6))
key(130, rh_pos=(-24.31, -46.1, -0.47), rh_anat=(7.0, -15.0, -3.0), rh_swivel=7.3)
key(137, neck=(-8, 7, 0), head=(-2, 6, 3), rh_pos=(-23.53, -43.88, 1.75), rh_anat=(7.0, -15.0, -3.0),
    rh_swivel=5.2)
key(144, neck=(-8, -6, 0), head=(-2, -5, -3), rh_pos=(-21.25, -43.88, 4.75), rh_anat=(7.0, -15.0, -3.0),
    rh_swivel=3.3)
key(146, tremble=1.8)
key(149, neck=(-6, 0, 0), head=(-1, 0, 0), tremble=0.0, rh_pos=(-19.03, -42.38, 7.75),
    rh_anat=(7.0, -15.0, -3.0), rh_swivel=3.3)

# ---- Passos para a base; END_BLEND preserva a pose de destino exata. ----
key(152, _m='IO', hip_pos=(0, -8, 6), hip_rot=(0, 0, 0), sp1=SLEEP['sp1'], sp2=(3, 0, 0), sp3=(0, 0, 0),
    neck=(4, 0, 0), head=(2, 0, 0), clav_l=(3, -2), clav_r=(4, -2), axe_rot=(-14, -16, -12),
    axe_grip=(-58, 76, 22), lh_pos=(36, -48, 8), lh_rel=(0, 0, 0))
key(152, foot_l=SLEEP['foot_l'], footrot_l=SLEEP['footrot_l'], lift_l=0.0, rh_pos=(-18.97, -42.38, 8.47),
    rh_anat=(7.0, -15.0, -3.0), rh_swivel=7.5)
key(157, foot_l=SLEEP['foot_l'], foot_r=(-38, 18.24, -14), footrot_l=SLEEP['footrot_l'], footrot_r=(0, -18, 0),
    lift_r=0.0, rh_pos=(-17.47, -42.38, 13.75), rh_anat=(7.0, -15.0, -3.0), rh_swivel=7.5)
key(158, foot_l=SLEEP['foot_l'], footrot_l=SLEEP['footrot_l'])
key(163, foot_r=(-37, 18.24, -24), footrot_r=(0, -23, 0), lift_r=7.0)
key(164, hip_pos=(-2, -10, 0), hip_rot=(1, -10, -2), sp1=(10, -6, 1), sp2=SLEEP['sp2'], sp3=(0, 0, 0),
    neck=(-4, 12, -2), head=(-2, 2, 0), elbow_auto_l=1.0, elbow_auto_r=1.0, knee_l=KNEE_FWD_L, knee_r=KNEE_FWD_R,
    rh_pos=(-18.19, -39.38, 24.31), rh_anat=(7.0, -13.6, -3.0), rh_swivel=7.5)
key(169, foot_l=SLEEP['foot_l'], footrot_l=SLEEP['footrot_l'], lift_l=0.0, rh_pos=(-13.69, -36.44, 33.25),
    rh_anat=(7.0, -13.6, -3.0), rh_swivel=9.4)
key(169, _m='O', foot_r=BATTLE['foot_r'], footrot_r=BATTLE['footrot_r'], lift_r=0.0)
key(174, _m='O', hip_pos=(-4.4, -13.6, -2.2), hip_rot=(2.4, -21, -4.6), sp1=(16.4, -13.2, 2.5), sp2=(12, 0, 0),
    neck=(-11.5, 26.5, -4), head=(-5.8, 4.2, -1))
key(174, rh_pos=(-13.03, -25.22, 35.53), rh_anat=(5.6, -15.0, -3.0), rh_swivel=-0.7)
key(175, foot_l=(30, 18.24, 19), footrot_l=(0, 0, 0), lift_l=6.0)
key(180, rh_pos=(-16.75, -22.94, 36.25), rh_anat=(7.0, -15.0, -3.0), rh_swivel=-6.6)
key(182, foot_l=BATTLE['foot_l'], footrot_l=BATTLE['footrot_l'], lift_l=0.0)
key(185, rh_pos=(-19.75, -22.22, 36.25), rh_anat=(7.0, -15.0, -3.0), rh_swivel=-8.5)
key(END, **BATTLE)
key(190, rh_pos=(-21.31, -21.44, 36.25), rh_anat=(7.0, -15.0, -3.0), rh_swivel=-10.6)

TRACKS = build_tracks(K)

def pose_start(fr):
    if fr == 1: return pose_idle(1)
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
    # clipe curto e rápido: um key por frame, senão os frames intermediários divergem do solver
    # (reduce_action depois remove o que for redundante)
    return list(range(1, END + 1))

def key_frames_idle():
    return sorted(set(range(1, IDLE_LEN + 2, 3)) | {IDLE_LEN + 1})
