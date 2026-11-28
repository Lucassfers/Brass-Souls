# Ponte da estrada (mesmo calçamento da estrada) + Arena do Guardião + Portão sombrio.
import sys, os
SRC = sys.argv[sys.argv.index("--") + 2]
code = open(SRC, encoding="utf-8").read()
helpers = code[:code.index("# ================================================================= MODELOS")]
roadfx = code[code.index("# ================================================================= ESTRADA DE PEDRA STEAMPUNK (modular)"):code.index("def in_entry(")]
exec(compile(helpers, SRC, "exec"))
exec(compile(roadfx, SRC, "exec"))
random.seed(5)

mat("Basalto", (0.14, 0.13, 0.15), rough=0.9)
mat("BasaltoClaro", (0.24, 0.22, 0.24), rough=0.9)
mat("Osso", (0.80, 0.74, 0.60), rough=0.7)
mat("CristalSangue", (0.9, 0.12, 0.1), rough=0.1, emit=(1.0, 0.08, 0.05), strength=3.0)
mat("Brasa", (0.95, 0.28, 0.04), rough=0.5, emit=(1.0, 0.25, 0.02), strength=2.5)
mat("Estandarte", (0.32, 0.05, 0.05), rough=0.9)
mat("Ferrugem", (0.38, 0.2, 0.12), rough=0.8, metal=0.4)

def prismX(profile, x0, x1, m):
    """Extruda um perfil 2D (y,z) no eixo X."""
    n = len(profile)
    v = [(x0, y, z) for y, z in profile] + [(x1, y, z) for y, z in profile]
    f = [list(range(n)), list(range(n, 2 * n))[::-1]]
    for i in range(n):
        j = (i + 1) % n
        f.append([i, n + i, n + j, j])
    return mesh_obj("prismX", v, f, m)

def rock(loc, r, sc=(1, 1, 1), m=None, jit=0.18):
    return sphere(r, loc, m or random.choice(["Pedra", "PedraEscura"]), sub=2, scale=sc, jitter=r * jit)

def bone(p, q, r, m="Osso"):
    p, q = Vector(p), Vector(q); v = q - p
    o = cyl(r, v.length, (p + q) / 2, m, verts=7, r2=r * 0.75)
    o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    sphere(r * 1.25, tuple(p), m, sub=1)
    return o

def lampiao_ponte(x, y, t):
    """Lampião de Éter sobre o pilar (topo em z=t): gaiola sextavada com o cristal flutuando dentro."""
    box((0.6, 0.6, 0.1), (x, y, t + 0.05), "PedraEscura", bevel=0.02)
    cyl(0.2, 0.12, (x, y, t + 0.16), "Latao", verts=8, r2=0.13)
    cyl(0.045, 0.5, (x, y, t + 0.47), "Ferro", verts=8)
    for z in (0.3, 0.62):
        torus(0.06, 0.018, (x, y, t + z), "Latao", seg=10)
    z0 = t + 0.78  # fundo da gaiola
    cyl(0.12, 0.08, (x, y, z0 - 0.06), "Latao", verts=6, r2=0.2)
    cyl(0.21, 0.035, (x, y, z0), "Latao", verts=6)
    for k in range(6):
        a = math.radians(30 + 60 * k)
        cyl(0.016, 0.44, (x + math.cos(a) * 0.19, y + math.sin(a) * 0.19, z0 + 0.22), "Ferro", verts=4)
    for k in range(3):  # mãos-francesas do poste até o fundo da gaiola
        a = math.radians(90 + 120 * k)
        p = Vector((x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, t + 0.5))
        q = Vector((x + math.cos(a) * 0.17, y + math.sin(a) * 0.17, z0 - 0.02))
        o = cyl(0.014, (q - p).length, (p + q) / 2, "Ferro", verts=5)
        o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
        sphere(0.022, tuple(q), "Latao", sub=1)
    cyl(0.21, 0.035, (x, y, z0 + 0.44), "Latao", verts=6)
    # cacho de Éter crescendo de um copinho de latão
    cyl(0.07, 0.05, (x, y, z0 + 0.04), "Latao", verts=6, r2=0.1)
    cyl(0.055, 0.16, (x, y, z0 + 0.14), "Cristal", verts=6)
    cyl(0.055, 0.1, (x, y, z0 + 0.27), "Cristal", verts=6, r2=0.0)
    for k in range(3):
        a = math.radians(40 + 120 * k)
        h = (0.13, 0.11, 0.09)[k]
        c = Vector((x + math.cos(a) * 0.055, y + math.sin(a) * 0.055, z0 + 0.06 + h / 2))
        tilt = Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 1)).normalized()
        for depth, r2, off in ((h, None, 0.), (h * 0.55, 0.0, h * 0.5 + h * 0.275)):
            o = cyl(0.03, depth, tuple(c + tilt * off), "Cristal", verts=5, r2=r2)
            o.rotation_euler = tilt.to_track_quat("Z", "Y").to_euler()
    cyl(0.27, 0.025, (x, y, z0 + 0.475), "Cobre", verts=6)
    cyl(0.25, 0.2, (x, y, z0 + 0.59), "Cobre", verts=6, r2=0.05)
    cyl(0.045, 0.07, (x, y, z0 + 0.72), "Latao", verts=6)
    torus(0.05, 0.012, (x, y, z0 + 0.8), "Ferro", rot=(math.pi / 2, 0, 0), seg=10)


