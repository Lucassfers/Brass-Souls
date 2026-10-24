# Ferramentas de revisão: aplica uma pose diretamente e renderiza vistas (Workbench).
import bpy, math
from mathutils import Vector

SP = bpy.app.tempdir.rstrip("\/")          # renders de revisão vão para a pasta temporária do Blender
SC = bpy.context.scene
CAM = bpy.data.objects["Camera"]

VIEWS = {
    "front": ((1.2, -4.2, 1.3), (0, -0.3, 0.75)),
    "side": ((4.4, -0.6, 1.1), (0, -0.4, 0.75)),
    "q34": ((2.8, -3.2, 1.9), (0, -0.4, 0.7)),
    "back": ((-2.2, 3.4, 1.6), (0, -0.3, 0.75)),
    "left": ((-4.4, -0.6, 1.1), (0, -0.4, 0.75)),
}

def look(pos, target):
    CAM.location = pos
    CAM.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()

def apply_pose(core, quats, loc):
    ad = core["ARM"].animation_data
    if ad and ad.action: ad.action = None          # a pose do solver não pode ser sobrescrita pela ação
    pbs = core["ARM"].pose.bones
    for n, q in quats.items():
        pbs[n].rotation_mode = 'QUATERNION'
        pbs[n].rotation_quaternion = q
    pbs["root.x"].location = loc
    bpy.context.view_layer.update()

def render(tag, views=("front", "side"), res=480):
    SC.render.resolution_x = res; SC.render.resolution_y = res
    out = []
    for v in views:
        look(*VIEWS[v])
        SC.render.filepath = SP + f"\\{tag}_{v}.png"
        bpy.ops.render.render(write_still=True)
        out.append(SC.render.filepath)
    return out

def compose(paths, out_name, cols=None):
    """Junta várias imagens (mesmo tamanho) numa grade e salva um único PNG."""
    import numpy as np
    imgs = []
    for p in paths:
        im = bpy.data.images.load(p, check_existing=False)
        w, h = im.size
        a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a)
        imgs.append(a.reshape(h, w, 4)); bpy.data.images.remove(im)
    cols = cols or len(imgs)
    rows = (len(imgs) + cols - 1) // cols
    h, w = imgs[0].shape[:2]
    grid = np.zeros((rows * h, cols * w, 4), dtype=np.float32); grid[..., 3] = 1
    for i, a in enumerate(imgs):
        r, c = divmod(i, cols)
        grid[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = a
    out = bpy.data.images.new(out_name, cols * w, rows * h)
    out.pixels.foreach_set(grid.ravel())
    path = SP + f"\\{out_name}.png"
    out.filepath_raw = path; out.file_format = 'PNG'; out.save()
    bpy.data.images.remove(out)
    return path

def axe_clearance(skip_groups=("hand.r", "hand.l", "forearm_stretch.r", "forearm_stretch.l")):
    """Menor distância (m) entre vértices do machado e o corpo, e quantos vértices parecem estar dentro."""
    from mathutils.kdtree import KDTree
    dg = bpy.context.evaluated_depsgraph_get()
    body = bpy.data.objects["Orc_Warrior_Combined3"]
    ev = body.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
    gi = {vg.index: vg.name for vg in body.vertex_groups}
    nm = mw.to_3x3().inverted().transposed()
    pts = []
    for v, vo in zip(me.vertices, body.data.vertices):
        grp = gi[max(vo.groups, key=lambda x: x.weight).group] if vo.groups else ""
        if grp in skip_groups: continue
        pts.append(((mw @ v.co), (nm @ v.normal).normalized(), grp))
    ev.to_mesh_clear()
    kd = KDTree(len(pts))
    for i, p in enumerate(pts): kd.insert(p[0], i)
    kd.balance()
    axe = bpy.data.objects["Orc_Warrior_Axe3"].evaluated_get(dg)
    am = axe.to_mesh(); aw = axe.matrix_world
    best = (9e9, None); inside = {}
    for v in am.vertices:
        p = aw @ v.co
        co, i, d = kd.find(p)
        if d < best[0]: best = (d, pts[i][2])
        if d < 0.06 and (p - co).dot(pts[i][1]) < 0:
            inside[pts[i][2]] = inside.get(pts[i][2], 0) + 1
    axe.to_mesh_clear()
    return {"min_dist_m": round(best[0], 4), "near": best[1], "inside": inside}

def sheet(core, pose_fn, frames, view, tag, res=320, cols=6):
    """Avalia em ordem até o último frame pedido e renderiza os frames escolhidos numa grade."""
    core["reset_state"]()
    want = set(frames); paths = []
    SC.render.resolution_x = res; SC.render.resolution_y = res
    look(*VIEWS[view])
    for fr in range(1, max(frames) + 1):
        q, loc, info = pose_fn(fr)
        if fr in want:
            apply_pose(core, q, loc)
            SC.render.filepath = SP + f"\\_tmp_{tag}_{fr:04d}.png"
            SC.render.stamp_note_text = str(fr)
            bpy.ops.render.render(write_still=True)
            paths.append(SC.render.filepath)
    return compose(paths, tag, cols)

def sheet_action(core, act, frames, view, tag, res=280, cols=7):
    """Renderiza frames da AÇÃO real (avaliada pelo Blender)."""
    core["assign"](act)
    SC.render.resolution_x = res; SC.render.resolution_y = res
    look(*VIEWS[view]); paths = []
    for fr in frames:
        SC.frame_set(fr)
        SC.render.filepath = SP + f"\\_tmpA_{tag}_{fr:04d}.png"
        SC.render.stamp_note_text = f"{act.name} {fr}"
        bpy.ops.render.render(write_still=True)
        paths.append(SC.render.filepath)
    return compose(paths, tag, cols)

def mesh_lowest():
    dg = bpy.context.evaluated_depsgraph_get()
    ob = bpy.data.objects["Orc_Warrior_Combined3"].evaluated_get(dg)
    me = ob.to_mesh()
    mw = ob.matrix_world
    zs = [(mw @ v.co).z for v in me.vertices]
    ob.to_mesh_clear()
    return min(zs)
