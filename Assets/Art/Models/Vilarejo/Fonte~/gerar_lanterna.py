# Lanterna de Éter Negro — chave do selo do portão da arena.
# Identidade: "o Mestre colhe almas com mãos de goblins" -> a chama fica presa numa garra de bronze dentro do vidro,
# a câmara é agarrada por dedos de ferro, a coroa leva o selo do olho em chamas azuis; canister de éter + manômetro
# travado no vermelho (steampunk) e punho de madeira com corda (a marca do velho acendedor de Pedraluz).
# blender -b --python gerar_lanterna.py -- <Assets/Art/Models/Vilarejo> <gerar_vilarejo.py> <pasta de renders>
import sys, os
SRC = sys.argv[sys.argv.index("--") + 2]
code = open(SRC, encoding="utf-8").read()
exec(compile(code[:code.index("# ================================================================= MODELOS")], SRC, "exec"))
random.seed(33)

mat("BronzeEscuro", (0.16, 0.1, 0.06), rough=0.45, metal=0.85)
mat("Ferrugem", (0.38, 0.2, 0.12), rough=0.8, metal=0.4)
mat("Patina", (0.2, 0.42, 0.36), rough=0.85, metal=0.2)
mat("Osso", (0.80, 0.74, 0.60), rough=0.7)
mat("RunaEter", (0.3, 0.65, 1.0), rough=0.3, emit=(0.25, 0.6, 1.0), strength=3.0)
mat("ChamaEter", (0.18, 0.5, 1.0), rough=0.3, emit=(0.15, 0.45, 1.0), strength=2.5)
mat("ChamaNucleo", (0.82, 0.94, 1.0), rough=0.3, emit=(0.6, 0.85, 1.0), strength=3.5)
mat("Mostrador", (0.88, 0.82, 0.66), rough=0.6)
mat("Ponteiro", (0.6, 0.06, 0.04), rough=0.5)
vid = mat("Vidro", (0.55, 0.8, 1.0), rough=0.05)
bv = next(n for n in vid.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bv.inputs["Alpha"].default_value = 0.12; bv.inputs["Base Color"].default_value = (0.45, 0.75, 1.0, 1)
bv.inputs["Roughness"].default_value = 0.0
vid.diffuse_color = (0.45, 0.75, 1.0, 0.12)
try: vid.surface_render_method = "BLENDED"
except Exception: pass

O8 = math.pi / 8   # octógonos com FACE virada para ±X/±Y (vértices em 22,5° + k·45°)

def lathe(prof, m, n=8, rot0=O8, twist=0.0, c=(0.0, 0.0)):
    """Sólido de revolução facetado: prof = [(raio, z)], fechado nas pontas."""
    v, f = [], []
    for j, (r, z) in enumerate(prof):
        for i in range(n):
            a = rot0 + twist * j + 2 * math.pi * i / n
            v.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z))
    for j in range(len(prof) - 1):
        for i in range(n):
            f.append([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i])
    f.append(list(range(n))[::-1]); k = (len(prof) - 1) * n; f.append([k + i for i in range(n)])
    return mesh_obj("lathe", v, f, m)

def tube(pts, r, m, verts=6, joints=None):
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(p), Vector(q); d = q - p
        o = cyl(r, d.length, tuple((p + q) / 2), m, verts=verts); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    for p in pts[1:-1] if joints else ():
        sphere(r * 1.12, tuple(p), joints, sub=1)

def cone_to(p, q, r, m, verts=5):
    """Cone com base em p e ponta em q."""
    p, q = Vector(p), Vector(q); d = q - p
    o = cyl(r, d.length, tuple((p + q) / 2), m, verts=verts, r2=0.0); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o

def seg(p, q, w, d, y, m):
    """Barra no plano XZ (em y) de p a q."""
    dx, dz = q[0] - p[0], q[1] - p[1]
    return box((math.hypot(dx, dz), d, w), ((p[0] + q[0]) / 2, y, (p[1] + q[1]) / 2), m, rot=(0, -math.atan2(dz, dx), 0))

def place(n0, M):
    bpy.context.view_layer.update()
    for o in CUR[n0:]:
        o.matrix_world = M @ o.matrix_world

def polar(r, a, z):
    return (r * math.cos(a), r * math.sin(a), z)

def interp(prof, z):
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return prof[-1][0]

