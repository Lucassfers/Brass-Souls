# Núcleo do gerador das animações de introdução do Orc Boss.
# Espaço de trabalho: espaço da armature (cm). X = esquerda do personagem, Y = cima, Z = frente.
import bpy, math
from mathutils import Vector, Matrix, Quaternion

ARM = bpy.data.objects["root"]
AXE = bpy.data.objects["Orc_Warrior_Axe3"]
MW = ARM.matrix_world.copy()
MW_INV = MW.inverted()

BONES = ARM.data.bones
PARENT = {b.name: (b.parent.name if b.parent else None) for b in BONES}
R = {b.name: b.matrix_local.to_3x3().normalized() for b in BONES}
H = {b.name: b.head_local.copy() for b in BONES}
T = {b.name: b.tail_local.copy() for b in BONES}

def _topo():
    out, seen = [], set()
    def visit(n):
        if n in seen: return
        if PARENT[n]: visit(PARENT[n])
        seen.add(n); out.append(n)
    for b in BONES: visit(b.name)
    return out
ORDER = _topo()

I3 = Matrix.Identity(3)
def rot(axis, deg): return Matrix.Rotation(math.radians(deg), 3, axis)
def E(p=0.0, y=0.0, r=0.0):
    """pitch (X), yaw (Y), roll (Z) em graus, no referencial de repouso."""
    return rot('Y', y) @ rot('X', p) @ rot('Z', r)

def align(a0, b0, a1, b1):
    """Rotação que leva a0->a1 e o plano (a0,b0) -> (a1,b1)."""
    def frame(a, b):
        a = a.normalized(); b = (b - a * b.dot(a)).normalized(); c = a.cross(b)
        return Matrix((a, b, c)).transposed()
    return frame(a1, b1) @ frame(a0, b0).transposed()

def bend_dir(p, k, e):
    u = (e - p).normalized()
    q = p + u * (k - p).dot(u)
    return (k - q).normalized()

# ---------------- cadeias de IK ----------------
LIMBS = {
    "leg_l": ("thigh_stretch.l", "leg_stretch.l", "foot.l"),
    "leg_r": ("thigh_stretch.r", "leg_stretch.r", "foot.r"),
    "arm_l": ("arm_stretch.l", "forearm_stretch.l", "hand.l"),
    "arm_r": ("arm_stretch.r", "forearm_stretch.r", "hand.r"),
}
LIMB_REST = {}
for k, (u, l, e) in LIMBS.items():
    P0, K0, E0 = H[u], H[l], H[e]
    LIMB_REST[k] = dict(L1=(K0 - P0).length, L2=(E0 - K0).length,
                        a0=(K0 - P0).normalized(), s0=(E0 - K0).normalized(),
                        f0=bend_dir(P0, K0, E0))

def solve_limb(key, P, target, pole):
    d = LIMB_REST[key]
    L1, L2 = d["L1"], d["L2"]
    v = target - P
    dist = v.length
    reach_err = max(0.0, dist - (L1 + L2) * 0.999)
    dist = min(max(dist, abs(L1 - L2) + 0.5), (L1 + L2) * 0.999)
    u = v.normalized()
    pn = pole.normalized()
    n_main = pn - u * pn.dot(u)
    # polo quase paralelo ao eixo do membro: mistura suave com um polo de reserva (evita flips)
    w_main = max(0.0, min(1.0, (n_main.length - 0.2) / 0.3)); w_main = w_main * w_main * (3 - 2 * w_main)
    if w_main < 1.0:
        fb = Vector((0, -1, -0.5)) if key.startswith("arm") else Vector((0, 0, 1))
        n_fb = fb - u * fb.dot(u)
        n = (n_main.normalized() * w_main + n_fb.normalized() * (1 - w_main)) if n_main.length > 1e-6 else n_fb
        n = n.normalized()
    else:
        n = n_main.normalized()
    ca = (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist)
    ca = max(-1.0, min(1.0, ca))
    sa = math.sqrt(1 - ca * ca)
    K = P + L1 * (ca * u + sa * n)
    Eend = P + u * dist
    G_up = align(d["a0"], d["f0"], (K - P).normalized(), n)
    G_lo = align(d["s0"], d["f0"], (Eend - K).normalized(), n)
    return G_up, G_lo, reach_err

# ---------------- machado (prop) ----------------
# transform do machado no espaço da armature, na pose de REPOUSO (independe da pose atual)
_hb = BONES[AXE.parent_bone]
AXE_LOCAL_ARM = (_hb.matrix_local @ Matrix.Translation((0, _hb.length, 0))
                 @ AXE.matrix_parent_inverse @ AXE.matrix_basis)
GRIP0 = AXE_LOCAL_ARM.translation.copy()           # pegada da mão direita (origem do machado)
_ax3 = AXE_LOCAL_ARM.to_3x3()
AXE_SCALE = _ax3.col[1].length                     # cm por unidade da malha
SHAFT0 = _ax3.col[1].normalized()
BLADE0 = _ax3.col[0].normalized()
AXE_ALIGN = align(SHAFT0, BLADE0, Vector((0, 0, 1)), Vector((0, 1, 0)))
_vs = [AXE_LOCAL_ARM @ v.co for v in AXE.data.vertices]
AXE_PTS = [v - GRIP0 for v in _vs]                 # vértices relativos à pegada (repouso)
def axe_point(local_y):
    """Ponto no eixo do cabo, em coordenadas da malha (cm do FBX), relativo à pegada, em repouso."""
    return SHAFT0 * (local_y * AXE_SCALE)

def axe_rot(pitch, yaw, roll):
    """pitch: ângulo do cabo acima da horizontal (frente); yaw: gira o plano; roll: em torno do cabo."""
    return rot('Y', yaw) @ rot('X', -pitch) @ rot('Z', roll) @ AXE_ALIGN

def axe_lowest(G, grip):
    return min((grip + G @ p).y for p in AXE_PTS)

# orientação de repouso do machado expressa em (pitch, yaw, roll) de axe_rot()
_e = AXE_ALIGN.inverted().to_euler('ZXY')
AXE_REST_ROT = (-math.degrees(_e.x), math.degrees(_e.y), math.degrees(_e.z))