# ================================================================= 1) PONTE DA ESTRADA
L = 16.0; HUMP = 1.3
def hump(y):
    return HUMP * math.sin(math.pi * min(max(y, 0), L) / L) ** 2
road_piece(L, copper=False)
W2 = RW / 2 + 0.42
# parapeitos (blocos de pedra) + corrimão de cobre
for s in (-1, 1):
    y = 0.6
    while y < L - 0.6:
        l = min(random.uniform(0.7, 1.0), L - 0.6 - y)
        box((0.4, l - 0.03, 0.85), (s * (RW / 2 + 0.2), y + l / 2, 0.5), random.choice(["Pedra", "PedraEscura"]), bevel=0.04)
        y += l
    k = 32
    for i in range(k):
        y0 = 0.6 + i * (L - 1.2) / k
        cyl(0.07, (L - 1.2) / k, (s * (RW / 2 + 0.2), y0 + (L - 1.2) / k / 2, 1.0), "Cobre", rot=(math.pi / 2, 0, 0), verts=8)
    for yy in (0.3, L - 0.3):  # pilares das pontas com lampião de cristal
        box((0.75, 0.75, 1.5), (s * (RW / 2 + 0.25), yy, 0.75), "Pedra", bevel=0.05)
        box((0.9, 0.9, 0.15), (s * (RW / 2 + 0.25), yy, 1.55), "Latao")
        lampiao_ponte(s * (RW / 2 + 0.25), yy, 1.625)
    for yy in (L * 0.33, L * 0.66):
        sphere(0.1, (s * (RW / 2 + 0.2), yy, 1.0), "Latao", sub=1)
# corpo de pedra com arco sobre o riacho
A_ = 3.6; APEX = -0.4
prof = [(0.0, -2.8)]
prof.append((L / 2 - A_, -2.8))
for k in range(1, 16):
    t_ = math.pi - k * math.pi / 16
    prof.append((L / 2 + math.cos(t_) * A_, -2.8 + math.sin(t_) * (APEX + 2.8)))
prof.append((L / 2 + A_, -2.8))
prof.append((L, -2.8))
for k in range(16, -1, -1):
    y = k * L / 16
    prof.append((y, -0.02))   # topo (logo abaixo do tabuleiro); recebe a curva depois
prismX(prof, -W2, W2, "Pedra")
# aduelas do arco e pedras aparentes nas duas faces
for s in (-1, 1):
    for k in range(17):
        t_ = math.pi - k * math.pi / 16
        y = L / 2 + math.cos(t_) * (A_ + 0.25); z = -2.8 + math.sin(t_) * (APEX + 3.05)
        o = box((0.12, 0.3, 0.5), (s * (W2 + 0.04), y, z), "PedraEscura")
        o.rotation_euler = (-(t_ - math.pi / 2), 0, 0)
    for _ in range(26):
        y = random.uniform(0.3, L - 0.3); z = random.uniform(-2.5, -0.3)
        if ((y - L / 2) / (A_ + 0.5)) ** 2 + ((z + 2.8) / 3.2) ** 2 < 1: continue
        box((0.1, random.uniform(0.35, 0.6), random.uniform(0.2, 0.32)), (s * (W2 + 0.03), y, z), random.choice(["Pedra", "PedraEscura"]))
    veg("Vines_01", (s * (W2 + 0.06), L / 2 + s * 1.5, 0.0), 90 if s > 0 else -90, (0.7, 0.7, 0.7), anchor="top")
    veg(random.choice(["Bush_Part_01", "Fern_01"]), (s * (W2 + 0.5), 1.2, -0.3), random.uniform(0, 360), 0.6)