def ring(R, r, loc, m, rot):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, major_segments=6, minor_segments=4)
    return _finish(bpy.context.active_object, m, rot)

def chain(p, n, m="Ferro", R=0.0045, r=0.0012):
    p = Vector(p)
    for i in range(n):
        ring(R, r, tuple(p - Vector((0, 0, i * R * 1.7))), m, rot=(math.pi / 2, 0, (math.pi / 2) * (i % 2)))
    return p - Vector((0, 0, n * R * 1.7))

# ---------------------------------------------------------------- base com runas e pés de garra
BASE = [(0.096, 0.012), (0.104, 0.02), (0.104, 0.034), (0.097, 0.04), (0.09, 0.046), (0.09, 0.056), (0.083, 0.062), (0.078, 0.072), (0.062, 0.08)]
lathe(BASE, "BronzeEscuro")
torus(0.099, 0.0035, (0, 0, 0.041), "Latao", rot=(0, 0, O8), seg=8)
GLYPHS = [[(0, 0, 0.01, 0)], [(-0.0022, 0, 0.01, 0.35), (0.0022, 0, 0.01, -0.35)], [(0, -0.001, 0.008, 0), (0, 0.004, 0.007, math.pi / 2)],
          [(0, 0, 0.011, 0.6), (0, 0, 0.011, -0.6)], [(0, 0, 0.01, 0), (0.003, 0.002, 0.005, -0.8), (-0.003, 0.002, 0.005, 0.8)]]
for k in range(8):
    fa = k * math.pi / 4; ap = 0.104 * math.cos(O8) + 0.001
    t = Vector((-math.sin(fa), math.cos(fa), 0))
    for du, dv, ln, ang in GLYPHS[k % len(GLYPHS)]:
        c = Vector(polar(ap, fa, 0.027)) + t * du + Vector((0, 0, dv))
        box((0.0018, 0.002, ln), tuple(c), "RunaEter", rot=(0, ang, fa + math.pi / 2))
    sphere(0.0042, polar(0.088, O8 + fa, 0.058), "Latao", sub=1)     # rebites
for k in range(4):                                                   # pés: garras de três dedos
    a = O8 + k * math.pi / 2
    kn = polar(0.1, a, 0.016)
    sphere(0.013, kn, "BronzeEscuro", sub=2, scale=(1, 1, 0.85))
    for d in (-0.3, 0.0, 0.3):
        cone_to(kn, polar(0.132, a + d, 0.0), 0.0055, "Ferro", verts=5)

# ---------------------------------------------------------------- câmara de vidro agarrada por dedos de ferro
GL = [(0.05, 0.08), (0.07, 0.105), (0.082, 0.15), (0.085, 0.21), (0.076, 0.265), (0.058, 0.305), (0.046, 0.335)]
lathe(GL, "Vidro")
for k in range(8):
    a = O8 + k * math.pi / 4
    pts = [polar(0.066, a, 0.074)] + [polar(r + 0.007, a, z) for r, z in GL]
    if k % 2 == 0:   # dedo de goblin: nós e unha cravada na coroa
        pts += [polar(0.083, a, 0.345)]
        tube(pts, 0.0055, "Ferro", verts=5)
        for i in (2, 5):
            sphere(0.0085, pts[i], "Ferro", sub=1)
        cone_to(pts[-1], polar(0.084, a, 0.38), 0.0058, "Ferrugem", verts=4)
    else:
        tube(pts, 0.0034, "Latao", verts=5)
torus(0.095, 0.004, (0, 0, 0.21), "Latao", rot=(0, 0, O8), seg=8)      # cinta do meio
torus(0.079, 0.0035, (0, 0, 0.105), "Latao", rot=(0, 0, O8), seg=8)
for k in range(8):
    a = O8 + k * math.pi / 4
    sphere(0.0045, polar(0.099, a, 0.21), "Latao", sub=1)

# ---------------------------------------------------------------- garra de bronze segurando a chama
cyl(0.013, 0.05, (0, 0, 0.1), "BronzeEscuro", verts=8)
torus(0.0145, 0.0028, (0, 0, 0.112), "Latao", seg=8)
sphere(0.019, (0, 0, 0.133), "BronzeEscuro", sub=2, scale=(1.15, 1.15, 0.6))
for ang in (0.3, 1.55, 2.8, 4.05):
    p0, p1, p2 = polar(0.017, ang, 0.136), polar(0.034, ang, 0.158), polar(0.031, ang + 0.15, 0.185)
    tube([p0, p1, p2], 0.0042, "BronzeEscuro", verts=5, joints="BronzeEscuro")
    cone_to(p2, polar(0.023, ang + 0.28, 0.2), 0.0042, "Ferro", verts=4)