# relação mão direita <-> machado (constante)
WRIST_R_OFF = H["hand.r"] - GRIP0
_lo = min(p.dot(SHAFT0) for p in AXE_PTS)
_pm = [p for p in AXE_PTS if p.dot(SHAFT0) < _lo + 1.0]
POMMEL = sum(_pm, Vector()) / len(_pm)             # ponta inferior do cabo, relativa à pegada (repouso)
ELBOW_REF_C = Vector((-0.3, -0.7, -0.65)).normalized()   # cotovelo direito "natural" (baixo/trás/fora) no referencial do peito
REACH_SOFT = (0.92, 0.975)                          # FK: alcance do punho (fração do braço) começa a saturar / limite
def mirror_x(v): return Vector((-v.x, v.y, v.z))
HAND_R_DIR0 = (T["hand.r"] - H["hand.r"]).normalized()
HAND_L_DIR0 = (T["hand.l"] - H["hand.l"]).normalized()
PALM_R0 = Vector((1, 0, 0))   # palma direita olha para o centro do corpo (+X)
PALM_L0 = Vector((-1, 0, 0))

# ---------------- pontos de contato (sola das botas e pelve), em repouso ----------------
_BODY = bpy.data.objects["Orc_Warrior_Combined3"]
_BODY_TO_ARM = MW_INV @ _BODY.matrix_world
_gi = {vg.index: vg.name for vg in _BODY.vertex_groups}
FOOT_PTS = {"l": [], "r": []}
PELVIS_PTS = []
for _v in _BODY.data.vertices:
    if not _v.groups: continue
    _g = _gi[max(_v.groups, key=lambda x: x.weight).group]
    _p = _BODY_TO_ARM @ _v.co
    for _s in ("l", "r"):
        if _g in ("foot." + _s, "toes_01." + _s) and _p.y < 12.0:
            FOOT_PTS[_s].append((_g.startswith("toes"), _p))
    if _g == "root.x":
        PELVIS_PTS.append(_p)

def foot_lowest(side, ankle, Gf, Gt):
    th = ankle + Gf @ (H["toes_01." + side] - H["foot." + side])
    best = 9e9
    for is_toe, p in FOOT_PTS[side]:
        y = (th + Gt @ (p - H["toes_01." + side])).y if is_toe else (ankle + Gf @ (p - H["foot." + side])).y
        if y < best: best = y
    return best

# ---------------- interpolação de trilhas ----------------
def _ease(mode, t):
    if mode == 'L': return t
    if mode == 'I': return t ** 2.4
    if mode == 'I3': return t ** 3.2
    if mode == 'O': return 1 - (1 - t) ** 2.4
    if mode == 'IO': return t * t * (3 - 2 * t)
    if mode == 'C': return 0.0
    return None

def _as_list(v): return list(v) if isinstance(v, (tuple, list, Vector)) else [v]

class Track:
    def __init__(self, keys):
        keys = sorted(keys, key=lambda k: k[0])
        self.f = [k[0] for k in keys]
        self.v = [_as_list(k[1]) for k in keys]
        self.m = [(k[2] if len(k) > 2 else 'S') for k in keys]
        self.dim = len(self.v[0])
        n = len(self.f)
        self.tan = [[0.0] * self.dim for _ in range(n)]
        for c in range(self.dim):
            d = [(self.v[i + 1][c] - self.v[i][c]) / (self.f[i + 1] - self.f[i]) for i in range(n - 1)]
            for i in range(n):
                if i == 0 or i == n - 1:
                    t = 0.0
                else:
                    if d[i - 1] * d[i] <= 0: t = 0.0
                    else:
                        h0 = self.f[i] - self.f[i - 1]; h1 = self.f[i + 1] - self.f[i]
                        w1 = 2 * h1 + h0; w2 = h1 + 2 * h0
                        t = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
                self.tan[i][c] = t
    def __call__(self, fr):
        f, v = self.f, self.v
        if fr <= f[0]: out = v[0]
        elif fr >= f[-1]: out = v[-1]
        else:
            i = max(j for j in range(len(f) - 1) if f[j] <= fr)
            h = f[i + 1] - f[i]; t = (fr - f[i]) / h
            e = _ease(self.m[i], t)
            if e is not None:
                out = [a + (b - a) * e for a, b in zip(v[i], v[i + 1])]
            else:
                h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t
                h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
                out = [h00 * v[i][c] + h10 * h * self.tan[i][c] + h01 * v[i + 1][c] + h11 * h * self.tan[i + 1][c]
                       for c in range(self.dim)]
        return out[0] if self.dim == 1 else out

# ---------------- anatomia do punho ----------------
# Referencial de repouso de cada mão: eixo de torção = antebraço (pronação/supinação),
# eixo de flexão ~ frente (Z) e eixo de desvio radial/ulnar ortogonal aos dois.
def _wrist_frame(side):
    t = (H["hand." + side] - H["forearm_stretch." + side]).normalized()
    f = Vector((0, 0, 1)); f = (f - t * f.dot(t)).normalized()
    return t, f, t.cross(f)
WRIST_FRAME = {s: _wrist_frame(s) for s in ("l", "r")}

def hand_anat(Dh, side):
    """Decompõe a rotação relativa mão/antebraço (delta no referencial de repouso) em
    (torção, flexão, desvio) em graus. Torção = giro do antebraço; flexão/desvio = punho."""
    t, f, d = WRIST_FRAME[side]
    q = Dh.to_quaternion()
    if q.w < 0: q = -q
    v = Vector((q.x, q.y, q.z))
    tw = Quaternion((q.w, *(t * v.dot(t)))).normalized()
    sw = q @ tw.inverted()
    twist = math.degrees(2 * math.atan2(Vector((tw.x, tw.y, tw.z)).dot(t), tw.w))
    twist = (twist + 180.0) % 360.0 - 180.0
    if sw.w < 0: sw = -sw
    ax = sw.axis * sw.angle if sw.angle > 1e-9 else Vector((0, 0, 0))
    sgn = 1.0 if side == "r" else -1.0
    return twist, math.degrees(ax.dot(f)) * sgn, math.degrees(ax.dot(d))

# limites naturais (graus) usados para manter o punho/antebraço plausíveis (e dentro dos músculos da Unity)
ANAT_LIM = {"twist": 58.0, "flex": 50.0, "dev": 38.0}