r_ = finish_model("Ponte_Estrada", sub="Estrada")
# curva vertical (corcova) em tudo que está acima do corpo
for o in [r_] + list(r_.children):
    if o.type != "MESH": continue
    for v in o.data.vertices:
        if v.co.z > -0.3:
            v.co.z += hump(v.co.y)

if "--so-ponte" in sys.argv:  # só a ponte (arena e portão ficam como estão) + prévia do lampião
    bpy.ops.object.select_all(action="DESELECT")
    r_.select_set(True)
    for c in r_.children: c.select_set(True)
    bpy.context.view_layer.objects.active = r_
    path = os.path.join(OUT, "Estrada", "SM_Ponte_Estrada.fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, object_types={"MESH", "EMPTY"},
                             use_custom_props=True, mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False)
    print("FBX", path)
    RD = sys.argv[sys.argv.index("--") + 3]
    bpy.ops.object.light_add(type="SUN"); bpy.context.active_object.rotation_euler = (math.radians(55), 0, math.radians(-30))
    w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
    next(n_ for n_ in w.node_tree.nodes if n_.type == "BACKGROUND").inputs[0].default_value = (0.3, 0.33, 0.42, 1)
    bpy.ops.object.camera_add(); cam = bpy.context.active_object; scene.camera = cam; cam.data.lens = 50
    try: scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError: scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = 900, 900
    for nome, loc, alvo in (("ponte_lampiao.png", (1.2, -1.6, 2.9), (RW / 2 + 0.25, 0.3, 2.3)),
                            ("ponte_inteira.png", (-9, -7, 5), (0, L / 2, 0.5))):
        cam.location = loc
        cam.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RD, nome); bpy.ops.render.render(write_still=True)
    print("OK SO PONTE")
    sys.exit(0)

# ================================================================= 2) PORTÃO SOMBRIO (porta 3,8 x 2,2 = tamanho da fog wall)
DW, DH = 3.8, 2.2
WALLW, WALLH, WALLD = 15.0, 7.5, 3.0
box(((WALLW - DW) / 2, WALLD, WALLH), (-(DW / 2 + (WALLW - DW) / 4), 0, WALLH / 2), "Basalto", bevel=0.2)
box(((WALLW - DW) / 2, WALLD, WALLH), ((DW / 2 + (WALLW - DW) / 4), 0, WALLH / 2), "Basalto", bevel=0.2)
box((DW + 0.1, WALLD, WALLH - DH), (0, 0, DH + (WALLH - DH) / 2), "Basalto", bevel=0.2)
for _ in range(40):
    x = random.uniform(-WALLW / 2 + 0.3, WALLW / 2 - 0.3); z = random.uniform(0.3, WALLH - 0.4)
    if abs(x) < DW / 2 + 0.3 and z < DH + 0.3: continue
    box((random.uniform(0.5, 1.1), 0.12, random.uniform(0.3, 0.55)), (x, -WALLD / 2 - 0.05, z), random.choice(["Basalto", "BasaltoClaro"]))
# moldura de ferro rebitada da porta
for s in (-1, 1):
    box((0.35, 0.4, DH + 0.2), (s * (DW / 2 + 0.17), -WALLD / 2 - 0.15, DH / 2), "Ferro")
    for k in range(6):
        sphere(0.06, (s * (DW / 2 + 0.17), -WALLD / 2 - 0.37, 0.2 + k * 0.38), "Latao", sub=1)
