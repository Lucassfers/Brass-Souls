# Relicário macabro em volta dos Plintos de alma (pedestal 1,44 x 1,44, topo em 1,02; frasco 0,26 x 1,06).
import sys, os
SRC = sys.argv[sys.argv.index("--") + 2]
code = open(SRC, encoding="utf-8").read()
exec(compile(code[:code.index("# ================================================================= MODELOS")], SRC, "exec"))
random.seed(13)
mat("Ferrugem", (0.30, 0.16, 0.10), rough=0.85, metal=0.4)
mat("Cera", (0.78, 0.74, 0.62), rough=0.6)
mat("Osso", (0.80, 0.74, 0.60), rough=0.7)
mat("Sangue", (0.22, 0.02, 0.02), rough=0.4)
mat("RunaEter", (0.3, 0.65, 1.0), rough=0.3, emit=(0.25, 0.6, 1.0), strength=3.0)

TOP = 1.02
def link_chain(p, q, m="Ferro", r=0.035):
    p, q = Vector(p), Vector(q); v = q - p; n = max(2, int(v.length / (r * 3.2)))
    for i in range(n):
        c = p + v * (i + 0.5) / n
        o = torus(r, r * 0.3, tuple(c), m, seg=8)
        o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
        o.rotation_euler.rotate_axis("Z", (math.pi / 2) * (i % 2))
        o.rotation_euler.rotate_axis("X", math.pi / 2)

def skull(loc, s=1.0, yaw=0.0, tilt=0.0):
    n0 = len(CUR)
    sphere(0.16 * s, (0, 0, 0.17 * s), "Osso", sub=2, scale=(1.0, 1.15, 1.0), jitter=0.006 * s)
    box((0.2 * s, 0.14 * s, 0.1 * s), (0, -0.12 * s, 0.07 * s), "Osso", bevel=0.02 * s)   # maxilar
    for sx in (-1, 1):
        sphere(0.045 * s, (sx * 0.06 * s, -0.15 * s, 0.17 * s), "Escuro", sub=1)          # órbitas
    cyl(0.02 * s, 0.05 * s, (0, -0.17 * s, 0.11 * s), "Escuro", verts=3)                   # nariz
    for k in range(5):
        box((0.022 * s, 0.02 * s, 0.035 * s), ((-0.05 + k * 0.025) * s, -0.19 * s, 0.04 * s), "Osso")
    bpy.context.view_layer.update()
    M = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
    for o in CUR[n0:]:
        o.matrix_world = M @ o.matrix_world

# ---- gaiola de ferro enferrujada em volta do frasco
R0, Z0, Z1 = 0.36, TOP + 0.02, TOP + 1.32
torus(R0, 0.03, (0, 0, Z0 + 0.03), "Ferrugem", seg=16)
torus(R0, 0.03, (0, 0, Z1), "Ferrugem", seg=16)
torus(R0 + 0.06, 0.025, (0, 0, (Z0 + Z1) / 2), "Ferrugem", seg=16)
NB = 10
for i in range(NB):
    a = i * 2 * math.pi / NB
    pts = [(math.cos(a) * R0, math.sin(a) * R0, Z0), (math.cos(a) * (R0 + 0.07), math.sin(a) * (R0 + 0.07), (Z0 + Z1) / 2), (math.cos(a) * R0, math.sin(a) * R0, Z1)]
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(p), Vector(q); v = q - p
        o = cyl(0.016, v.length, tuple((p + q) / 2), "Ferrugem", verts=5); o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
# cúpula de tiras + espinhos + argola
for i in range(4):
    a = i * math.pi / 2
    pts = [Vector((math.cos(a) * R0, math.sin(a) * R0, Z1)), Vector((math.cos(a) * R0 * 0.6, math.sin(a) * R0 * 0.6, Z1 + 0.2)), Vector((0, 0, Z1 + 0.3))]
    for p, q in zip(pts, pts[1:]):
        v = q - p; o = cyl(0.018, v.length, tuple((p + q) / 2), "Ferrugem", verts=5); o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    o = cyl(0.03, 0.22, (math.cos(a + math.pi / 4) * (R0 + 0.02), math.sin(a + math.pi / 4) * (R0 + 0.02), Z1 + 0.1), "Ferro", verts=4, r2=0.0)
torus(0.06, 0.015, (0, 0, Z1 + 0.36), "Ferro", rot=(math.pi / 2, 0, 0), seg=8)
# correntes do topo até os cantos do pedestal
for sx, sy in ((-1, -1), (1, 1), (1, -1)):
    link_chain((0, 0, Z1 + 0.33), (sx * 0.66, sy * 0.66, TOP + 0.02), "Ferro", r=0.03)