def anat_compose(tw, fl, dv, side):
    t, f, d = WRIST_FRAME[side]
    sgn = 1.0 if side == "r" else -1.0
    q_tw = Quaternion(t, math.radians(tw))
    vec = f * (math.radians(fl) * sgn) + d * math.radians(dv)
    q_sw = Quaternion(vec.normalized(), vec.length) if vec.length > 1e-9 else Quaternion()
    return (q_sw @ q_tw).to_matrix()

NAT_CLAMP = {"twist": 60.0, "flex": 50.0, "dev": 35.0}
SWING_MAX = 55.0          # dobra total do punho (flexão+desvio)

# Modelo linear dos músculos Humanoid da Unity (calibrado por regressão contra o avatar do orc, R² 0,93–0,99):
# músculo ≈ a·torção + b·flexão + c·desvio + d·torção_do_braço + e   (ângulos em graus, de hand_anat/arm_twist)
MUSCLE_FIT = {
    "r": {"fore_tw": (0.01121, 0.00008, 0.00002, -0.00014, 0.14845), "down_up": (0.00095, -0.00516, -0.00932, -0.00108, 0.04149),
          "in_out": (-0.01604, 0.00872, -0.0279, -0.00313, 0.23652), "arm_tw": (-0.00251, -0.0017, -0.00174, 0.0098, 0.13428)},
    "l": {"fore_tw": (-0.01117, -0.00021, 0.00033, -0.00036, 0.16153), "down_up": (-0.00368, -0.00817, -0.00812, 0.00004, -0.11085),
          "in_out": (-0.00312, 0.01512, -0.02319, 0.00222, -0.07291), "arm_tw": (-0.00186, -0.00105, 0.0014, -0.00993, 0.07087)},
}
ARM_AXIS = {s: (H["forearm_stretch." + s] - H["arm_stretch." + s]).normalized() for s in ("l", "r")}

def arm_twist(Dup, side):
    q = Dup.to_quaternion()
    if q.w < 0: q = -q
    return math.degrees(2 * math.atan2(Vector((q.x, q.y, q.z)).dot(ARM_AXIS[side]), q.w))

def muscles(side, tw, fl, dv, at):
    return {k: c[0] * tw + c[1] * fl + c[2] * dv + c[3] * at + c[4] for k, c in MUSCLE_FIT[side].items()}

def muscle_cost(side, tw, fl, dv, at, lim=0.95):
    m = muscles(side, tw, fl, dv, at)
    return sum((v / lim) ** 2 * 0.2 + 30.0 * max(0.0, abs(v) - lim) ** 2 for v in m.values())

def project_hand(side, tw, fl, dv, lim_io=1.0, lim=0.95):
    """Projeta (torção, flexão, desvio) para que os músculos previstos do punho fiquem dentro de ±lim."""
    c = MUSCLE_FIT[side]
    a, _, _, _, e = c["fore_tw"]
    lo, hi = sorted(((-lim - e) / a, (lim - e) / a))
    tw = max(lo, min(hi, tw))
    a, b, cc, _, e = c["in_out"]                      # in_out ≈ a·tw + b·fl + cc·dv + e  -> limita dv
    base = a * tw + b * fl + e
    lo, hi = sorted(((-lim_io - base) / cc, (lim_io - base) / cc))
    dv = max(lo, min(hi, dv))
    a, b, cc, _, e = c["down_up"]                     # down_up ≈ a·tw + b·fl + cc·dv + e -> limita fl
    base = a * tw + cc * dv + e
    lo, hi = sorted(((-lim - base) / b, (lim - base) / b))
    fl = max(lo, min(hi, fl))
    # limites anatômicos rígidos (o modelo linear subestima combinações extremas)
    tw = max(-NAT_CLAMP["twist"], min(NAT_CLAMP["twist"], tw))
    fl = max(-NAT_CLAMP["flex"], min(NAT_CLAMP["flex"], fl))
    dlim = NAT_CLAMP["dev"] * lim_io
    dv = max(-dlim, min(dlim, dv))
    sw = math.hypot(fl, dv)
    if sw > SWING_MAX * lim_io:
        k = SWING_MAX * lim_io / sw; fl *= k; dv *= k
    return tw, fl, dv

def natural_right(P, Hp, grip, A, knee_wrist, wk, info, Gsh):
    """Mão direita anatômica: escolhe o giro do cotovelo e projeta a orientação do machado
    (presa à mão) para dentro dos limites de torção/flexão/desvio, o mais perto possível de A."""
    sh = Hp["arm_stretch.r"]; pole0 = Vector(P["elbow_r"])
    prev = ELBOW_PREV.get("r")
    Aq = A.to_quaternion()
    def wrist_for(Ax):
        w = grip + Ax @ WRIST_R_OFF
        return w.lerp(knee_wrist, wk) if wk > 0.0 else w
    def ev(phi, W):
        axis = (W - sh).normalized()
        pr = Matrix.Rotation(math.radians(phi), 3, axis) @ pole0
        Gu, Gf, _ = solve_limb("arm_r", sh, W, pr)
        tw, fl, dv = hand_anat(Gf.transposed() @ A, "r")
        lim_io = P.get("nat_dev", NAT_CLAMP["dev"]) / NAT_CLAMP["dev"]      # 35° -> In-Out 1,0
        tw_c, fl_c, dv_c = project_hand("r", tw, fl, dv, lim_io)
        An = Gf @ anat_compose(tw_c, fl_c, dv_c, "r")
        err = math.degrees(An.to_quaternion().rotation_difference(Aq).angle)
        err = min(err, 360.0 - err)
        at = arm_twist(Gsh.transposed() @ Gu, "r")
        m_arm = muscles("r", tw_c, fl_c, dv_c, at)["arm_tw"]
        c = (err / P.get("nat_err", 12.0)) ** 2 + (phi / 80.0) ** 2 + 0.5 * muscle_cost("r", tw_c, fl_c, dv_c, at)
        c += 40.0 * max(0.0, abs(m_arm) - 0.9) ** 2                         # torção do braço no ombro
        if prev is not None: c += ((phi - prev) / 25.0) ** 2
        return c, An, pr, phi
    A_cur = A
    best = None
    for _ in range(2):
        W = wrist_for(A_cur)
        best = min((ev(k * 6.0, W) for k in range(-15, 16)), key=lambda r: r[0])
        for step in (3.0, 1.5, 0.75):
            best = min((ev(best[3] + i * step, W) for i in (-1, 0, 1)), key=lambda r: r[0])
        A_cur = best[1]
    ELBOW_PREV["r"] = best[3]
    info["elbow_phi_r"] = best[3]
    return A_cur, best[2]

