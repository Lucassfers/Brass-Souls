# Ajuste de chaves FK do braço direito: para cada frame-chave, procura (punho relativo ao peito, punho anatômico,
# giro do cotovelo) que leve o machado o mais perto possível da orientação/pegada autorais SEM sair de limites
# anatômicos apertados. O resultado vira chaves literais em orc_anim.py (o braço guia o machado).
# Requer orc_core.py + orc_anim.py no mesmo namespace.
import math
from mathutils import Vector

def fk_match_info(info):
    """Parâmetros FK que reproduzem exatamente a pose atual do braço direito."""
    G, Hp, D = info["G"], info["Hp"], info["D"]
    sh = Hp["arm_stretch.r"]; Gc = G["spine_03.x"]
    wr = info["grip"] + info["axe_G"] @ WRIST_R_OFF
    el = sh + G["arm_stretch.r"] @ (H["forearm_stretch.r"] - H["arm_stretch.r"])
    ax = (wr - sh).normalized()
    a = Gc @ ELBOW_REF_C; b = bend_dir(sh, el, wr)
    a = (a - ax * a.dot(ax)).normalized(); b = (b - ax * b.dot(ax)).normalized()
    sw = math.degrees(math.atan2(ax.dot(a.cross(b)), a.dot(b)))
    return [*(Gc.transposed() @ (wr - sh)), *hand_anat(D["hand.r"], "r"), sw]

def _snap_state():
    return {k: dict(v) for k, v in (("e", ELBOW_PREV), ("a", AXE_PREV), ("l", LEFT_PREV))}

def _set_state(s):
    for k, d in (("e", ELBOW_PREV), ("a", AXE_PREV), ("l", LEFT_PREV)):
        d.clear(); d.update(s[k])

def baseline(frames, upto):
    """Roda a linha do tempo em ordem e guarda, por frame pedido: estado, alvo autoral e casamento FK."""
    reset_state()
    out = {}
    for fr in range(1, upto + 1):
        st = _snap_state() if fr in frames else None
        q, loc, info = pose_start(fr)
        if fr in frames:
            out[fr] = dict(state=st, A=info["axe_A"].copy(), g=info["axe_g"].copy(), match=fk_match_info(info))
    return out

def fk_eval(fr, x, state):
    _set_state(state)
    P = sample(TRACKS, fr)
    apply_breath(P, fr, P["breath_amp"]); apply_tremble(P, fr, P["tremble"])
    # Opt-in da nova levantada: ajusta o punho mantendo a ponta do cabo apoiada.
    pivot = P.get("rh_pivot", 0.0) if P.get("fit_pivot", 0.0) > 0.0 else 0.0
    P.update(rh_fk=1.0, rh_pos=tuple(x[:3]), rh_anat=tuple(x[3:6]), rh_swivel=x[6], rh_pivot=pivot)
    q, loc, info = evaluate(P)
    return info, P

LIM_R = 0.62           # |músculo| alvo do braço direito
_AXE_PTS_S = AXE_PTS[::3]
def head_clearance(info):
    """Menor distância (cm) dos pontos do machado ao centro da cabeça (chifres do capacete inclusos no raio)."""
    G, Hp = info["G"], info["Hp"]
    hd = Hp["head.x"] + G["head.x"] @ ((T["head.x"] - H["head.x"]) * 0.5)
    return min((info["grip"] + info["axe_G"] @ p - hd).length for p in _AXE_PTS_S)