link_chain((-0.66, 0.66, TOP + 0.02), (-0.95, 0.85, 0.02), "Ferro", r=0.03)
# velas derretidas nos cantos (chama azul de éter)
for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    for k in range(random.randint(1, 3)):
        h = random.uniform(0.08, 0.3); x = sx * 0.55 + random.uniform(-0.07, 0.07); y = sy * 0.55 + random.uniform(-0.07, 0.07)
        cyl(0.035, h, (x, y, TOP + h / 2), "Cera", verts=7)
        for d in range(3):
            sphere(0.012, (x + random.uniform(-0.035, 0.035), y + random.uniform(-0.035, 0.035), TOP + h - random.uniform(0.01, h * 0.8)), "Cera", sub=1, scale=(1, 1, 2.2))
        cyl(0.005, 0.03, (x, y, TOP + h + 0.015), "Escuro", verts=3)
        sphere(0.022, (x, y, TOP + h + 0.05), "RunaEter", sub=1, scale=(1, 1, 2.0))
    cyl(0.09, 0.012, (sx * 0.55, sy * 0.55, TOP + 0.006), "Cera", verts=10)
# manchas de sangue seco escorrendo do pedestal
for k in range(5):
    a = random.uniform(0, 2 * math.pi)
    sx, sy = math.cos(a) * 0.5, math.sin(a) * 0.5
    cyl(random.uniform(0.07, 0.15), 0.006, (sx, sy, TOP + 0.004), "Sangue", verts=8)
for side in range(4):
    a = side * math.pi / 2
    for k in range(random.randint(1, 2)):
        off = random.uniform(-0.5, 0.5); ln = random.uniform(0.25, 0.7)
        nx, ny = math.cos(a), math.sin(a)
        box((0.008, random.uniform(0.04, 0.07), ln), (nx * 0.725 - ny * off * 0 + (0 if abs(nx) > 0.5 else off), ny * 0.725 + (0 if abs(ny) > 0.5 else off), TOP - ln / 2), "Sangue", rot=(0, 0, a))
# crânios e ossos na base
for k in range(4):
    a = k * math.pi / 2 + random.uniform(0.2, 1.2)
    skull((math.cos(a) * 0.95, math.sin(a) * 0.95, 0.0), s=random.uniform(0.9, 1.3), yaw=a + math.pi / 2 + random.uniform(-0.6, 0.6), tilt=random.uniform(-0.25, 0.15))
skull((0.32, -0.42, TOP), s=0.75, yaw=0.3, tilt=-0.1)
for k in range(10):
    a = random.uniform(0, 2 * math.pi); r = random.uniform(0.85, 1.35)
    o = cyl(0.025, random.uniform(0.18, 0.4), (math.cos(a) * r, math.sin(a) * r, 0.03), "Osso", verts=5)
    o.rotation_euler = (math.pi / 2, 0, random.uniform(0, 3))
# círculo de runas de éter no chão
for k in range(36):
    a = k * 2 * math.pi / 36
    if k % 3 == 0:
        o = box((0.05, 0.16, 0.012), (math.cos(a) * 1.5, math.sin(a) * 1.5, 0.01), "RunaEter", rot=(0, 0, a))
    else:
        o = box((0.02, 2 * math.pi * 1.5 / 36 - 0.03, 0.01), (math.cos(a) * 1.5, math.sin(a) * 1.5, 0.008), "RunaEter", rot=(0, 0, a))
for k in range(6):  # traços da estrela
    a = k * 2 * math.pi / 6; b = (k + 2) * 2 * math.pi / 6
    p = Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, 0.008)); q = Vector((math.cos(b) * 1.5, math.sin(b) * 1.5, 0.008)); v = q - p
    box((v.length, 0.018, 0.01), tuple((p + q) / 2), "RunaEter", rot=(0, 0, math.atan2(v.y, v.x)))
finish_model("Relicario_Macabro", sub="Marcos")

o = MODELS[0]
bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
for c in o.children: c.select_set(True)
bpy.context.view_layer.objects.active = o
path = os.path.join(OUT, "Marcos", o.name + ".fbx")
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                         bake_space_transform=True, object_types={"MESH", "EMPTY"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False)
# prévia com pedestal e frasco de referência
box((1.44, 1.44, 1.1), (0, 0, 0.5), "PedraEscura"); cyl(0.12, 1.0, (0, 0, TOP + 0.5), "Cristal", verts=10)
bpy.ops.object.light_add(type="SUN"); bpy.context.active_object.rotation_euler = (math.radians(50), 0, math.radians(-30))
w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
next(n_ for n_ in w.node_tree.nodes if n_.type == "BACKGROUND").inputs[0].default_value = (0.2, 0.2, 0.25, 1)
bpy.ops.object.camera_add(location=(2.2, -3.2, 2.4)); cam = bpy.context.active_object
cam.rotation_euler = (math.radians(68), 0, math.radians(34)); scene.camera = cam
try: scene.render.engine = "BLENDER_EEVEE"
except TypeError: pass
scene.view_settings.view_transform = "Standard"; scene.render.resolution_x, scene.render.resolution_y = 900, 900
scene.render.filepath = os.path.join(sys.argv[sys.argv.index("--") + 3], "relicario.png"); bpy.ops.render.render(write_still=True)
print("OK", path)