def anat_cost(Dh, side):
    tw, fl, dv = hand_anat(Dh, side)
    c = 0.0
    for v, lim in ((tw, ANAT_LIM["twist"]), (fl, ANAT_LIM["flex"]), (dv, ANAT_LIM["dev"])):
        c += (v / lim) ** 2 + 25.0 * max(0.0, abs(v) / lim - 1.0) ** 2
    return c

# ---------------- avaliação de uma pose ----------------
ELBOW_PREV = {}          # último giro escolhido pelo cotovelo automático (avaliar frames em ordem)
AXE_PREV = {}            # último ajuste (pitch, roll) da pegada natural
LEFT_PREV = {}           # último giro da mão esquerda em torno do cabo
def reset_state():
    ELBOW_PREV.clear(); AXE_PREV.clear(); LEFT_PREV.clear()

# punho esquerdo (espelhado) tem o eixo do cabo espelhado; alinha ao eixo real do cabo
Q_LEFT = mirror_x(SHAFT0).rotation_difference(SHAFT0).to_matrix()

_D0R = (T["hand.r"] - H["hand.r"]).normalized()
_D0L = (T["hand.l"] - H["hand.l"]).normalized()

def _wrist_swings(P, Hp, grip, Gx):
    """Flexão dos punhos (graus) para uma orientação candidata do machado, com os polos autorais."""
    wr = grip + Gx @ WRIST_R_OFF
    _, Gl_r, _ = solve_limb("arm_r", Hp["arm_stretch.r"], wr, Vector(P["elbow_r"]))
    sr = math.degrees((Gl_r @ _D0R).angle(Gx @ _D0R))
    return sr, 0.0