p0, p1, p2 = polar(0.016, 5.2, 0.13), polar(0.033, 5.2, 0.145), polar(0.03, 5.4, 0.168)   # polegar
tube([p0, p1, p2], 0.0045, "BronzeEscuro", verts=5, joints="BronzeEscuro")
cone_to(p2, polar(0.022, 5.55, 0.18), 0.0045, "Ferro", verts=4)
# chama: coração branco-azulado na palma + língua azul torcida + fiapos e faíscas
lathe([(0.005, 0.136), (0.018, 0.145), (0.021, 0.16), (0.016, 0.176), (0.005, 0.192)], "ChamaNucleo", n=6, rot0=0.3, twist=0.3)
lathe([(0.016, 0.152), (0.032, 0.165), (0.037, 0.185), (0.033, 0.21), (0.023, 0.235), (0.011, 0.262), (0.003, 0.295)], "ChamaEter", n=6, rot0=0.0, twist=0.35)
cone_to((0.016, 0.0, 0.262), (0.027, 0.005, 0.31), 0.008, "ChamaEter", verts=4)
cone_to((-0.013, 0.01, 0.27), (-0.025, 0.016, 0.302), 0.006, "ChamaEter", verts=4)
for _ in range(5):
    sphere(0.0026, polar(random.uniform(0.03, 0.055), random.uniform(0, 2 * math.pi), random.uniform(0.2, 0.3)), "RunaEter", sub=1)

# ---------------------------------------------------------------- coroa: colar, cúpula, chamas de latão, cristal
lathe([(0.046, 0.333), (0.07, 0.336), (0.076, 0.343), (0.076, 0.352), (0.068, 0.358)], "Latao")
DOME = [(0.068, 0.357), (0.078, 0.368), (0.072, 0.388), (0.054, 0.41), (0.034, 0.436), (0.02, 0.462), (0.013, 0.48)]
lathe(DOME, "BronzeEscuro")
lathe([(0.013, 0.479), (0.021, 0.486), (0.019, 0.496), (0.009, 0.503)], "Latao")
sphere(0.01, (0, 0, 0.513), "RunaEter", sub=1, scale=(1, 1, 1.9))
for k in range(8):   # nervuras de latão nas arestas da cúpula
    a = O8 + k * math.pi / 4
    tube([polar(r * 1.0 + 0.0025, a, z) for r, z in DOME[1:]], 0.0024, "Latao", verts=4)
for k in range(4):   # chamas de latão na borda
    a = math.pi / 4 + k * math.pi / 2
    cone_to(polar(0.074, a, 0.364), polar(0.09, a, 0.41), 0.0095, "Latao", verts=4)
    cone_to(polar(0.074, a + 0.14, 0.364), polar(0.086, a + 0.24, 0.392), 0.0055, "Latao", verts=4)
    cone_to(polar(0.074, a - 0.14, 0.364), polar(0.086, a - 0.24, 0.392), 0.0055, "Latao", verts=4)
for _ in range(4):   # pátina
    a = random.uniform(0, 2 * math.pi); z = random.uniform(0.375, 0.44)
    sphere(0.006, polar(interp(DOME, z) * 0.95, a, z), "Patina", sub=1, scale=(1, 1, 0.6))
tube([polar(0.058, math.pi / 2, 0.398), polar(0.09, math.pi / 2, 0.398), polar(0.09, math.pi / 2, 0.43)], 0.0055, "Cobre", joints="Latao")   # respiro
cone_to(polar(0.09, math.pi / 2, 0.428), polar(0.09, math.pi / 2, 0.442), 0.009, "Latao", verts=6)

# selo do olho em chamas azuis (face frontal da cúpula, -Y)
n0 = len(CUR)
cyl(0.0195, 0.004, (0, 0, 0), "Latao", rot=(math.pi / 2, 0, 0), verts=8)
cyl(0.0148, 0.002, (0, -0.0025, 0), "BronzeEscuro", rot=(math.pi / 2, 0, 0), verts=16)
rc = (0.0095 ** 2 + 0.0055 ** 2) / (2 * 0.0055); cz = 0.0055 - rc
xs = [-0.0095 + i * 0.019 / 6 for i in range(7)]
for sg in (1, -1):
    pts = [(x, sg * (cz + math.sqrt(max(rc * rc - x * x, 0)))) for x in xs]
    for p, q in zip(pts, pts[1:]):
        seg(p, q, 0.0016, 0.0016, -0.0038, "RunaEter")
