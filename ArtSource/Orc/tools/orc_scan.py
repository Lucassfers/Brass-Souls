# Varredura completa: colisões machado x corpo (por parte do machado) + análise numérica.
import bpy, math
from mathutils.kdtree import KDTree

def axe_hits():
    dg = bpy.context.evaluated_depsgraph_get()
    body = bpy.data.objects["Orc_Warrior_Combined3"]
    ev = body.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
    gi = {vg.index: vg.name for vg in body.vertex_groups}
    nm = mw.to_3x3().inverted().transposed()
    pts = []
    for v, vo in zip(me.vertices, body.data.vertices):
        grp = gi[max(vo.groups, key=lambda x: x.weight).group] if vo.groups else ""
        if grp in ("hand.r", "hand.l", "forearm_stretch.r", "forearm_stretch.l"): continue
        pts.append((mw @ v.co, (nm @ v.normal).normalized(), grp))
    ev.to_mesh_clear()
    kd = KDTree(len(pts))
    for i, p in enumerate(pts): kd.insert(p[0], i)
    kd.balance()
    axe = bpy.data.objects["Orc_Warrior_Axe3"]
    aw = axe.evaluated_get(dg).matrix_world
    hits = {}
    for v in axe.data.vertices:
        p = aw @ v.co
        co, i, d = kd.find(p)
        if d < 0.06 and (p - co).dot(pts[i][1]) < 0:
            part = "pomo" if v.co.y < -20 else "cabo" if v.co.y < 48 else "lamina"
            k = pts[i][2] + "|" + part
            hits[k] = hits.get(k, 0) + 1
    return hits

def optimize(ns, frames, candidates, extra_cost=None):
    """Avalia overrides candidatos nos frames dados (com o estado sequencial até cada frame)."""
    ns["ARM"].animation_data.action = None
    ns["reset_state"]()
    states = {}
    last = max(frames)
    for fr in range(1, last + 1):
        if fr in frames:
            states[fr] = ({k: dict(v) for k, v in (("E", ns["ELBOW_PREV"]), ("A", ns["AXE_PREV"]), ("L", ns["LEFT_PREV"]))})
        ns["pose_start"](fr)
    res = []
    for cand in candidates:
        total = 0.0; det = {}
        for fr in frames:
            for key_, d in (("E", ns["ELBOW_PREV"]), ("A", ns["AXE_PREV"]), ("L", ns["LEFT_PREV"])):
                d.clear(); d.update(states[fr][key_])
            P = ns["sample"](ns["TRACKS"], fr)
            P.update(cand)
            ns["apply_breath"](P, fr, P["breath_amp"]); ns["apply_tremble"](P, fr, P["tremble"])
            q, loc, info = ns["evaluate"](P)
            ns["apply_pose"](ns, q, loc)
            h = axe_hits()
            reach = info["reach_arm_l"] + info["reach_arm_r"] + info["reach_leg_l"] + info["reach_leg_r"]
            c = sum(h.values()) + 20 * reach + 0.05 * max(0, info["wrist_r"][0] - 60)
            if extra_cost: c += extra_cost(info, P)
            total += c; det[fr] = (sum(h.values()), round(reach, 1), info["wrist_r"][0], [round(x, 1) for x in info["grip"]])
        res.append((round(total, 1), cand, det))
    res.sort(key=lambda r: r[0])
    return res

def scan(ns, frames_every=2, thr=3):
    ns["ARM"].animation_data.action = None
    ns["reset_state"]()
    bad = []
    for fr in range(1, ns["END"] + 1):
        q, loc, info = ns["pose_start"](fr)
        if fr % frames_every == 0 or fr == 1:
            ns["apply_pose"](ns, q, loc)
            h = axe_hits()
            n = sum(h.values())
            if n > thr: bad.append((fr, n, max(h, key=h.get)))
    ranges = []
    for fr, n, g in bad:
        if ranges and fr - ranges[-1][1] <= 4:
            ranges[-1][1] = fr; ranges[-1][2] = max(ranges[-1][2], n); ranges[-1][3].add(g)
        else:
            ranges.append([fr, fr, n, {g}])
    return [(a, b, n, sorted(g)) for a, b, n, g in ranges]
