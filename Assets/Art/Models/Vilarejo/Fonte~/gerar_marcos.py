# Marcos do mapa: Cidadela da Ordem (objetivo ao fundo), anel da arena e portão da arena.
# Reaproveita materiais/helpers do gerar_vilarejo.py (executa só a parte de helpers).
import sys, os
SRC = sys.argv[sys.argv.index("--") + 2]
code = open(SRC, encoding="utf-8").read()
code = code[:code.index("# ================================================================= MODELOS")]
exec(compile(code, SRC, "exec"))

OUTM = os.path.join(OUT, "Marcos")
os.makedirs(OUTM, exist_ok=True)
random.seed(21)

def rock(loc, r, sc=(1, 1, 1), m=None, jit=0.18):
    return sphere(r, loc, m or random.choice(["Pedra", "PedraEscura", "Pedra"]), sub=2, scale=sc, jitter=r * jit)

def beam(p, q, r, m, verts=8):
    p, q = Vector(p), Vector(q); v = q - p
    o = cyl(r, v.length, (p + q) / 2, m, verts=verts)
    o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    return o

def clock_face(center, normal_rz, R):
    """Mostrador de relógio voltado para a direção normal_rz (graus, 0 = -Y)."""
    n0 = len(CUR)
    cyl(R + 0.5, 0.6, (0, 0, 0), "Latao", rot=(math.pi / 2, 0, 0), verts=24)
    cyl(R, 0.5, (0, -0.15, 0), "Lona", rot=(math.pi / 2, 0, 0), verts=24)
    for i in range(12):
        a = i * math.pi / 6
        box((0.35, 0.3, 1.0 if i % 3 else 1.6), (math.cos(a) * R * 0.82, -0.45, math.sin(a) * R * 0.82), "Ferro", rot=(0, -a + math.pi / 2, 0))
    box((0.5, 0.3, R * 0.55), (0.0, -0.5, R * 0.27), "Ferro")
    o = box((0.4, 0.3, R * 0.8), (0, -0.55, 0), "Ferro"); o.rotation_euler = (0, 1.1, 0)
    o.location = (math.sin(1.1) * R * 0.4, -0.55, math.cos(1.1) * R * 0.4)
    cyl(0.8, 0.5, (0, -0.6, 0), "Latao", rot=(math.pi / 2, 0, 0), verts=12)
    bpy.context.view_layer.update()
    M = Matrix.Translation(center) @ Matrix.Rotation(math.radians(normal_rz), 4, "Z")
    for o in CUR[n0:]:
        o.matrix_world = M @ o.matrix_world

# ================================================================= 1) CIDADELA DA ORDEM
TOP = 34.0
# planalto de rocha (penhasco facetado)
bpy.ops.mesh.primitive_cylinder_add(radius=44, depth=TOP + 25, location=(0, 0, (TOP - 25) / 2), vertices=14)
pl = bpy.context.active_object
for v in pl.data.vertices:
    if v.co.z < (TOP + 25) / 2 - 0.1:
        f = random.uniform(0.85, 1.12)
        v.co.x *= f; v.co.y *= f
    else:
        v.co.x *= 0.82; v.co.y *= 0.82
_finish(pl, "Pedra", None)
for i in range(26):  # contrafortes de rocha no penhasco
    a = random.uniform(0, 2 * math.pi); r = random.uniform(36, 44); z = random.uniform(-15, TOP - 6)
    rock((math.cos(a) * r, math.sin(a) * r, z), random.uniform(6, 11), sc=(1, 1, random.uniform(1.2, 2.0)))
for i in range(18):  # musgo/grama no topo da borda
    a = random.uniform(0, 2 * math.pi); r = random.uniform(30, 36)
    sphere(random.uniform(2.5, 4.5), (math.cos(a) * r, math.sin(a) * r, TOP + 0.3), random.choice(["Musgo", "Folha", "Folha2"]), sub=1, scale=(1.3, 1.3, 0.35), jitter=0.4)