box((0.0018, 0.0016, 0.0075), (0, -0.004, 0), "RunaEter")
cone_to((0, -0.0035, 0.006), (0, -0.0035, 0.0138), 0.0022, "RunaEter", verts=4)
for sx in (-1, 1):
    cone_to((sx * 0.004, -0.0035, 0.0056), (sx * 0.0078, -0.0035, 0.0112), 0.0017, "RunaEter", verts=4)
zs = 0.398; tilt = math.atan2(DOME[2][0] - DOME[3][0], DOME[3][1] - DOME[2][1])
place(n0, Matrix.Translation((0, -interp(DOME, zs) * math.cos(O8) - 0.0025, zs)) @ Matrix.Rotation(-tilt, 4, "X"))

# ---------------------------------------------------------------- canister de éter (+X) alimentando a chama
cx = 0.138
box((cx - 0.08, 0.01, 0.008), ((cx + 0.08) / 2, 0, 0.05), "Latao", bevel=0.0015)
lathe([(0.016, 0.044), (0.021, 0.048), (0.021, 0.062), (0.017, 0.066)], "Latao", c=(cx, 0))
lathe([(0.0165, 0.066), (0.0165, 0.128)], "Vidro", c=(cx, 0))
lathe([(0.012, 0.067), (0.012, 0.108)], "RunaEter", c=(cx, 0))
for k in range(3):
    a = k * 2 * math.pi / 3 + 0.5
    tube([(cx + math.cos(a) * 0.0185, math.sin(a) * 0.0185, 0.064), (cx + math.cos(a) * 0.0185, math.sin(a) * 0.0185, 0.13)], 0.0022, "Latao", verts=4)
lathe([(0.017, 0.128), (0.021, 0.132), (0.021, 0.142), (0.011, 0.148)], "Latao", c=(cx, 0))
cyl(0.0025, 0.016, (cx, 0, 0.155), "Latao", verts=6)
gear((cx, 0, 0.163), 0.011, m="Ferrugem", rot=(0, 0, 0), teeth=6, thick=0.004)
tube([(cx, 0, 0.148), (cx, 0, 0.3), polar(0.118, 0.35, 0.335), polar(0.079, 0.45, 0.344)], 0.0045, "Cobre", joints="Latao")  # entra atrás da argola da alça
box((cx - 0.097, 0.006, 0.006), ((cx + 0.097) / 2, 0, 0.21), "Latao")

# ---------------------------------------------------------------- manômetro (-X) travado no vermelho
tube([(-0.08, 0, 0.03), (-0.122, 0, 0.03), (-0.122, 0, 0.088)], 0.004, "Cobre", joints="Latao")
gx, gz = -0.122, 0.106
cyl(0.02, 0.012, (gx, 0, gz), "Latao", rot=(math.pi / 2, 0, 0), verts=12)
cyl(0.0165, 0.002, (gx, -0.0065, gz), "Mostrador", rot=(math.pi / 2, 0, 0), verts=12)
for i in range(7):
    a = math.radians(-135 + i * 45)
    box((0.0012, 0.001, 0.0042), (gx + math.sin(a) * 0.0128, -0.0078, gz + math.cos(a) * 0.0128), "Ponteiro" if i >= 5 else "Escuro", rot=(0, a, 0))
a = math.radians(128)
box((0.0014, 0.001, 0.0125), (gx + math.sin(a) * 0.0055, -0.0084, gz + math.cos(a) * 0.0055), "Ponteiro", rot=(0, a, 0))
sphere(0.0022, (gx, -0.0086, gz), "Latao", sub=1)
torus(0.0175, 0.0022, (gx, -0.0072, gz), "Latao", rot=(math.pi / 2, 0, 0), seg=12)
cyl(0.0165, 0.0012, (gx, -0.0092, gz), "Vidro", rot=(math.pi / 2, 0, 0), verts=12)

