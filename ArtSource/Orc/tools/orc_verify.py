# Verificação da ação real (avaliada pelo Blender) contra o solver.
import bpy, math
from mathutils import Vector

def verify_action(core, act, pose_fn, frames, check_axe_frames=()):
    arm = core["ARM"]; H = core["H"]
    core["assign"](act)
    sc = bpy.context.scene
    core["reset_state"]()
    ref = {}
    for fr in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
        q, loc, info = pose_fn(fr)
        if fr in frames:
            sh = core.get("ROOT_SHIFT", Vector((0, 0, 0)))
            ref[fr] = ({s: info["Hp"]["foot." + s] + sh for s in "lr"}, info["axe_low"], q)
    max_foot = (0, None); max_rot = (0, None); axe = {}
    pbs = arm.pose.bones
    for fr in frames:
        sc.frame_set(fr)
        for s in "lr":
            d = (pbs["foot." + s].head - ref[fr][0][s]).length
            if d > max_foot[0]: max_foot = (round(d, 3), fr)
        for n, q in ref[fr][2].items():
            a = math.degrees(pbs[n].rotation_quaternion.rotation_difference(q).angle); a = min(a, 360 - a)
            if a > max_rot[0]: max_rot = (round(a, 3), (fr, n))
        if fr in check_axe_frames:
            dg = bpy.context.evaluated_depsgraph_get()
            ax = core["AXE"].evaluated_get(dg); me = ax.to_mesh(); mw = ax.matrix_world
            axe[fr] = round(min((mw @ v.co).z for v in me.vertices) * 100, 2)   # cm
            ax.to_mesh_clear()
    return {"max_foot_cm": max_foot, "max_rot_deg": max_rot, "axe_low_cm": axe}

def foot_slide(core, act, frames, planted):
    """Deslocamento horizontal (cm) da sola entre frames consecutivos quando o pé está plantado."""
    arm = core["ARM"]; sc = bpy.context.scene
    core["assign"](act)
    prev = None; worst = []
    for fr in frames:
        sc.frame_set(fr)
        cur = {s: arm.pose.bones["toes_01." + s].head.copy() for s in "lr"}
        if prev:
            for s in "lr":
                if planted(fr, s) and planted(fr - 1, s):
                    d = math.hypot(cur[s].x - prev[s].x, cur[s].z - prev[s].z)
                    if d > 0.15: worst.append((fr, s, round(d, 2)))
        prev = cur
    return worst
