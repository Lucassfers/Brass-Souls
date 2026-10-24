# Varredura dos músculos Humanoid previstos (modelo MUSCLE_FIT do orc_core) ao longo de uma sequência.

def muscle_scan(ns, pose_fn, frames, lim=1.0):
    ns["reset_state"]()
    worst = {}; ranges = {}
    for fr in frames:
        q, loc, info = pose_fn(fr)
        D = info["D"]
        for s in ("r", "l"):
            tw, fl, dv = ns["hand_anat"](D["hand." + s], s)
            at = ns["arm_twist"](D["arm_stretch." + s], s)
            for k, v in ns["muscles"](s, tw, fl, dv, at).items():
                key = s + "_" + k
                if key not in worst or abs(v) > abs(worst[key][1]): worst[key] = (fr - 1, round(v, 2))
                if abs(v) > lim:
                    r = ranges.setdefault(key, [])
                    if r and fr - 1 - r[-1][1] <= 2: r[-1][1] = fr - 1; r[-1][2] = max(r[-1][2], round(abs(v), 2))
                    else: r.append([fr - 1, fr - 1, round(abs(v), 2)])
    return worst, ranges
