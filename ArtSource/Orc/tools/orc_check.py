# Análise numérica de uma sequência (todas as frames).
import math

def analyze(pose_fn, frames, tracks=None):
    rep = {"reach": [], "axe_pen": [], "foot_pen": [], "warn": {}, "pops": [], "elbow_jump": [], "slide": []}
    reset_state()
    prev_q = None; prev_el = None; prev_foot = None
    for fr in frames:
        q, loc, info = pose_fn(fr)
        for k in ("reach_arm_l", "reach_arm_r", "reach_leg_l", "reach_leg_r"):
            if info[k] > 0.5: rep["reach"].append((fr, k, round(info[k], 1)))
        if info["axe_low"] < -0.5: rep["axe_pen"].append((fr, round(info["axe_low"], 1)))
        for s in ("l", "r"):
            if info["foot_low_" + s] < -0.5: rep["foot_pen"].append((fr, s, round(info["foot_low_" + s], 1)))
        hc = humanoid_check(info)
        for w in hc["warn"]:
            k = w.split("=")[0]
            v = float(w.split("=")[1].strip("()[] ").split(",")[0])
            if k not in rep["warn"] or v > rep["warn"][k][1]: rep["warn"][k] = (fr, v)
        Hp, G = info["Hp"], info["G"]
        el = {s: Hp["arm_stretch." + s] + G["arm_stretch." + s] @ (H["forearm_stretch." + s] - H["arm_stretch." + s]) for s in "lr"}
        foot = {s: Hp["foot." + s].copy() for s in "lr"}
        if prev_q is not None:
            for n, qq in q.items():
                d = math.degrees(prev_q[n].rotation_difference(qq).angle)
                d = min(d, 360.0 - d)
                if d > 22: rep["pops"].append((fr, n, round(d, 1)))
            for s in "lr":
                dj = (el[s] - prev_el[s]).length
                if dj > 9: rep["elbow_jump"].append((fr, s, round(dj, 1)))
            if tracks is not None:
                for s in "lr":
                    lift = tracks["lift_" + s](fr); lift0 = tracks["lift_" + s](fr - 1)
                    ft = tracks["foot_" + s](fr); ft0 = tracks["foot_" + s](fr - 1)
                    moving = lift > 0.05 or lift0 > 0.05 or any(abs(a - b) > 1e-4 for a, b in zip(ft, ft0))
                    if not moving:
                        d = math.hypot(foot[s].x - prev_foot[s].x, foot[s].z - prev_foot[s].z)
                        if d > 0.3: rep["slide"].append((fr, s, round(d, 2)))
        prev_q, prev_el, prev_foot = q, el, foot
    for k in ("reach", "axe_pen", "foot_pen", "pops", "elbow_jump", "slide"):
        rep[k + "_n"] = len(rep[k]); rep[k] = rep[k][:25]
    return rep