def natural_axe(P, Hp, grip, aw, info):
    """Ajusta pitch/roll do machado (em torno do valor autoral) para punhos naturais."""
    p0, yaw, r0 = P["axe_rot"]
    prev = AXE_PREV.get("v")
    def cost(dp, dr):
        sr, sl = _wrist_swings(P, Hp, grip, axe_rot(p0 + dp, yaw, r0 + dr))
        c = (max(0.0, sr - 25.0) / 30.0) ** 2 + (max(0.0, sl - 25.0) / 30.0) ** 2
        c += (dp / 40.0) ** 2 + (dr / 50.0) ** 2
        if prev is not None: c += ((dp - prev[0]) / 20.0) ** 2 + ((dr - prev[1]) / 20.0) ** 2
        return c
    best = min((cost(dp, dr), dp, dr) for dp in range(-24, 25, 6) for dr in range(-60, 61, 10))
    _, bp, br = best
    for step in (4.0, 2.0, 1.0):
        cand = [(cost(bp + i * step, br + j * step), bp + i * step, br + j * step) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        _, bp, br = min(cand)
    AXE_PREV["v"] = (bp, br)
    info["axe_auto"] = (round(bp, 1), round(br, 1))
    return axe_rot(p0 + bp * aw, yaw, r0 + br * aw)

def evaluate(P):
    """P: dict de parâmetros já avaliados no frame. Retorna (quats, root_loc, info)."""
    D = {n: I3.copy() for n in ORDER}
    D["root.x"] = E(*P["hip_rot"])
    for b, k in (("spine_01.x", "sp1"), ("spine_02.x", "sp2"), ("spine_03.x", "sp3"),
                 ("neck.x", "neck"), ("head.x", "head")):
        D[b] = E(*P[k])
    sl, fl = P["clav_l"]; sr, fr_ = P["clav_r"]
    D["shoulder.l"] = rot('Y', -fl) @ rot('Z', sl)
    D["shoulder.r"] = rot('Y', fr_) @ rot('Z', -sr)

    G = {}; Hp = {}
    root_off = Vector(P["hip_pos"])
    def fk(n):
        p = PARENT[n]
        if p is None:
            G[n] = D[n]; Hp[n] = H[n] + root_off
        else:
            G[n] = G[p] @ D[n]; Hp[n] = Hp[p] + G[p] @ (H[n] - H[p])
    for n in ORDER:
        if n.startswith(("arm_", "forearm_", "hand.", "thigh_", "leg_", "foot.", "toes_")):
            continue
        fk(n)
    info = {}
    info["Hp"] = Hp; info["G"] = G

    # ---- pernas
    for side in ("l", "r"):
        up, lo, ft = LIMBS["leg_" + side]
        Hp[up] = Hp["root.x"] + G["root.x"] @ (H[up] - H["root.x"])
        tgt = Vector(P["foot_" + side])
        fr3 = P["footrot_" + side]
        Gf = E(*fr3)
        Gt = E(P["toe_" + side], fr3[1], 0.0)   # dedos: pitch global (0 = apoiados no chão)
        plant = P.get("plant_" + side, 1.0)
        if plant > 0.0:
            # encosta a sola no chão (y = 0) ajustando a altura do tornozelo
            tgt.y += -foot_lowest(side, tgt, Gf, Gt) * plant
        tgt.y += P.get("lift_" + side, 0.0)
        Gu, Gl, err = solve_limb("leg_" + side, Hp[up], tgt, Vector(P["knee_" + side]))
        info["foot_low_" + side] = foot_lowest(side, Hp[up] + (Gu @ (H[lo] - H[up])) + Gl @ (H[ft] - H[lo]), Gf, Gt)
        G[up], G[lo], G[ft], G["toes_01." + side] = Gu, Gl, Gf, Gt
        D[up] = G["root.x"].transposed() @ Gu; D[lo] = Gu.transposed() @ Gl
        D[ft] = Gl.transposed() @ Gf; D["toes_01." + side] = Gf.transposed() @ Gt
        info["reach_leg_" + side] = err
        Hp[lo] = Hp[up] + Gu @ (H[lo] - H[up])
        Hp[ft] = Hp[lo] + Gl @ (H[ft] - H[lo])

    for side in ("l", "r"):
        up, sh = "arm_stretch." + side, "shoulder." + side
        Hp[up] = Hp[sh] + G[sh] @ (H[up] - H[sh])
    floor = P.get("axe_floor", 0.0)
    contact = P.get("axe_contact", 0.0)

    def floor_fix(Gx, gp):
        """Distância vertical a somar à pegada: impede atravessar o chão e, com contato, encosta."""
        d = floor - axe_lowest(Gx, gp)
        return max(d, 0.0) + (min(d, 0.0) * contact)

    # ---- machado / mão direita: modo "prop" (machado guia a mão) <-> modo relativo ao antebraço
    wfk = P.get("rh_fk", 0.0)
    grip_d = Vector(P["axe_grip"])
    aw = P.get("axe_auto", 0.0)
    if "axe_G" in P:
        Gaxe_d = P["axe_G"]
    elif aw > 0.0 and P.get("rh_nat", 1.0) <= 0.0:
        Gaxe_d = natural_axe(P, Hp, grip_d, aw, info)
    else:
        AXE_PREV.clear()
        Gaxe_d = axe_rot(*P["axe_rot"])
    wch = P.get("axe_chest", 0.0)
    if wch > 0.0:
        # machado relativo ao peito (ex.: relação braço/machado do idle de combate em outra postura de corpo)
        Gc = G["spine_03.x"]
        gch = Hp["arm_stretch.r"] + Gc @ Vector(P["axe_grip_c"])
        Gch = Gc @ Quaternion(P["axe_q_c"]).normalized().to_matrix()
        Gaxe_d = Gaxe_d.to_quaternion().slerp(Gch.to_quaternion(), wch).to_matrix()
        grip_d = grip_d.lerp(gch, wch)
    wc = P.get("axe_carry", 0.0)
    if wc > 0.0:
        # "carregar": machado na relação de repouso com o peito (como no idle de combate)
        Gc = G["spine_03.x"]
        gc = Hp["arm_stretch.r"] + Gc @ (GRIP0 - H["arm_stretch.r"])
        Gaxe_d = Gaxe_d.to_quaternion().slerp(Gc.to_quaternion(), wc).to_matrix()
        grip_d = grip_d.lerp(gc, wc)
    info["axe_A"] = Gaxe_d.copy(); info["axe_g"] = grip_d.copy()      # alvo autoral (antes da projeção anatômica)
    # mão direita anatômica: a orientação do machado (presa à mão) é projetada para limites naturais do punho
    wn = P.get("rh_nat", 1.0) if wfk < 1.0 else 0.0
    pole_r_nat = None
    knee_w = None; wk_ = 0.0
    if wn > 0.0:
        wk_ = P.get("rh_knee", 0.0)
        knee_w = Hp["leg_stretch.r"] + Vector(P["rh_knee_off"]) if wk_ > 0.0 else None
        Gn, pole_r_nat = natural_right(P, Hp, grip_d, Gaxe_d, knee_w, wk_, info, G["shoulder.r"])
        Gaxe_d = Gn if wn >= 1.0 else Gaxe_d.to_quaternion().slerp(Gn.to_quaternion(), wn).to_matrix()
    dy0 = floor_fix(Gaxe_d, grip_d)
    if wn > 0.0 and abs(dy0) > 0.5:
        # o chão moveu a pegada: refaz a projeção anatômica com a pegada já corrigida
        g2 = grip_d + Vector((0, dy0, 0))
        Gn, pole_r_nat = natural_right(P, Hp, g2, Gn, knee_w, wk_, info, G["shoulder.r"])
        Gaxe_d = Gn if wn >= 1.0 else Gaxe_d.to_quaternion().slerp(Gn.to_quaternion(), wn).to_matrix()
    grip_d.y += floor_fix(Gaxe_d, grip_d)
    pole_r_fk = None
    if wfk > 0.0:
        # modo FK: o braço é autoral (punho, giro do cotovelo e punho anatômico) e o machado acompanha a mão
        sh_r = Hp["arm_stretch.r"]; Gc = G["spine_03.x"]
        wr = sh_r + Gc @ Vector(P["rh_pos"]) if "rh_pos" in P else Vector(P["wrist_r"])
        # alcance com saturação suave: o cotovelo nunca trava totalmente reto (dobra mínima ~25°)
        L_r = LIMB_REST["arm_r"]["L1"] + LIMB_REST["arm_r"]["L2"]
        v_ = wr - sh_r; x_ = v_.length / L_r
        soft = P.get("rh_soft", 1.0)                      # 0 nas bordas (impactos): braço exatamente como no golpe
        if x_ > REACH_SOFT[0] and soft > 0.0:
            a_, b_ = REACH_SOFT
            ws = sh_r + v_.normalized() * L_r * (a_ + (b_ - a_) * math.tanh((x_ - a_) / (b_ - a_)))
            wr = wr.lerp(ws, soft)
        rel = anat_compose(*P["rh_anat"], "r") if "rh_anat" in P else E(*P["rh_rel"])
        pw = P.get("rh_pivot", 0.0)                       # bengala: a ponta do cabo fica parada no chão
        piv = Vector(P.get("pivot_pt", (0.0, 0.0, 0.0)))
        def pole_for(w):
            if "rh_swivel" not in P: return Vector(P["elbow_r"])
            ax = (w - sh_r).normalized()
            return Matrix.Rotation(math.radians(P["rh_swivel"]), 3, ax) @ (Gc @ ELBOW_REF_C)
        def fk_solve(w, pivot):
            # Mais iterações amortecidas são opcionais para o apoio ajoelhado do despertar.
            for _ in range(int(P.get("rh_pivot_steps", 16))):
                _, Gl_, _ = solve_limb("arm_r", sh_r, w, pole_for(w))
                Ga = Gl_ @ rel
                gp = w - Ga @ WRIST_R_OFF
                d = (piv - (gp + Ga @ POMMEL)) if pivot else Vector((0, 0, 0))
                d.y += max(0.0, floor - axe_lowest(Ga, gp + d))      # só impede atravessar o chão (sem puxar)
                if d.length < 0.01: break
                w = w + d * P.get("rh_pivot_damp", 1.0)
            return w
        if 0.0 < pw < 1.0:
            wr = fk_solve(wr.lerp(fk_solve(wr, True), pw), False)
        else:
            wr = fk_solve(wr, pw > 0.0)
        pole_r_fk = pole_for(wr)
        _, Gl_, _ = solve_limb("arm_r", sh_r, wr, pole_r_fk)
        Gaxe_f = Gl_ @ rel
        grip_f = wr - Gaxe_f @ WRIST_R_OFF
        # giro equivalente para o cotovelo anatômico (continuidade quando o FK devolve o controle)
        ax_ = (wr - sh_r).normalized(); p0_ = Vector(P["elbow_r"])
        a_ = (p0_ - ax_ * p0_.dot(ax_)); b_ = (pole_r_fk - ax_ * pole_r_fk.dot(ax_))
        if a_.length > 1e-6 and b_.length > 1e-6:
            ELBOW_PREV["r"] = math.degrees(math.atan2(ax_.dot(a_.cross(b_)), a_.dot(b_)))
        if wfk >= 1.0:
            Gaxe, grip = Gaxe_f, grip_f
        else:
            Gaxe = Gaxe_d.to_quaternion().slerp(Gaxe_f.to_quaternion(), wfk).to_matrix()
            grip = grip_d.lerp(grip_f, wfk)
            grip.y += max(floor - axe_lowest(Gaxe, grip), 0.0)
    else:
        Gaxe, grip = Gaxe_d, grip_d
    info["axe_low"] = axe_lowest(Gaxe, grip)
    wk = P.get("rh_knee", 0.0)
    if wk > 0.0 and wfk < 1.0:
        # punho direito apoiado no joelho direito (o machado acompanha)
        wr_k = Hp["leg_stretch.r"] + Vector(P["rh_knee_off"])
        grip = grip.lerp(wr_k - Gaxe @ WRIST_R_OFF, wk * (1.0 - wfk))
        grip.y += max(floor - axe_lowest(Gaxe, grip), 0.0)
    info["axe_low"] = axe_lowest(Gaxe, grip)
    wrist_r = grip + Gaxe @ WRIST_R_OFF
    G_hand_r = Gaxe

    # ---- mão esquerda: livre (relativa ao antebraço) <-> no cabo do machado
    w = P["lh_w"]
    lgrip = grip + Gaxe @ axe_point(P["lh_slide"])
    hr_dir = G_hand_r @ HAND_R_DIR0
    palm_r = G_hand_r @ PALM_R0
    # A mão esquerda NÃO é presa ao machado na Unity: ela envolve o cabo em qualquer ângulo (theta) em torno dele.
    shaft_w = (Gaxe @ SHAFT0).normalized()
    def left_on_shaft(theta):
        Gl_ = Matrix.Rotation(math.radians(theta), 3, shaft_w) @ Gaxe @ Q_LEFT
        return Gl_, lgrip + Gl_ @ mirror_x(WRIST_R_OFF)
    theta = 0.0
    if w > 0.0:
        prev_t = LEFT_PREV.get("t")
        pole_l = Vector(P["elbow_l"])
        def tcost(t):
            Gl_, wl_ = left_on_shaft(t)
            Gu_, Gf_, _ = solve_limb("arm_l", Hp["arm_stretch.l"], wl_, pole_l)
            tw_, fl_, dv_ = hand_anat(Gf_.transposed() @ Gl_, "l")
            c = P.get("lh_muscle_weight", 1.0) * muscle_cost("l", tw_, fl_, dv_, arm_twist(G["shoulder.l"].transposed() @ Gu_, "l"),
                    lim=P.get("lh_muscle_limit", 0.95)) + anat_cost(Gf_.transposed() @ Gl_, "l")
            if prev_t is not None:
                dt = (t - prev_t + 180.0) % 360.0 - 180.0
                c += (dt / 25.0) ** 2
            return c
        best_t = min((tcost(k * 15.0), k * 15.0) for k in range(-12, 12))[1]
        for step in (7.5, 3.75, 1.9, 0.95):
            best_t = min((tcost(best_t + i * step), best_t + i * step) for i in (-1, 0, 1))[1]
        theta = best_t
        LEFT_PREV["t"] = theta
    else:
        LEFT_PREV.clear()
    info["lh_theta"] = round(theta, 1)
    G_hand_l_axe, wrist_l_axe = left_on_shaft(theta)
    # lh_pos: posição do punho relativa à articulação do ombro esquerdo, no referencial do peito
    lh_free = Hp["arm_stretch.l"] + G["spine_03.x"] @ Vector(P["lh_pos"])
    wkl = P.get("lh_knee", 0.0)
    if wkl > 0.0:
        lh_free = lh_free.lerp(Hp["leg_stretch.l"] + Vector(P["lh_knee_off"]), wkl)
    wrist_l = lh_free.lerp(wrist_l_axe, w)

    # ---- braços
    for side, wrist, pole in (("r", wrist_r, P["elbow_r"]), ("l", wrist_l, P["elbow_l"])):
        up, lo, hd = LIMBS["arm_" + side]
        sh = "shoulder." + side
        pole = Vector(pole)
        d0 = (T[hd] - H[hd]).normalized()
        auto = P.get("elbow_auto_" + side, 0.0)
        target_hand = G_hand_r if side == "r" else (G_hand_l_axe if w > 0.0 else None)
        if side == "r" and pole_r_nat is not None:
            pole = pole_r_nat.copy(); auto = 0.0           # giro já escolhido pela mão anatômica
        if side == "r" and pole_r_fk is not None:
            pole = pole_r_fk.copy() if wfk >= 1.0 else pole.normalized().lerp(pole_r_fk.normalized(), wfk)
            auto *= (1.0 - wfk)
        if auto > 0.0 and target_hand is not None:
            # procura o giro do cotovelo (em torno do eixo ombro->punho) que minimiza a flexão do punho
            axis = (wrist - Hp[up]).normalized()
            hd_dir = target_hand @ d0
            prev = ELBOW_PREV.get(side)
            def cost(phi):
                pr = Matrix.Rotation(math.radians(phi), 3, axis) @ pole
                Gu_, Gl_, _ = solve_limb("arm_" + side, Hp[up], wrist, pr)
                tw_, fl_, dv_ = hand_anat(Gl_.transposed() @ target_hand, side)
                c = muscle_cost(side, tw_, fl_, dv_, arm_twist(G[sh].transposed() @ Gu_, side)) + anat_cost(Gl_.transposed() @ target_hand, side) + (phi / 55.0) ** 2
                if prev is not None: c += ((phi - prev) / 30.0) ** 2   # coerência temporal (sem saltos)
                return c
            best = min((cost(k * 3.0), k * 3.0) for k in range(-30, 31))
            a_, b_ = best[1] - 3.0, best[1] + 3.0
            for _ in range(14):
                m1 = a_ + (b_ - a_) / 3; m2 = b_ - (b_ - a_) / 3
                if cost(m1) < cost(m2): b_ = m2
                else: a_ = m1
            ELBOW_PREV[side] = 0.5 * (a_ + b_)
            phi = 0.5 * (a_ + b_) * (auto * (min(1.0, w) if side == "l" else 1.0))   # entra suave ao agarrar o cabo
            pole = Matrix.Rotation(math.radians(phi), 3, axis) @ pole
            info["elbow_phi_" + side] = phi
        Gu, Gl, err = solve_limb("arm_" + side, Hp[up], wrist, pole)
        if side == "r":
            Ghand = G_hand_r
        else:
            Gfree = Gl @ E(*P["lh_rel"])
            if w <= 0.0: Ghand = Gfree
            elif w >= 1.0: Ghand = G_hand_l_axe
            else: Ghand = Gfree.to_quaternion().slerp(G_hand_l_axe.to_quaternion(), w).to_matrix()
        G[up], G[lo], G[hd] = Gu, Gl, Ghand
        D[up] = G[sh].transposed() @ Gu; D[lo] = Gu.transposed() @ Gl; D[hd] = Gl.transposed() @ Ghand
        info["reach_arm_" + side] = err
        # flexão (swing) e torção do punho em relação ao antebraço
        dq = D[hd].to_quaternion()
        d0 = (T[hd] - H[hd]).normalized()
        swing = math.degrees(d0.angle(D[hd] @ d0))
        info["wrist_" + side] = (round(swing, 1), round(math.degrees(dq.angle), 1))

    quats = {}
    for n in ORDER:
        q = (R[n].transposed() @ D[n] @ R[n]).to_quaternion()
        quats[n] = q
    info["joint_deg"] = {n: round(math.degrees(D[n].to_quaternion().angle), 1) for n in ORDER}
    info["axe_G"] = Gaxe; info["grip"] = grip
    info["D"] = D
    info["pelvis_low"] = min((Hp["root.x"] + G["root.x"] @ (p - H["root.x"])).y for p in PELVIS_PTS)
    loc = R["root.x"].transposed() @ root_off
    return quats, loc, info

# ---------------- pose (quatérnios locais) -> parâmetros do solver ----------------
def controls_from_pose(quats, root_loc):
    """Converte uma pose do rig (rotation_quaternion por osso + location do root.x) nos parâmetros
    de evaluate(). Usado para terminar o start_01 exatamente na pose do idle de combate."""
    D = {n: R[n] @ Quaternion(quats[n]).to_matrix() @ R[n].transposed() for n in ORDER}
    root_off = R["root.x"] @ Vector(root_loc)
    G = {}; Hp = {}
    for n in ORDER:
        p = PARENT[n]
        if p is None: G[n] = D[n]; Hp[n] = H[n] + root_off
        else: G[n] = G[p] @ D[n]; Hp[n] = Hp[p] + G[p] @ (H[n] - H[p])
    def eul(M):                                   # E(p, y, r) = Ry @ Rx @ Rz
        e = M.to_euler('ZXY')
        return (math.degrees(e.x), math.degrees(e.y), math.degrees(e.z))
    def pole(a, b, c):
        u = (Hp[c] - Hp[a]).normalized()
        v = Hp[b] - Hp[a]
        return tuple((v - u * v.dot(u)).normalized())
    P = {"hip_pos": tuple(root_off), "hip_rot": eul(D["root.x"])}
    for b, k in (("spine_01.x", "sp1"), ("spine_02.x", "sp2"), ("spine_03.x", "sp3"), ("neck.x", "neck"), ("head.x", "head")):
        P[k] = eul(D[b])
    el, er = eul(D["shoulder.l"]), eul(D["shoulder.r"])
    P["clav_l"] = (el[2], -el[1]); P["clav_r"] = (-er[2], er[1])
    for s in ("l", "r"):
        P["foot_" + s] = tuple(Hp["foot." + s])
        P["footrot_" + s] = eul(G["foot." + s])
        P["toe_" + s] = eul(G["toes_01." + s])[0]
        P["knee_" + s] = pole("thigh_stretch." + s, "leg_stretch." + s, "foot." + s)
        P["elbow_" + s] = pole("arm_stretch." + s, "forearm_stretch." + s, "hand." + s)
    Gx = G["hand.r"]
    P["axe_grip"] = tuple(Hp["hand.r"] - Gx @ WRIST_R_OFF)
    e = (Gx @ AXE_ALIGN.inverted()).to_euler('ZXY')
    P["axe_rot"] = (-math.degrees(e.x), math.degrees(e.y), math.degrees(e.z))
    P["axe_grip_c"] = tuple(G["spine_03.x"].transposed() @ (Vector(P["axe_grip"]) - Hp["arm_stretch.r"]))
    P["axe_q_c"] = tuple((G["spine_03.x"].transposed() @ Gx).to_quaternion())
    P["lh_pos"] = tuple(G["spine_03.x"].transposed() @ (Hp["hand.l"] - Hp["arm_stretch.l"]))
    P["lh_rel"] = eul(D["hand.l"])
    return P

# ---------------- checagem aproximada dos limites do Humanoid (Unity, valores padrão) ----------------
def _sag(d):   # ângulo no plano sagital: 0 = para baixo, + = para frente
    return math.degrees(math.atan2(d.z, -d.y))

def humanoid_check(info):
    D, G = info["D"], info["G"]
    out = {}
    for s in ("l", "r"):
        th, lg, ft = LIMBS["leg_" + s]
        d0 = (H[lg] - H[th]).normalized(); d = G["root.x"].transposed() @ (G[th] @ d0)
        out["hip_flex_" + s] = round(_sag(d) - _sag(d0), 1)                     # limite ~ +90
        s0 = (H[ft] - H[lg]).normalized()
        out["knee_" + s] = round(math.degrees((G[th] @ d0).angle(G[lg] @ s0)) - math.degrees(d0.angle(s0)), 1)  # ~150
        out["foot_" + s] = round(math.degrees(D[ft].to_quaternion().angle), 1)  # ~50
        up, lo, hd = LIMBS["arm_" + s]
        a0 = (H[lo] - H[up]).normalized(); f0 = (H[hd] - H[lo]).normalized()
        out["elbow_" + s] = round(math.degrees((G[up] @ a0).angle(G[lo] @ f0)) - math.degrees(a0.angle(f0)), 1)
        out["wrist_" + s] = info.get("wrist_" + s)
        out["clav_" + s] = round(math.degrees(D["shoulder." + s].to_quaternion().angle), 1)  # ~30
    for b, lim in (("spine_01.x", 40), ("spine_02.x", 40), ("spine_03.x", 20), ("neck.x", 40), ("head.x", 40)):
        out[b] = round(math.degrees(D[b].to_quaternion().angle), 1)
    warn = []
    for s in ("l", "r"):
        if out["hip_flex_" + s] > 125: warn.append(f"hip_flex_{s}={out['hip_flex_' + s]}")
        if out["knee_" + s] > 150: warn.append(f"knee_{s}={out['knee_' + s]}")
        if out["foot_" + s] > 50: warn.append(f"foot_{s}={out['foot_' + s]}")
        if out["elbow_" + s] > 150: warn.append(f"elbow_{s}={out['elbow_' + s]}")
        if out["wrist_" + s] and out["wrist_" + s][0] > 75: warn.append(f"wrist_{s}={out['wrist_' + s]}")
        if out["clav_" + s] > 30: warn.append(f"clav_{s}={out['clav_' + s]}")
    for b, lim in (("spine_01.x", 40), ("spine_02.x", 40), ("spine_03.x", 20), ("neck.x", 40), ("head.x", 40)):
        if out[b] > lim: warn.append(f"{b}={out[b]}")
    out["warn"] = warn
    return out

# ---------------- bake para Action ----------------
def make_action(name, pose_fn, key_frames, cyclic=False, overwrite=True):
    old = bpy.data.actions.get(name)
    if old and overwrite:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    slot = act.slots.new(id_type='OBJECT', name="root")
    layer = act.layers.new("Layer")
    strip = layer.strips.new(type='KEYFRAME')
    cb = strip.channelbags.new(slot)
    samples = {n: [] for n in ORDER}
    locs = []
    infos = []
    prev = {}
    reset_state()
    kset = set(key_frames)
    for fr in range(key_frames[0], key_frames[-1] + 1):   # avalia em ordem (coerência do cotovelo)
        q, loc, info = pose_fn(fr)
        if fr not in kset: continue
        for n in ORDER:
            qq = q[n]
            if n in prev and prev[n].dot(qq) < 0: qq = -qq
            prev[n] = qq
            samples[n].append((fr, qq))
        locs.append((fr, loc)); infos.append((fr, info))
    for n in ORDER:
        path = f'pose.bones["{n}"].rotation_quaternion'
        for i in range(4):
            fc = cb.fcurves.new(path, index=i, group_name=n)
            kp = fc.keyframe_points
            kp.add(len(samples[n]))
            co = []
            for fr, qq in samples[n]: co += [fr, qq[i]]
            kp.foreach_set("co", co)
            for k in kp: k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()
    for i in range(3):
        fc = cb.fcurves.new('pose.bones["root.x"].location', index=i, group_name="root.x")
        kp = fc.keyframe_points
        kp.add(len(locs))
        co = []
        for fr, l in locs: co += [fr, l[i]]
        kp.foreach_set("co", co)
        for k in kp: k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
        fc.update()
    act.frame_range = (key_frames[0], key_frames[-1])
    act.use_frame_range = True
    act.use_cyclic = cyclic
    return act, infos

def reduce_action(act, keep_frames, tol_rot=0.0015, tol_loc=0.05, tol_leg=0.001):
    """Remove chaves redundantes: mantém frames autorais/extremos e adiciona chaves só onde
    a Bézier auto-clamped desviaria da curva original além da tolerância."""
    stats = [0, 0]
    keep_frames = set(keep_frames)
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    kp = fc.keyframe_points
                    f0, f1 = int(kp[0].co.x), int(kp[-1].co.x)
                    frames = list(range(f0, f1 + 1))
                    truth = [fc.evaluate(f) for f in frames]
                    orig_keys = {int(k.co.x) for k in kp}
                    stats[0] += len(kp)
                    if "location" in fc.data_path: tol = tol_loc
                    elif any(b in fc.data_path for b in ("thigh", "leg_stretch", "foot", "toes", "root.x")): tol = tol_leg
                    else: tol = tol_rot
                    if max(truth) - min(truth) < tol:          # canal constante
                        sel = {f0, f1}
                    else:
                        sel = {f0, f1} | (keep_frames & orig_keys)
                        for i in range(1, len(frames) - 1):     # extremos locais
                            a, b, c = truth[i - 1], truth[i], truth[i + 1]
                            if (b - a) * (c - b) < 0 and frames[i] in orig_keys: sel.add(frames[i])
                    for _ in range(60):
                        fs = sorted(sel)
                        kp.clear(); kp.add(len(fs))
                        co = []
                        for f in fs: co += [f, truth[f - f0]]
                        kp.foreach_set("co", co)
                        for k in kp:
                            k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
                        fc.update()
                        err = [abs(fc.evaluate(f) - t) for f, t in zip(frames, truth)]
                        bad = [frames[i] for i in range(1, len(err) - 1)
                               if err[i] > tol and err[i] >= err[i - 1] and err[i] >= err[i + 1]]
                        if not bad: break
                        sel |= set(bad)
                    stats[1] += len(kp)
    return {"keys_before": stats[0], "keys_after": stats[1]}

def shift_action(act, offset):
    """Desloca todas as chaves da ação (ex.: -1 para começar no frame 0, como os clipes do projeto)."""
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points:
                        k.co.x += offset; k.handle_left.x += offset; k.handle_right.x += offset
                    fc.update()
    a, b = act.frame_range
    act.frame_range = (a + offset, b + offset)

def assign(act):
    if not ARM.animation_data: ARM.animation_data_create()
    ARM.animation_data.action = act
    ARM.animation_data.action_slot = act.slots[0]

def reset_pose():
    for pb in ARM.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