box((DW + 0.7, 0.4, 0.35), (0, -WALLD / 2 - 0.15, DH + 0.17), "Ferro")
# crânio colossal no lintel com olhos de cristal vermelho
sphere(1.2, (0, -WALLD / 2 - 0.5, DH + 1.6), "Osso", sub=2, scale=(1.15, 0.95, 1.0), jitter=0.06)
box((1.4, 0.8, 0.5), (0, -WALLD / 2 - 0.8, DH + 0.75), "Osso", bevel=0.1)
for s in (-1, 1):
    sphere(0.3, (s * 0.45, -WALLD / 2 - 1.55, DH + 1.7), "CristalSangue", sub=1)
    o = cyl(0.35, 1.8, (s * 1.3, -WALLD / 2 - 0.6, DH + 2.6), "Osso", verts=7, r2=0.02)
    o.rotation_euler = (0.2, s * 0.9, 0)
for k in range(5):
    box((0.12, 0.25, 0.4), (-0.5 + k * 0.25, -WALLD / 2 - 1.15, DH + 0.95), "Osso")
# pilares cravejados de espinhos
for s in (-1, 1):
    x = s * (DW / 2 + 2.2)
    cyl(1.3, 10.5, (x, -WALLD / 2 - 0.7, 5.25), "Basalto", verts=6, r2=0.5)
    for k in range(7):
        a = random.uniform(0, 2 * math.pi); z = random.uniform(1.5, 9)
        o = cyl(0.12, 1.4, (x + math.cos(a) * 1.0, -WALLD / 2 - 0.7 + math.sin(a) * 1.0, z), "Ferro", verts=5, r2=0.0)
        o.rotation_euler = (math.sin(a) * -1.2, math.cos(a) * 1.2, 0)
    sphere(0.45, (x, -WALLD / 2 - 0.7, 10.8), "CristalSangue", sub=1, scale=(1, 1, 2.0))
    # braseiro
    cyl(0.12, 1.1, (x, -WALLD / 2 - 2.4, 0.55), "Ferro", verts=6)
    cyl(0.55, 0.35, (x, -WALLD / 2 - 2.4, 1.2), "Ferro", verts=8, r2=0.75)
    sphere(0.35, (x, -WALLD / 2 - 2.4, 1.35), "Brasa", sub=1, scale=(1.4, 1.4, 0.5))
    socket("Fogo", (x, -WALLD / 2 - 2.4, 1.45), 0, (1, 1, 1))
    # correntes penduradas
    for k in range(8):
        torus(0.12, 0.03, (s * (DW / 2 + 0.9), -WALLD / 2 - 0.1, WALLH - 0.6 - k * 0.22), "Ferro", rot=(0, math.pi / 2 * (k % 2), 0), seg=8)
# ameias quebradas e espinhos no topo
for k in range(9):
    x = -WALLW / 2 + 0.8 + k * (WALLW - 1.6) / 8
    o = cyl(0.35, random.uniform(0.8, 2.2), (x, 0, WALLH + 0.6), "Basalto", verts=4, r2=0.0)
veg("Vines_05", (-(DW / 2 + 3.6), -WALLD / 2 - 0.1, WALLH), 0, 1.0, anchor="top")
finish_model("Arena_Portao_Sombrio", sub="Marcos")

# ================================================================= 3) ARENA DO GUARDIÃO
RA = 23.0
GAP = math.radians(15)
def in_gap(a):
    return abs(((a - math.pi / 2) + math.pi) % (2 * math.pi) - math.pi) < GAP
# penhascos de basalto pontiagudos em anel
n = 46
for i in range(n):
    a = i * 2 * math.pi / n + random.uniform(-0.03, 0.03)
    if in_gap(a): continue
    r = RA + random.uniform(1.2, 3.5)
    hgt = random.uniform(9, 19) if abs(a + math.pi / 2) < 1.4 else random.uniform(7, 14)
    o = cyl(random.uniform(2.4, 3.6), hgt, (math.cos(a) * r, math.sin(a) * r, hgt / 2 - 0.5), random.choice(["Basalto", "Basalto", "BasaltoClaro"]), verts=random.choice([5, 6]), r2=random.uniform(0.3, 1.2))
    o.rotation_euler = (math.sin(a) * random.uniform(0.05, 0.16), -math.cos(a) * random.uniform(0.05, 0.16), random.uniform(0, 3))
    if random.random() < 0.5:
        rock((math.cos(a) * (r - 2.2), math.sin(a) * (r - 2.2), 0.4), random.uniform(0.9, 1.6), sc=(1, 1, 0.7), m="Basalto")