def fk_cost(fr, x, tgt, refs, w_rot=1.0, w_pos=1.0, anat_ref=None, w_anat=0.0, head_min=0.0):
    """refs: lista de (x_vizinho, distância em frames) para continuidade com chaves vizinhas.
    anat_ref/w_anat: punho preferido (ex.: o do idle de combate) quando a orientação do machado importa pouco."""
    info, P = fk_eval(fr, x, tgt["state"])
    D = info["D"]
    e_rot = math.degrees(info["axe_G"].to_quaternion().rotation_difference(tgt["A"].to_quaternion()).angle)
    e_rot = min(e_rot, 360.0 - e_rot)
    e_pos = (info["grip"] - tgt["g"]).length
    c = w_rot * (e_rot / 15.0) ** 2 + w_pos * (e_pos / 6.0) ** 2
    tw, fl, dv = hand_anat(D["hand.r"], "r")
    m = muscles("r", tw, fl, dv, arm_twist(D["arm_stretch.r"], "r"))
    for v in m.values():
        c += 0.3 * (v / LIM_R) ** 2 + 60.0 * max(0.0, abs(v) - LIM_R) ** 2
    c += 0.5 * ((tw / 45.0) ** 2 + (fl / 45.0) ** 2 + (dv / 32.0) ** 2)
    if head_min > 0.0:                                  # machado longe do capacete/chifres
        c += 4.0 * (max(0.0, head_min - head_clearance(info)) / 4.0) ** 2
    if anat_ref is not None and w_anat > 0.0:
        c += w_anat * (((tw - anat_ref[0]) / 12.0) ** 2 + ((fl - anat_ref[1]) / 12.0) ** 2 + ((dv - anat_ref[2]) / 8.0) ** 2)
    # limites anatômicos rígidos (o modelo linear dos músculos tolera dobras de punho exageradas)
    c += 30.0 * ((max(0.0, abs(tw) - 50.0) / 10.0) ** 2 + (max(0.0, abs(fl) - 45.0) / 10.0) ** 2
                 + (max(0.0, abs(dv) - 35.0) / 10.0) ** 2 + (max(0.0, math.hypot(fl, dv) - 52.0) / 10.0) ** 2)
    c += 5.0 * info["reach_arm_r"]
    if P.get("axe_contact", 0.0) <= 0.0:              # fora do contato: folga do chão (o empurrão do chão daria tranco)
        c += 3.0 * (max(0.0, 10.0 - info["axe_low"]) / 4.0) ** 2
    if P["lh_w"] > 0.0:
        c += 3.0 * info["reach_arm_l"] * P["lh_w"]
        tl, fll, dvl = hand_anat(D["hand.l"], "l")
        ml = muscles("l", tl, fll, dvl, arm_twist(D["arm_stretch.l"], "l"))
        for v in ml.values():
            c += P["lh_w"] * (0.2 * (v / 0.7) ** 2 + 40.0 * max(0.0, abs(v) - 0.75) ** 2)
    s = (8.0, 8.0, 8.0, 15.0, 15.0, 15.0, 20.0)
    for xr, gap in refs:
        k = max(1.0, gap / 4.0)
        c += sum(((a - b) / (si * k)) ** 2 for a, b, si in zip(x, xr, s)) * 0.6
    return c, dict(e_rot=round(e_rot, 1), e_pos=round(e_pos, 1), mus={kk: round(v, 2) for kk, v in m.items()},
                   anat=[round(tw, 1), round(fl, 1), round(dv, 1)], reach=round(info["reach_arm_r"], 2),
                   reach_l=round(info["reach_arm_l"], 2), low=round(info["axe_low"], 1))

def fit_key(fr, tgt, refs, **kw):
    x0s = [list(tgt["match"])] + [list(xr) for xr, _ in refs]
    m = list(tgt["match"])
    m[3] = max(-40, min(40, m[3])); m[4] = max(-40, min(40, m[4])); m[5] = max(-30, min(30, m[5]))
    x0s.append(m)
    if kw.get("anat_ref") is not None:
        for xr in [tgt["match"]] + [xr for xr, _ in refs]:
            x0s.append(list(xr[:3]) + list(kw["anat_ref"]) + [xr[6]])
    best = None
    for x0 in x0s:
        c, d = fk_cost(fr, x0, tgt, refs, **kw)
        if best is None or c < best[0]: best = (c, list(x0), d)
    steps = (6.0, 6.0, 6.0, 12.0, 12.0, 12.0, 16.0)
    for scale in (1.0, 0.5, 0.25, 0.12):
        imp = True; it = 0
        while imp and it < 12:
            imp = False; it += 1
            for i in range(7):
                for sgn in (-1, 1):
                    x = list(best[1]); x[i] += sgn * steps[i] * scale
                    c, d = fk_cost(fr, x, tgt, refs, **kw)
                    if c < best[0] - 1e-6: best = (c, x, d); imp = True
    return best

def fit_segment(frames, base, fixed=(), kw_for=None, **kw):
    """frames: frames-chave em ordem; fixed: frames cujo valor é o casamento exato (bordas do segmento).
    Cada chave livre busca continuidade com a chave anterior e com a próxima chave fixa.
    kw_for(fr) -> pesos específicos do frame (sobrepõem kw)."""
    keys = {}; prev = None; pf = None; log = []
    for fr in frames:
        tgt = base[fr]
        k2 = dict(kw); k2.update(kw_for(fr) if kw_for else {})
        if fr in fixed:
            x = list(tgt["match"]); c, d = fk_cost(fr, x, tgt, [], **k2)
        else:
            refs = [(prev, fr - pf)] if prev is not None else []
            nf = next((f for f in frames if f > fr and f in fixed), None)
            if nf is not None: refs.append((base[nf]["match"], nf - fr))
            c, x, d = fit_key(fr, tgt, refs, **k2)
        keys[fr] = [round(v, 2) for v in x]
        log.append((fr, round(c, 2), d))
        prev = x; pf = fr
    return keys, log