# cachoeira descendo o penhasco (lado da frente = -Y = vista do jogador)
box((5, 1.2, TOP + 20), (8, -37.5, (TOP - 20) / 2 + 2), "Agua")
box((7, 3, 0.8), (8, -33, TOP + 0.2), "Agua")

# muralha em anel com torres
RW_ = 27.0
for i in range(36):
    a = i * 2 * math.pi / 36
    hgt = 7 + (1.2 if i % 2 else 0)
    o = box((2.0, 4.9, hgt), (math.cos(a) * RW_, math.sin(a) * RW_, TOP + hgt / 2), "Pedra", bevel=0.15)
    o.rotation_euler = (0, 0, a)
for i in range(8):
    a = i * 2 * math.pi / 8 + math.pi / 8
    x, y = math.cos(a) * RW_, math.sin(a) * RW_
    cyl(3.6, 15, (x, y, TOP + 7.5), "Pedra", verts=10)
    torus(3.7, 0.35, (x, y, TOP + 12), "Latao", seg=12)
    cyl(4.3, 6, (x, y, TOP + 18), "Telhado", verts=10, r2=0.3)
    window("F", 0, 3.6, 0, TOP + 10, w=0.9, h=1.4, cx=x, cy=y) if y < 0 else None

# torre principal (keep)
box((20, 20, 14), (0, 0, TOP + 7), "Pedra", bevel=0.3)
for sx in (-1, 1):
    for sy in (-1, 1):
        cyl(3.0, 20, (sx * 10, sy * 10, TOP + 10), "PedraEscura", verts=8)
        cyl(3.4, 5, (sx * 10, sy * 10, TOP + 22.5), "Telhado", verts=8, r2=0.2)
z0 = TOP + 14
cyl(8.0, 46, (0, 0, z0 + 23), "Reboco", verts=16, r2=6.0)
for k in range(6):
    zz = z0 + 4 + k * 7.5
    rr = 8.0 - 2.0 * (zz - z0) / 46 + 0.15
    torus(rr, 0.45, (0, 0, zz), "Latao", seg=20)
    for j in range(6):  # janelas acesas em espiral
        a = j * math.pi / 3 + k * 0.5
        o = box((1.0, 0.5, 2.0), (math.cos(a) * rr, math.sin(a) * rr, zz + 3.2), "Janela")
        o.rotation_euler = (0, 0, a + math.pi / 2)
TZ = z0 + 46
cyl(7.2, 6, (0, 0, TZ + 3), "Pedra", verts=16)
for k in range(4):
    a = k * 90
    clock_face((math.sin(math.radians(a)) * 7.3, -math.cos(math.radians(a)) * 7.3, TZ + 3), a, 2.6)
torus(7.4, 0.6, (0, 0, TZ + 6.2), "Latao", seg=24)
# coroa de engrenagens
for k in range(6):
    a = k * math.pi / 3
    gear((math.cos(a) * 6.2, math.sin(a) * 6.2, TZ + 8.5), 2.2, m="Latao", rot=(math.pi / 2, 0, a + math.pi / 2), teeth=10, thick=0.5)