# cristais corrompidos na base dos penhascos
for k in range(14):
    a = random.uniform(0, 2 * math.pi)
    if in_gap(a): continue
    r = RA - 0.6
    for j in range(3):
        o = cyl(random.uniform(0.2, 0.35), random.uniform(0.8, 2.0), (math.cos(a) * r + random.uniform(-0.4, 0.4), math.sin(a) * r + random.uniform(-0.4, 0.4), 0.5), "CristalSangue", verts=5, r2=0.0)
        o.rotation_euler = (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), 0)
# rachaduras em brasa no chão (finas, irregulares, rentes ao chão)
for k in range(7):
    a = k * 2 * math.pi / 7 + random.uniform(-0.3, 0.3)
    r = random.uniform(2.5, 5)
    for j in range(9):
        ln = random.uniform(0.6, 1.3); a += random.uniform(-0.6, 0.6)
        x, y = math.cos(a) * r, math.sin(a) * r
        ang = a + random.uniform(-0.7, 0.7)
        box((ln, 0.06, 0.025), (x + math.cos(ang) * ln / 2, y + math.sin(ang) * ln / 2, 0.02), "Brasa", rot=(0, 0, ang))
        box((ln + 0.15, 0.22, 0.015), (x + math.cos(ang) * ln / 2, y + math.sin(ang) * ln / 2, 0.012), "Escuro", rot=(0, 0, ang))
        if random.random() < 0.3:
            b_ = ang + random.choice((-1, 1)) * random.uniform(0.6, 1.1); lb = ln * 0.6
            box((lb, 0.045, 0.025), (x + math.cos(b_) * lb / 2, y + math.sin(b_) * lb / 2, 0.02), "Brasa", rot=(0, 0, b_))
        r += ln * 0.8
        if r > 18: break
# lajes de pedra rachadas
for k in range(30):
    a = random.uniform(0, 2 * math.pi); r = random.uniform(2, 19)
    o = box((random.uniform(1.2, 2.4), random.uniform(1.0, 2.0), 0.08), (math.cos(a) * r, math.sin(a) * r, 0.03), random.choice(["Basalto", "BasaltoClaro", "PedraEscura"]), bevel=0.02)
    o.rotation_euler = (random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03), random.uniform(0, 3))
# ESQUELETO COLOSSAL semienterrado no fundo (oposto à entrada = -Y)
SP = []
for k in range(15):
    a = -math.pi / 2 + (k - 7) * 0.13
    r = RA - 3.2
    z = 2.2 + 2.6 * math.sin(math.pi * k / 14)
    SP.append(Vector((math.cos(a) * r, math.sin(a) * r, z)))
for p, q in zip(SP, SP[1:]):
    bone(p, q, 0.55)
for k, p in enumerate(SP):
    box((1.3, 0.5, 1.6), tuple(p + Vector((0, 0, 0.8))), "Osso", bevel=0.1)
    if k % 2 == 0 and 1 <= k <= 13:
        inward = Vector((-p.x, -p.y, 0)).normalized()
        pts = [p, p + inward * 2.0 + Vector((0, 0, 4.5)), p + inward * 4.4 + Vector((0, 0, 6.2)), p + inward * 6.2 + Vector((0, 0, 4.6)), p + inward * 6.8 + Vector((0, 0, 2.6))]
        for a_, b_ in zip(pts, pts[1:]):
            bone(a_, b_, 0.34)
        if k in (4, 10):   # gaiola pendurada na costela
            tip = pts[3]
            for c in range(7):
                torus(0.13, 0.035, tuple(tip - Vector((0, 0, 0.4 + c * 0.28))), "Ferro", rot=(0, math.pi / 2 * (c % 2), 0), seg=8)
            cz = tip.z - 3.2
            for b in range(8):
                aa = b * math.pi / 4
                cyl(0.035, 1.6, (tip.x + math.cos(aa) * 0.6, tip.y + math.sin(aa) * 0.6, cz), "Ferro", verts=5)
            cyl(0.66, 0.08, (tip.x, tip.y, cz - 0.8), "Ferro", verts=8); cyl(0.66, 0.08, (tip.x, tip.y, cz + 0.8), "Ferro", verts=8)
            cyl(0.15, 0.5, (tip.x, tip.y, cz + 1.0), "Ferro", verts=6, r2=0.02)
            sphere(0.22, (tip.x + 0.1, tip.y, cz - 0.6), "Osso", sub=1)