# ---------------------------------------------------------------- amuletos pendurados na cinta
a = math.radians(205)
end = chain(polar(0.101, a, 0.204), 4)
cyl(0.0028, 0.024, tuple(end - Vector((0, 0, 0.004))), "Osso", rot=(0, math.pi / 2, a + math.pi / 2), verts=6)   # osso de goblin
for s in (-1, 1):
    for sz in (-1, 1):
        sphere(0.0034, tuple(end - Vector((0, 0, 0.004)) + Vector((-math.sin(a), math.cos(a), 0)) * s * 0.012 + Vector((0, 0, sz * 0.0022))), "Osso", sub=1)
a = math.radians(325)
end = chain(polar(0.101, a, 0.204), 3, m="Latao")
box((0.016, 0.0025, 0.013), tuple(end - Vector((0, 0, 0.007))), "Latao", rot=(0, 0, a + math.pi / 2), bevel=0.001)

# ---------------------------------------------------------------- alça com punho de madeira (do acendedor)
for s in (-1, 1):
    torus(0.0075, 0.0024, (s * 0.08, 0, 0.35), "Ferro", rot=(math.pi / 2, 0, 0), seg=8)
NB = 16
tube([(0.082 * math.cos(math.pi * i / NB), 0, 0.352 + 0.215 * math.sin(math.pi * i / NB)) for i in range(NB + 1)], 0.0045, "Ferro", verts=6)
TOP = 0.352 + 0.215
cyl(0.0088, 0.05, (0, 0, TOP), "Madeira", rot=(0, math.pi / 2, 0), verts=8)
for x in (-0.027, 0.027):
    ring(0.0093, 0.0019, (x, 0, TOP), "Latao", rot=(0, math.pi / 2, 0))
cyl(0.0096, 0.03, (0, 0, TOP), "Corda", rot=(0, math.pi / 2, 0), verts=8)   # corda enrolada no punho

socket("Luz", (0, 0, 0.17))
socket("Alca", (0, 0, TOP))
lant = finish_model("Lanterna_Eter", sub=os.path.join("..", "Itens"))

# ---------------------------------------------------------------- exportar
bpy.ops.object.select_all(action="DESELECT")
lant.select_set(True)
for c in lant.children_recursive: c.select_set(True)
bpy.context.view_layer.objects.active = lant
d = os.path.normpath(os.path.join(OUT, "..", "Itens")); os.makedirs(d, exist_ok=True)
path = os.path.join(d, lant.name + ".fbx")
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                         axis_forward="-Z", axis_up="Y", bake_space_transform=True, object_types={"MESH", "EMPTY"},
                         use_custom_props=True, mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False)
print("FBX", path, "tris", sum(len(p.vertices) - 2 for p in lant.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Fonte~", "Lanterna_Eter.blend"))

# ---------------------------------------------------------------- prévias (estúdio escuro, luz da chama)
RD = sys.argv[sys.argv.index("--") + 3]
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); gm = mat("Chao", (0.08, 0.08, 0.1)); bpy.context.active_object.data.materials.append(gm)
def light(kind, loc, energy, color, size=0.5):
    o = bpy.data.objects.new(kind, bpy.data.lights.new(kind, kind)); scene.collection.objects.link(o)
    o.location = loc; o.data.energy = energy; o.data.color = color
    if kind == "AREA": o.data.size = size; o.rotation_euler = (Vector((0, 0, 0.25)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
light("AREA", (0.6, -0.7, 0.9), 60, (1.0, 0.92, 0.82), 0.6)
light("AREA", (-0.8, 0.6, 0.6), 35, (0.45, 0.6, 1.0), 0.5)
light("POINT", (0, 0, 0.2), 2, (0.35, 0.65, 1.0))
w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
next(n_ for n_ in w.node_tree.nodes if n_.type == "BACKGROUND").inputs[0].default_value = (0.03, 0.035, 0.05, 1)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam); scene.camera = cam
try: scene.render.engine = "BLENDER_EEVEE"
except TypeError: pass
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1000, 1000
def shot(name, loc, look, lens=60):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(RD, name); bpy.ops.render.render(write_still=True)
shot("lanterna_frente.png", (0.38, -0.95, 0.5), (0, 0, 0.28), 55)
shot("lanterna_lado.png", (1.0, 0.25, 0.42), (0.02, 0, 0.27), 55)
shot("lanterna_tras.png", (-0.75, 0.7, 0.6), (0, 0, 0.28), 55)
shot("lanterna_chama.png", (0.16, -0.36, 0.3), (0, 0, 0.2), 70)
print("OK")