# cúpula + agulha + cristal de éter
bpy.ops.mesh.primitive_uv_sphere_add(radius=6.2, location=(0, 0, TZ + 6.5), segments=16, ring_count=8)
d = bpy.context.active_object
bm = bmesh.new(); bm.from_mesh(d.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS")
bm.to_mesh(d.data); bm.free()
d.data.transform(Matrix.Diagonal((1, 1, 1.15, 1)))
_finish(d, "Domo", None)
cyl(1.2, 8, (0, 0, TZ + 16), "Latao", verts=10, r2=0.5)
sphere(3.0, (0, 0, TZ + 23), "Cristal", sub=1, scale=(1, 1, 1.9))
for k in range(4):
    a = k * math.pi / 2
    beam((math.cos(a) * 1.0, math.sin(a) * 1.0, TZ + 19), (math.cos(a) * 2.6, math.sin(a) * 2.6, TZ + 24), 0.25, "Latao")
# chaminés da Ordem
CHIM = [(-14, 12), (15, 8), (-6, 18)]
for (x, y) in CHIM:
    cyl(2.0, 30, (x, y, TOP + 15), "Ferro", verts=10)
    for zz in (TOP + 8, TOP + 18, TOP + 27):
        torus(2.1, 0.3, (x, y, zz), "Cobre", seg=12)
    cyl(2.6, 2.0, (x, y, TOP + 30.5), "Latao", verts=10)
    socket("Fumaca", (x, y, TOP + 31.5), 0, (1, 1, 1))
    pipe([(x, y, TOP + 20), (x * 0.45, y * 0.45, TOP + 20), (x * 0.45, y * 0.45, TOP + 14)], r=0.8)
# ponte de ferro/aqueduto até a muralha (frente)
for k in range(5):
    y = -27 - k * 0.1
finish_model("Cidadela_Ordem", sub="Marcos")
# feixe de éter subindo ao céu (marco visível de longe): filho próprio, sem tampas e liso, para o
# shader de luz da Unity (Feixe de Luz) sumir nas bordas e no topo. UV.y = 0 na base, 1 no topo.
mat("Feixe", (0.3, 0.7, 1.0), emit=(0.3, 0.7, 1.0), strength=3.0)
FH = 180.0
bpy.ops.mesh.primitive_cone_add(radius1=1.6, radius2=3.5, depth=FH, location=(0, 0, TZ + 26 + FH / 2),
                                vertices=24, end_fill_type="NOTHING")
fx = bpy.context.active_object
fx.name = fx.data.name = "SM_Cidadela_Ordem_Feixe"
fx.data.materials.append(MATS["Feixe"])
uv = fx.data.uv_layers.active or fx.data.uv_layers.new()
for lp in fx.data.loops:
    co = fx.data.vertices[lp.vertex_index].co
    uv.data[lp.index].uv = (math.atan2(co.y, co.x) / (2 * math.pi) + 0.5, co.z / FH + 0.5)
fx.data.polygons.foreach_set("use_smooth", [True] * len(fx.data.polygons))
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
fx.parent = MODELS[-1]

# ================================================================= 2) ANEL DA ARENA (muralha em ruína com abertura para o portão em +Y)
RA = 23.0
GAP = math.radians(14)   # metade da abertura (≈ 11 m de vão p/ o portão)
n = 64
for i in range(n):
    a = i * 2 * math.pi / n
    da = abs(((a - math.pi / 2) + math.pi) % (2 * math.pi) - math.pi)
    if da < GAP: continue
    hgt = random.choice([3.5, 4.2, 5.0, 5.0, 5.6, 2.6])
    o = box((1.8, 2 * math.pi * RA / n + 0.05, hgt), (math.cos(a) * RA, math.sin(a) * RA, hgt / 2), random.choice(["Pedra", "Pedra", "PedraEscura"]), bevel=0.1)
    o.rotation_euler = (0, 0, a)
    if random.random() < 0.35:
        o2 = box((0.9, 0.9, 0.6), (math.cos(a) * (RA + 1.4), math.sin(a) * (RA + 1.4), 0.3), "PedraEscura", bevel=0.05)
        o2.rotation_euler = (0.3, 0.2, a)
for k in range(10):  # pilares com capitel de latão e cristal
    a = k * 2 * math.pi / 10 + math.pi / 10
    da = abs(((a - math.pi / 2) + math.pi) % (2 * math.pi) - math.pi)
    if da < GAP + 0.08: continue
    x, y = math.cos(a) * (RA + 0.4), math.sin(a) * (RA + 0.4)
    box((2.4, 2.4, 8), (x, y, 4), "Pedra", bevel=0.15, rot=(0, 0, a))
    box((2.9, 2.9, 0.5), (x, y, 8.2), "Latao", rot=(0, 0, a))
    sphere(0.7, (x, y, 9.1), "Cristal", sub=1, scale=(1, 1, 1.6))
    if random.random() < 0.6:
        veg(random.choice(["Vines_04", "Vines_05"]), (x - math.cos(a) * 1.25, y - math.sin(a) * 1.25, 7.8), math.degrees(a) + 90, 1.0, anchor="top")
for k in range(14):
    a = random.uniform(0, 2 * math.pi)
    if abs(((a - math.pi / 2) + math.pi) % (2 * math.pi) - math.pi) < GAP: continue
    veg(random.choice(["Bush_Part_01", "Bush_Part_03", "Fern_01"]), (math.cos(a) * (RA - 1.5), math.sin(a) * (RA - 1.5), 0), random.uniform(0, 360), random.uniform(0.5, 0.8))
finish_model("Arena_Anel", sub="Marcos")

# ================================================================= 3) PORTÃO DA ARENA (vão de 3,8 m no eixo X; passagem no eixo Y)
OPEN = 3.8
for s in (-1, 1):
    x = s * (OPEN / 2 + 1.6)
    box((3.2, 3.6, 9.0), (x, 0, 4.5), "Pedra", bevel=0.2)
    box((3.6, 4.0, 0.6), (x, 0, 0.3), "PedraEscura")
    for zz in (2.5, 5.5, 8.0):
        box((3.35, 3.75, 0.35), (x, 0, zz), "Latao")
    box((3.8, 4.2, 0.8), (x, 0, 9.4), "PedraEscura", bevel=0.1)
    sphere(0.9, (x, 0, 10.6), "Cristal", sub=1, scale=(1, 1, 1.7))
    # muro de ligação com o anel
    box((4.0, 2.2, 5.0), (x + s * 3.6, 0.6, 2.5), "Pedra", bevel=0.1)
# lintel com engrenagem da Ordem
box((OPEN + 6.8, 3.0, 1.6), (0, 0, 9.0), "PedraEscura", bevel=0.15)
gear((0, -1.7, 9.0), 1.6, m="Latao", rot=(math.pi / 2, 0, 0), teeth=12, thick=0.3)
sphere(0.55, (0, -1.9, 9.0), "Cristal", sub=1)
for s in (-1, 1):
    pipe([(s * (OPEN / 2 + 0.1), -1.95, 0.2), (s * (OPEN / 2 + 0.1), -1.95, 7.6), (s * 1.0, -1.95, 8.1)], r=0.18)
for s in (-1, 1):
    veg("Vines_05", (s * (OPEN / 2 + 1.6), -1.85, 8.6), 0, 1.0, anchor="top")
finish_model("Arena_Portao", sub="Marcos")

# ---------------------------------------------------------------- exportar
for o in MODELS:
    bpy.ops.object.select_all(action="DESELECT")
    o.location = (0, 0, 0)
    o.select_set(True)
    for c in o.children:
        c.select_set(True)
    bpy.context.view_layer.objects.active = o
    d_ = os.path.join(OUT, EXPORT_SUB.get(o.name, ""))
    path = os.path.join(d_, o.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, object_types={"MESH", "EMPTY"}, use_custom_props=True,
                             mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False)
    print("FBX", path)
# vitrine + render
MODELS[1].location = (90, 0, 0); MODELS[2].location = (90, -24, 0)
bpy.ops.object.light_add(type="SUN"); bpy.context.active_object.rotation_euler = (math.radians(50), 0, math.radians(-35))
bpy.context.active_object.data.energy = 3.5
w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
next(n_ for n_ in w.node_tree.nodes if n_.type == "BACKGROUND").inputs[0].default_value = (0.55, 0.7, 0.9, 1)
bpy.ops.object.camera_add(location=(40, -190, 70)); cam = bpy.context.active_object
cam.rotation_euler = (math.radians(80), 0, math.radians(10)); cam.data.lens = 35; scene.camera = cam
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Fonte~", "Marcos.blend"))
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:
    pass
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1400, 800
RD = sys.argv[sys.argv.index("--") + 3]
scene.render.filepath = os.path.join(RD, "marcos_all.png"); bpy.ops.render.render(write_still=True)
cam.location = (90, -60, 25); cam.rotation_euler = (math.radians(70), 0, 0)
scene.render.filepath = os.path.join(RD, "marcos_arena.png"); bpy.ops.render.render(write_still=True)
print("OK")