# crânio colossal
SK = Vector((0, -(RA - 1.0), 0))
sphere(3.4, tuple(SK + Vector((0, 0, 3.2))), "Osso", sub=2, scale=(1.1, 1.25, 0.95), jitter=0.15)
box((4.2, 3.2, 1.4), tuple(SK + Vector((0, 2.6, 1.0))), "Osso", bevel=0.3)       # focinho
for s in (-1, 1):
    sphere(0.95, tuple(SK + Vector((s * 1.5, 3.0, 3.6))), "Escuro", sub=1)          # órbitas
    sphere(0.42, tuple(SK + Vector((s * 1.5, 3.55, 3.6))), "CristalSangue", sub=1)  # olhos
    pts = [SK + Vector((s * 2.6, 0.5, 5.2)), SK + Vector((s * 5.0, 1.0, 7.0)), SK + Vector((s * 6.0, 2.6, 9.2)), SK + Vector((s * 5.4, 4.0, 10.6))]
    for k_, (a_, b_) in enumerate(zip(pts, pts[1:])):
        bone(a_, b_, 0.7 - k_ * 0.2, "BasaltoClaro")   # chifres
for k in range(9):  # dentes
    x = -1.8 + k * 0.45
    cyl(0.16, 0.9, tuple(SK + Vector((x, 4.1, 0.5))), "Osso", verts=5, r2=0.0)
box((4.4, 2.2, 0.6), tuple(SK + Vector((0.4, 3.6, 0.2))), "Osso", bevel=0.2, rot=(0.15, 0, 0.12))  # mandíbula caída
# estacas com crânios
for k in range(12):
    a = random.uniform(0, 2 * math.pi)
    if in_gap(a) or abs(a + math.pi / 2) < 0.9: continue
    r = random.uniform(19, 21.5)
    x, y = math.cos(a) * r, math.sin(a) * r
    o = cyl(0.12, 3.2, (x, y, 1.5), random.choice(["Madeira", "MadeiraQueimada"]), verts=6, r2=0.02)
    o.rotation_euler = (random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2), 0)
    sphere(0.32, (x, y, 2.4), "Osso", sub=1, scale=(1, 1.1, 1))
    for s in (-1, 1):
        sphere(0.08, (x + s * 0.12, y - 0.25, 2.45), "Escuro", sub=1)
# braseiros com sockets de fogo
for k in range(6):
    a = k * 2 * math.pi / 6 + math.pi / 6
    if in_gap(a): a += 0.5
    x, y = math.cos(a) * 18.5, math.sin(a) * 18.5
    for j in range(3):
        aa = j * 2 * math.pi / 3
        o = cyl(0.07, 1.3, (x + math.cos(aa) * 0.35, y + math.sin(aa) * 0.35, 0.6), "Ferro", verts=5); o.rotation_euler = (math.sin(aa) * 0.3, -math.cos(aa) * 0.3, 0)
    cyl(0.6, 0.35, (x, y, 1.3), "Ferro", verts=8, r2=0.8)
    sphere(0.4, (x, y, 1.45), "Brasa", sub=1, scale=(1.5, 1.5, 0.5))
    socket("Fogo", (x, y, 1.55), 0, (1, 1, 1))
# engrenagem gigante enferrujada semienterrada + canos quebrados
GG = Vector((math.cos(math.radians(20)) * 19.5, math.sin(math.radians(20)) * 19.5, 1.2))
gear(tuple(GG), 3.4, m="Ferrugem", rot=(math.pi / 2 + 0.25, 0, math.radians(20) + math.pi / 2), teeth=14, thick=0.6)
pipe([(GG.x - 2, GG.y + 4, 0.2), (GG.x - 2, GG.y + 4, 3.0), (GG.x - 4, GG.y + 5, 3.4)], r=0.35, m="Ferrugem")
# estandartes rasgados da Ordem
for k in range(4):
    a = math.radians([150, 205, 335, 30][k])
    x, y = math.cos(a) * 20.5, math.sin(a) * 20.5
    cyl(0.09, 6.0, (x, y, 3.0), "Ferro", verts=6)
    box((1.6, 0.06, 0.08), (x, y, 5.8), "Ferro", rot=(0, 0, a + math.pi / 2))
    rag = []
    for j in range(5):
        hgt = random.uniform(2.2, 3.4)
        rag.append(box((0.3, 0.03, hgt), (x + math.cos(a + math.pi / 2) * (-0.6 + j * 0.3), y + math.sin(a + math.pi / 2) * (-0.6 + j * 0.3), 5.75 - hgt / 2), "Estandarte", rot=(0, 0, a + math.pi / 2)))
    cyl(0.3, 0.04, (x - math.cos(a) * 0.05, y - math.sin(a) * 0.05, 4.8), "Latao", rot=(math.pi / 2, 0, a + math.pi / 2), verts=12)
# ossos espalhados
for k in range(40):
    a = random.uniform(0, 2 * math.pi); r = random.uniform(5, 21)
    x, y = math.cos(a) * r, math.sin(a) * r
    o = cyl(0.07, random.uniform(0.4, 1.0), (x, y, 0.07), "Osso", verts=5)
    o.rotation_euler = (math.pi / 2, 0, random.uniform(0, 3))
for k in range(8):
    a = random.uniform(0, 2 * math.pi); r = random.uniform(8, 20)
    sphere(0.2, (math.cos(a) * r, math.sin(a) * r, 0.12), "Osso", sub=1, scale=(1, 1.15, 0.9))
# vegetação morta/escura
for k in range(10):
    a = random.uniform(0, 2 * math.pi)
    if in_gap(a): continue
    veg(random.choice(["Fern_01", "Shrub_01"]), (math.cos(a) * 21.5, math.sin(a) * 21.5, 0), random.uniform(0, 360), random.uniform(0.6, 0.9), leaf="MadeiraQueimada")
finish_model("Arena_Guardiao", sub="Marcos")

# ---------------------------------------------------------------- exportar + render
for o in MODELS:
    bpy.ops.object.select_all(action="DESELECT")
    o.location = (0, 0, 0); o.select_set(True)
    for c in o.children: c.select_set(True)
    bpy.context.view_layer.objects.active = o
    path = os.path.join(OUT, EXPORT_SUB.get(o.name, ""), o.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, object_types={"MESH", "EMPTY"},
                             use_custom_props=True, mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False)
    print("FBX", path)
MODELS[0].location = (-30, 0, 0); MODELS[1].location = (0, 30, 0); MODELS[2].location = (0, 0, 0)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.01)); g = bpy.context.active_object
gm = mat("Chao", (0.4, 0.34, 0.25)); g.data.materials.append(gm)
bpy.ops.object.light_add(type="SUN"); bpy.context.active_object.rotation_euler = (math.radians(55), 0, math.radians(-30)); bpy.context.active_object.data.energy = 2.5
w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
next(n_ for n_ in w.node_tree.nodes if n_.type == "BACKGROUND").inputs[0].default_value = (0.5, 0.55, 0.65, 1)
bpy.ops.object.camera_add(location=(0, 48, 24)); cam = bpy.context.active_object
cam.rotation_euler = (math.radians(62), 0, math.radians(180)); cam.data.lens = 28; scene.camera = cam
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Fonte~", "Arena_Ponte.blend"))
try: scene.render.engine = "BLENDER_EEVEE"
except TypeError: pass
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1400, 800
RD = sys.argv[sys.argv.index("--") + 3]
scene.render.filepath = os.path.join(RD, "arena_nova.png"); bpy.ops.render.render(write_still=True)
cam.location = (0, -10, 6); cam.rotation_euler = (math.radians(80), 0, 0)
scene.render.filepath = os.path.join(RD, "arena_fundo.png"); bpy.ops.render.render(write_still=True)
cam.location = (-22, -12, 3); cam.rotation_euler = (math.radians(82), 0, math.radians(-50))
scene.render.filepath = os.path.join(RD, "ponte_nova.png"); bpy.ops.render.render(write_still=True)
print("OK")
