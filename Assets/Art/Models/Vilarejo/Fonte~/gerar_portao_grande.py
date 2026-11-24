# Portão da Colheita — portão grande da arena do Guardião (substitui a portinha do SM_Arena_Portao_Sombrio).
# Identidade: portas de ferro com garras de goblin em relevo agarrando a fechadura do olho em chamas azuis;
# correntes de Éter em X (objeto separado, some quando a lanterna abre o selo); arquivoltas com runas e frascos
# de alma; crânio de fera com chifres; torres com estandartes; engrenagens emperradas no túnel.
# A lanterna (chave do selo) fica em gerar_lanterna.py.
# blender -b --python gerar_portao_grande.py -- <Assets/Art/Models/Vilarejo> <gerar_vilarejo.py> <pasta de renders>
import sys, os
SRC = sys.argv[sys.argv.index("--") + 2]
code = open(SRC, encoding="utf-8").read()
exec(compile(code[:code.index("# ================================================================= MODELOS")], SRC, "exec"))
random.seed(21)

mat("Basalto", (0.14, 0.13, 0.15), rough=0.9)
mat("BasaltoMedio", (0.19, 0.18, 0.2), rough=0.9)
mat("BasaltoClaro", (0.25, 0.23, 0.25), rough=0.9)
mat("PedraEntalhe", (0.36, 0.33, 0.35), rough=0.85)
mat("FerroPortao", (0.1, 0.1, 0.12), rough=0.5, metal=0.8)
mat("BronzeVelho", (0.42, 0.27, 0.12), rough=0.4, metal=0.85)
mat("Ferrugem", (0.38, 0.2, 0.12), rough=0.8, metal=0.4)
mat("Patina", (0.2, 0.42, 0.36), rough=0.85, metal=0.2)
mat("Osso", (0.80, 0.74, 0.60), rough=0.7)
mat("CristalSangue", (0.9, 0.12, 0.1), rough=0.1, emit=(1.0, 0.08, 0.05), strength=3.0)
mat("Brasa", (0.95, 0.28, 0.04), rough=0.5, emit=(1.0, 0.25, 0.02), strength=2.5)
mat("Estandarte", (0.3, 0.04, 0.05), rough=0.9)
mat("RunaEter", (0.3, 0.65, 1.0), rough=0.3, emit=(0.25, 0.6, 1.0), strength=3.0)
mat("ChamaEter", (0.18, 0.5, 1.0), rough=0.3, emit=(0.15, 0.45, 1.0), strength=2.5)
mat("ChamaNucleo", (0.82, 0.94, 1.0), rough=0.3, emit=(0.6, 0.85, 1.0), strength=3.5)
vid = mat("Vidro", (0.45, 0.75, 1.0), rough=0.0)
bv = next(n for n in vid.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); bv.inputs["Alpha"].default_value = 0.15
vid.diffuse_color = (0.45, 0.75, 1.0, 0.15)
try: vid.surface_render_method = "BLENDED"
except Exception: pass

# ---------------------------------------------------------------- helpers
def lathe(prof, m, n=8, rot0=0.0, twist=0.0, c=(0.0, 0.0)):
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

def tube(pts, r, m, verts=6, joints=None, r_end=None):
    n = len(pts) - 1
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        p, q = Vector(p), Vector(q); d = q - p
        ra = r if r_end is None else r + (r_end - r) * i / n
        rb = r if r_end is None else r + (r_end - r) * (i + 1) / n
        o = cyl(ra, d.length, tuple((p + q) / 2), m, verts=verts, r2=None if r_end is None else rb)
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    for i, p in enumerate(pts[1:-1] if joints else ()):
        rr = r if r_end is None else r + (r_end - r) * (i + 1) / n
        sphere(rr * 1.1, tuple(p), joints, sub=1)

def cone_to(p, q, r, m, verts=5):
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

def take(n0):
    objs = CUR[n0:]; del CUR[n0:]
    for o in objs:
        for md in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name)
    return objs

def set_origin(o, loc):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    scene.cursor.location = loc; bpy.ops.object.origin_set(type="ORIGIN_CURSOR"); scene.cursor.location = (0, 0, 0)
    bpy.ops.object.shade_flat()

def vous(r0, r1, a0, a1, n, y, dep, mats, cz=None, bevel=0.03, gap=0.04):
    """Aduelas de um arco (centro em x=0, z=cz) entre os ângulos a0 e a1."""
    cz = ZS if cz is None else cz
    out = []
    for i in range(n):
        a = a0 + (i + 0.5) * (a1 - a0) / n
        rr = (r0 + r1) / 2
        o = box((r1 - r0, dep, rr * abs(a1 - a0) / n - gap), (math.cos(a) * rr, y, cz + math.sin(a) * rr), mats[i % len(mats)], bevel=bevel)
        o.rotation_euler = (0, math.pi - a, 0)
        out.append((a, rr, i))
    return out

def jamb(x0, x1, y, dep, z0, z1, mats, h=0.62, bevel=0.03):
    """Pilha de blocos dos dois lados (x0..x1 positivo, espelhado)."""
    out = []
    for s in (-1, 1):
        z = z0; k = 0
        while z < z1 - 0.02:
            hh = min(h * (1.0 if k % 2 == 0 else 0.78), z1 - z)
            box((x1 - x0, dep, hh - 0.04), (s * (x0 + x1) / 2, y, z + hh / 2), mats[k % len(mats)], bevel=bevel)
            out.append((s * (x0 + x1) / 2, z + hh / 2)); z += hh; k += 1
    return out

def courses(y, dep, x0, x1, z0, z1, skip, mats, h=0.9, lmin=1.3, lmax=2.3, bevel=0.0):
    z = z0; row = 0
    while z < z1 - 0.05:
        hh = min(h, z1 - z); x = x0 - (random.uniform(0.3, lmin) if row % 2 else 0)
        while x < x1:
            L = random.uniform(lmin, lmax); xa, xb = max(x, x0), min(x + L, x1)
            if xb - xa > 0.35 and not skip(xa, xb, z, z + hh):
                box((xb - xa - 0.05, dep, hh - 0.05), ((xa + xb) / 2, y + random.uniform(-0.025, 0.025), z + hh / 2), random.choice(mats), bevel=bevel)
            x += L
        z += hh; row += 1

def glyph(c, ang, size, y, m="RunaEter"):
    """Runa de 1-3 traços no plano XZ, girada pelo ângulo da pedra."""
    g = random.choice([[(0, 0, 1, 0)], [(-0.22, 0, 1, 0.35), (0.22, 0, 1, -0.35)], [(0, -0.1, 0.8, 0), (0, 0.38, 0.7, math.pi / 2)],
                       [(0, 0, 1.1, 0.6), (0, 0, 1.1, -0.6)], [(0, 0, 1, 0), (0.28, 0.2, 0.5, -0.8), (-0.28, 0.2, 0.5, 0.8)]])
    ca, sa = math.cos(ang), math.sin(ang)
    for du, dv, ln, a in g:
        x = c[0] + (du * ca + dv * sa) * size; z = c[1] + (-du * sa + dv * ca) * size
        box((0.06 * size / 0.35, 0.03, ln * size), (x, y, z), m, rot=(0, ang + a, 0))

def sigil(sc, plate="BronzeVelho"):
    """Selo do olho em chamas azuis na origem, plano XZ, de frente para -Y (raio ~sc)."""
    cyl(sc, 0.08 * sc, (0, 0, 0), plate, rot=(math.pi / 2, 0, 0), verts=10)
    cyl(sc * 0.78, 0.04 * sc, (0, -0.05 * sc, 0), "FerroPortao", rot=(math.pi / 2, 0, 0), verts=16)
    h, sg_ = 0.5 * sc, 0.28 * sc
    rc = (h * h + sg_ * sg_) / (2 * sg_); cz = sg_ - rc
    xs = [-h + i * 2 * h / 8 for i in range(9)]
    for sg in (1, -1):
        pts = [(x, sg * (cz + math.sqrt(max(rc * rc - x * x, 0)))) for x in xs]
        for p, q in zip(pts, pts[1:]):
            seg(p, q, 0.07 * sc, 0.05 * sc, -0.09 * sc, "RunaEter")
    box((0.08 * sc, 0.05 * sc, 0.38 * sc), (0, -0.1 * sc, 0), "RunaEter")
    cone_to((0, -0.08 * sc, 0.3 * sc), (0, -0.08 * sc, 0.72 * sc), 0.11 * sc, "RunaEter", verts=4)
    for sx in (-1, 1):
        cone_to((sx * 0.2 * sc, -0.08 * sc, 0.26 * sc), (sx * 0.4 * sc, -0.08 * sc, 0.58 * sc), 0.08 * sc, "RunaEter", verts=4)

def link_chain(p, q, sag, R=0.1, r=0.03, step=0.24, m="Ferro", glow=4):
    """Corrente de elos ovais de p a q, com barriga; um elo de éter a cada `glow`."""
    p, q = Vector(p), Vector(q); mid = (p + q) / 2 + Vector((0, 0, -sag))
    n = max(2, int((q - p).length / step))
    for i in range(n):
        t = (i + 0.5) / n
        c = (1 - t) ** 2 * p + 2 * (1 - t) * t * mid + t * t * q
        tan = (2 * (1 - t) * (mid - p) + 2 * t * (q - mid)).normalized()
        side = tan.cross(Vector((0, 1, 0)))
        if side.length < 1e-4: side = tan.cross(Vector((1, 0, 0)))
        side.normalize()
        zax = side if i % 2 == 0 else tan.cross(side).normalized()
        M = Matrix((tan, zax.cross(tan), zax)).transposed().to_4x4()
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=6, minor_segments=4)
        o = bpy.context.active_object
        o.matrix_world = Matrix.Translation(c) @ M @ Matrix.Diagonal((1.45, 1.0, 1.0, 1.0))
        _finish(o, "RunaEter" if glow and i % glow == glow // 2 else m, None)

# ================================================================= MEDIDAS
DW = 6.4; R = DW / 2; ZS = 5.4            # vão 6,4 m, arco pleno nasce a 5,4 m (topo 8,6 m)
WALLW, WALLH, WALLD = 17.0, 12.5, 3.0
FY = -WALLD / 2                           # face externa (-Y = lado de quem chega)
T = 0.45; YD = WALLD / 2 - T / 2 - 0.05   # folhas na face interna: abrem para dentro da arena
RL = R - 0.03
YH = YD + T / 2                           # linha das dobradiças
YF = YD - T / 2                           # face frontal das folhas
ZLOCK = 3.3                               # centro da fechadura do olho
NARC = 8
A3 = 5.0                                  # raio externo das arquivoltas
PX = 6.5                                  # eixo das torres

# ================================================================= FOLHAS (mesh próprio, pivô na dobradiça)
def leaf(s):
    n0 = len(CUR)
    xin = s * 0.01
    angs = [math.pi - (math.pi / 2) * i / NARC if s < 0 else (math.pi / 2) * i / NARC for i in range(NARC + 1)]
    prof = [(xin, 0.08), (s * RL, 0.08)] + [(math.cos(a) * RL, ZS + math.sin(a) * RL) for a in angs]
    prof[-1] = (xin, ZS + RL)
    prism(prof, YF, YD + T / 2, "FerroPortao")
    fy = YF - 0.04
    def P(u, z, y): return (s * u, y, z)     # u = distância do encontro das folhas (positivo para a dobradiça)
    # moldura de bronze rebitada
    box((0.3, 0.08, ZS - 0.1), P(RL - 0.15, ZS / 2 + 0.05, fy), "BronzeVelho", bevel=0.02)
    box((RL - 0.05, 0.08, 0.3), P(RL / 2, 0.25, fy), "BronzeVelho", bevel=0.02)
    box((0.22, 0.08, ZS + RL - 0.25), P(0.11, (ZS + RL) / 2 + 0.02, fy), "BronzeVelho", bevel=0.02)
    for i in range(NARC):
        p = (math.cos(angs[i]) * (RL - 0.15), ZS + math.sin(angs[i]) * (RL - 0.15))
        q = (math.cos(angs[i + 1]) * (RL - 0.15), ZS + math.sin(angs[i + 1]) * (RL - 0.15))
        seg(p, q, 0.3, 0.08, fy, "BronzeVelho")
    box((RL - 0.3, 0.08, 0.24), P(RL / 2, ZS - 0.05, fy), "BronzeVelho", bevel=0.02)
    for k in range(12):
        sphere(0.05, P(RL - 0.15, 0.45 + k * 0.42, fy - 0.05), "Latao", sub=1)
    for k in range(7):
        sphere(0.05, P(0.35 + k * 0.42, 0.25, fy - 0.05), "Latao", sub=1)
    # rodapé: faixas rebitadas
    for z in (0.72, 1.22):
        box((RL - 0.55, 0.06, 0.16), P(RL / 2 - 0.05, z, YF - 0.03), "Ferro")
        for k in range(6):
            sphere(0.04, P(0.4 + k * 0.42, z, YF - 0.07), "Latao", sub=1)
    # arco superior: raios de bronze com veios de éter
    for k in range(5):
        a = math.radians(100 + k * 18); a = a if s < 0 else math.pi - a
        seg((math.cos(a) * 0.7, ZS + math.sin(a) * 0.7), (math.cos(a) * (RL - 0.35), ZS + math.sin(a) * (RL - 0.35)), 0.15, 0.06, YF - 0.03, "BronzeVelho")
        a2 = math.radians(109 + k * 18); a2 = a2 if s < 0 else math.pi - a2
        if k < 4:
            seg((math.cos(a2) * 1.1, ZS + math.sin(a2) * 1.1), (math.cos(a2) * (RL - 0.5), ZS + math.sin(a2) * (RL - 0.5)), 0.045, 0.03, YF - 0.012, "RunaEter")
    # fechadura do olho (metade): placa, dentes, anel rebitado, runas, anel de éter
    hal = [math.pi * 1.5 - math.pi * i / 12 if s < 0 else -math.pi / 2 + math.pi * i / 12 for i in range(13)]
    prism([(xin, ZLOCK - 1.3)] + [(math.cos(a) * 1.3, ZLOCK + math.sin(a) * 1.3) for a in hal[1:-1]] + [(xin, ZLOCK + 1.3)], YF - 0.1, YF + 0.02, "Ferro")
    for a in hal[:-1]:
        am = a + (hal[1] - hal[0]) / 2
        box((0.18, 0.1, 0.15), (math.cos(am) * 1.37, YF - 0.06, ZLOCK + math.sin(am) * 1.37), "Latao", rot=(0, -am, 0), bevel=0.015)
    for p_, q_ in zip(hal, hal[1:]):
        seg((math.cos(p_) * 1.22, ZLOCK + math.sin(p_) * 1.22), (math.cos(q_) * 1.22, ZLOCK + math.sin(q_) * 1.22), 0.14, 0.08, YF - 0.14, "BronzeVelho")
        seg((math.cos(p_) * 0.84, ZLOCK + math.sin(p_) * 0.84), (math.cos(q_) * 0.84, ZLOCK + math.sin(q_) * 0.84), 0.05, 0.05, YF - 0.13, "RunaEter")
    for a in hal[1:-1:2]:
        sphere(0.045, (math.cos(a) * 1.22, YF - 0.2, ZLOCK + math.sin(a) * 1.22), "Latao", sub=1)
        box((0.04, 0.04, 0.15), (math.cos(a) * 1.02, YF - 0.12, ZLOCK + math.sin(a) * 1.02), "RunaEter", rot=(0, math.pi / 2 - a, 0))
    h, sg_ = 0.62, 0.34
    rc = (h * h + sg_ * sg_) / (2 * sg_); cz = sg_ - rc
    xs = [s * h * (1 - i / 6) for i in range(7)]
    for sg in (1, -1):
        pts = [(x, ZLOCK + sg * (cz + math.sqrt(max(rc * rc - x * x, 0)))) for x in xs]
        for p_, q_ in zip(pts, pts[1:]):
            seg(p_, q_, 0.07, 0.06, YF - 0.16, "RunaEter")
    for i in range(6):   # íris de bronze
        a0 = math.pi / 2 + i * math.pi / 6; a1 = a0 + math.pi / 6
        if s > 0: a0, a1 = math.pi - a0, math.pi - a1
        seg((math.cos(a0) * 0.24, ZLOCK + math.sin(a0) * 0.24), (math.cos(a1) * 0.24, ZLOCK + math.sin(a1) * 0.24), 0.06, 0.06, YF - 0.17, "BronzeVelho")
    box((0.05, 0.06, 0.4), P(0.03, ZLOCK, YF - 0.19), "RunaEter")                       # pupila = fechadura
    for (u0, z0, u1, z1, r_) in ((0.12, 0.42, 0.2, 0.86, 0.075), (0.38, 0.33, 0.58, 0.7, 0.06), (0.03, 0.46, 0.03, 0.98, 0.04)):
        cone_to(P(u0, ZLOCK + z0, YF - 0.15), P(u1, ZLOCK + z1, YF - 0.15), r_, "Latao", verts=4)
    # garra de goblin em relevo agarrando a fechadura
    yr = YF - 0.12
    palm = Vector((1.95, ZLOCK))
    sphere(0.4, P(palm.x, palm.y, yr), "BronzeVelho", sub=2, scale=(1.0, 0.45, 1.15))
    for th, rr in ((62, 0.11), (30, 0.12), (-30, 0.12), (-62, 0.11), (-102, 0.12)):
        t = math.radians(th); tm = t * 0.55
        tip = Vector((math.cos(t) * 1.38, ZLOCK + math.sin(t) * 1.38))
        mid = Vector((math.cos(tm) * 1.62, ZLOCK + math.sin(tm) * 1.62))
        kn = palm + (mid - palm).normalized() * 0.3
        tube([P(kn.x, kn.y, yr), P(mid.x, mid.y, yr), P(tip.x, tip.y, yr)], rr, "BronzeVelho", verts=6, joints="BronzeVelho")
        sphere(rr * 1.35, P(mid.x, mid.y, yr), "BronzeVelho", sub=1)
        nail = Vector((math.cos(t * 1.1) * 1.16, ZLOCK + math.sin(t * 1.1) * 1.16))
        cone_to(P(tip.x, tip.y, yr), P(nail.x, nail.y, yr - 0.02), rr * 0.95, "Latao", verts=4)
    arm = [P(palm.x, palm.y, yr), P(2.5, ZLOCK - 0.9, yr), P(2.95, ZLOCK - 1.9, yr)]
    tube(arm, 0.22, "BronzeVelho", verts=7, joints="BronzeVelho", r_end=0.26)
    o = cyl(0.29, 0.16, P(2.22, ZLOCK - 0.45, yr), "Latao", verts=8); o.rotation_euler = (Vector(arm[1]) - Vector(arm[0])).to_track_quat("Z", "Y").to_euler()
    for k, (u, z) in enumerate(((2.35, ZLOCK - 0.62), (2.65, ZLOCK - 1.2), (2.85, ZLOCK - 1.65))):
        cone_to(P(u, z, yr - 0.15), P(u + 0.12, z + 0.25, yr - 0.45), 0.08, "Ferro", verts=4)
    # dobradiças: braçadeiras com ponta de lança (frente e verso) + tambor no eixo
    for z in (0.92, 4.85, 6.3):
        for yy in (YF - 0.05, YD + T / 2 + 0.05):
            box((1.5, 0.07, 0.26), P(RL - 0.75, z, yy), "Ferrugem", bevel=0.01)
            cone_to(P(RL - 1.48, z, yy), P(RL - 1.85, z, yy), 0.2, "Ferrugem", verts=4)
            sphere(0.05, P(RL - 0.4, z, yy - 0.05 if yy < YD else yy + 0.05), "Ferro", sub=1)
        cyl(0.17, 0.6, (s * RL, YH, z), "Ferro", verts=8)
    # verso: travessas e mão-francesa
    yb = YD + T / 2 + 0.08
    for z in (1.3, 3.2, 5.0):
        box((RL - 0.25, 0.16, 0.32), P(RL / 2, z, yb), "FerroPortao", bevel=0.02)
    seg((s * 0.35, 1.3), (s * (RL - 0.35), 5.0), 0.26, 0.14, yb, "FerroPortao")
    # sapata gasta + pátina
    box((RL - 0.05, T + 0.1, 0.16), P(RL / 2 + 0.02, 0.16, YD), "Ferrugem")
    for _ in range(4):
        x = random.uniform(0.5, RL - 0.5); hh = random.uniform(0.3, 0.8)
        box((random.uniform(0.05, 0.1), 0.02, hh), P(x, 1.14 - hh / 2, YF - 0.005), "Patina")
    lf = _join(take(n0), "SM_Arena_Portao_Grande_Folha_" + ("E" if s < 0 else "D"))
    set_origin(lf, (s * RL, YH, 0.0))
    return lf

LEAVES = [leaf(-1), leaf(1)]

# ================================================================= CORRENTES DE ÉTER (mesh próprio: some ao abrir o selo)
n0 = len(CUR)
YC = YF - 0.42
for s in (-1, 1):
    for za, sag in ((1.25, 0.05), (5.6, 0.35)):
        box((0.14, 0.5, 0.5), (s * 3.0, 0.78, za), "Ferro", bevel=0.03)
        torus(0.15, 0.04, (s * 2.86, 0.72, za), "Ferro", rot=(math.pi / 2, 0, math.pi / 2), seg=8)
        link_chain((s * 2.82, YC + 0.05, za), (s * 0.3, YC, ZLOCK + (0.2 if za > ZLOCK else -0.2)), sag)
torus(0.33, 0.075, (0, YC, ZLOCK), "Ferro", rot=(math.pi / 2, 0, 0), seg=12)
torus(0.26, 0.025, (0, YC - 0.05, ZLOCK), "RunaEter", rot=(math.pi / 2, 0, 0), seg=12)
CHAINS = _join(take(n0), "SM_Arena_Portao_Grande_Correntes")
set_origin(CHAINS, (0, YC, ZLOCK))

# ================================================================= MURALHA (núcleo com vão em arco)
wall = box((WALLW, WALLD, WALLH), (0, 0, WALLH / 2), "Basalto")
bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=WALLD + 2, location=(0, 0, ZS), rotation=(math.pi / 2, 0, 0), vertices=4 * NARC)
c1 = bpy.context.active_object; c1.name = "CUTTER"; c1.hide_render = True; CUTTERS.append(c1)
c2 = cutter_box((0, 0, (ZS - 1) / 2), (DW, WALLD + 2, ZS + 1))
for c in (c1, c2):
    md = wall.modifiers.new("vao", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c
    try: md.solver = SOLVER
    except Exception: pass

def skip_front(xa, xb, za, zb):
    for x in (xa, xb, (xa + xb) / 2):
        for z in (za, zb, (za + zb) / 2):
            ax = abs(x)
            if ax < A3 + 0.08 and (z < ZS or x * x + (z - ZS) ** 2 < (A3 + 0.08) ** 2): return True
            if PX - 1.45 < ax < PX + 1.45: return True
    return False
def skip_back(xa, xb, za, zb):
    for x in (xa, xb, (xa + xb) / 2):
        for z in (za, zb, (za + zb) / 2):
            if abs(x) < R + 0.7 and (z < ZS or x * x + (z - ZS) ** 2 < (R + 0.7) ** 2): return True
    return False
courses(FY - 0.06, 0.2, -WALLW / 2, WALLW / 2, 0.0, WALLH, skip_front, ["Basalto", "BasaltoMedio", "BasaltoMedio", "BasaltoClaro"], bevel=0.04)
courses(-FY + 0.06, 0.16, -WALLW / 2, WALLW / 2, 0.0, WALLH, skip_back, ["Basalto", "BasaltoMedio", "BasaltoClaro"])
vous(R, R + 0.6, math.pi, 0, 13, -FY + 0.14, 0.32, ["BasaltoClaro", "PedraEntalhe"])          # arco do lado da arena
jamb(R, R + 0.6, -FY + 0.14, 0.32, 0, ZS - 0.05, ["BasaltoClaro", "PedraEntalhe"])

# ---- arquivoltas escalonadas (frente): lisa / entalhada com runas / com frascos de alma
vous(R, R + 0.55, math.pi, 0, 15, FY - 0.15, 0.4, ["BasaltoClaro", "BasaltoMedio"])
jamb(R, R + 0.55, FY - 0.15, 0.4, 0, ZS - 0.2, ["BasaltoClaro", "BasaltoMedio"])
for (a, rr, i) in vous(R + 0.55, R + 1.15, math.pi, 0, 15, FY - 0.35, 0.8, ["PedraEntalhe"]):
    if i != 7:
        glyph((math.cos(a) * rr, ZS + math.sin(a) * rr), math.pi / 2 - a, 0.32, FY - 0.76)
for (x, z) in jamb(R + 0.55, R + 1.15, FY - 0.35, 0.8, 0, ZS - 0.2, ["PedraEntalhe"]):
    glyph((x, z), 0.0, 0.3, FY - 0.76)
FLASKS = []
for (a, rr, i) in vous(R + 1.15, A3, math.pi, 0, 13, FY - 0.55, 1.2, ["BasaltoMedio", "BasaltoClaro"], bevel=0.04):
    if i % 2 == 1 and i != 6:
        FLASKS.append((math.cos(a) * rr, ZS + math.sin(a) * rr))
jamb(R + 1.15, A3, FY - 0.55, 1.2, 0, ZS - 0.2, ["BasaltoMedio", "BasaltoClaro"], h=0.75, bevel=0.04)
for s in (-1, 1):   # impostas (capitéis) na linha de nascença
    box((A3 - R + 0.4, 1.5, 0.42), (s * (R + A3) / 2, FY - 0.55, ZS - 0.1), "PedraEntalhe", bevel=0.05)
    box((A3 - R + 0.2, 1.3, 0.25), (s * (R + A3) / 2, FY - 0.5, 0.12), "PedraEntalhe", bevel=0.04)   # base
# selo do olho na chave da arquivolta entalhada
n0 = len(CUR); sigil(0.3); place(n0, Matrix.Translation((0, FY - 0.78, ZS + R + 0.85)))
# frascos de alma engaiolados (a colheita)
for (x, z) in FLASKS:
    n0 = len(CUR)
    box((0.08, 0.5, 0.08), (0, 0.3, 0.32), "Ferro")
    lathe([(0.05, -0.31), (0.1, -0.27), (0.1, -0.22)], "Latao", n=6)
    lathe([(0.09, -0.22), (0.13, -0.12), (0.13, 0.14), (0.09, 0.26)], "Vidro", n=6)
    sphere(0.085, (0, 0, 0.01), "ChamaEter", sub=2, scale=(1, 1, 1.35))
    sphere(0.04, (0, 0, -0.02), "ChamaNucleo", sub=1)
    lathe([(0.09, 0.26), (0.11, 0.29), (0.1, 0.33), (0.04, 0.37)], "Latao", n=6)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.4
        cyl(0.012, 0.5, (math.cos(a) * 0.137, math.sin(a) * 0.137, 0.02), "Ferro", verts=4)
    torus(0.05, 0.012, (0, 0, 0.4), "Ferro", rot=(math.pi / 2, 0, 0), seg=8)
    place(n0, Matrix.Translation((x, FY - 1.4, z)) @ Matrix.Diagonal((1.7, 1.7, 1.7, 1.0)))

# ---- crânio de fera com chifres sobre a chave
n0 = len(CUR)
sphere(1.25, (0, 0.3, 0.3), "Osso", sub=2, scale=(1.2, 1.05, 0.95), jitter=0.05)
box((2.3, 0.6, 0.42), (0, -0.8, 0.4), "Osso", bevel=0.12)
box((1.3, 1.3, 0.75), (0, -1.1, -0.3), "Osso", bevel=0.18)
box((0.95, 0.55, 0.6), (0, -1.75, -0.42), "Osso", bevel=0.15)
for sx in (-1, 1):
    box((0.16, 0.1, 0.28), (sx * 0.2, -2.04, -0.28), "Escuro", rot=(0, sx * 0.3, 0))
    sphere(0.33, (sx * 0.62, -0.95, 0.08), "Escuro", sub=1, scale=(1, 0.6, 0.85))
    sphere(0.2, (sx * 0.62, -1.1, 0.08), "CristalSangue", sub=1)
    cone_to((sx * 0.42, -1.75, -0.65), (sx * 0.5, -1.82, -1.55), 0.14, "Osso", verts=6)   # presas
    hp = []
    for k in range(9):
        t = k / 8
        hp.append((sx * (1.05 + 1.9 * math.sin(t * math.pi / 2)), 0.15 - 0.9 * t * t, 0.6 + 2.5 * t ** 1.4))
    tube(hp, 0.42, "Osso", verts=8, joints="Osso", r_end=0.05)
    for k in (2, 4, 6):
        torus(0.42 - 0.37 * k / 8 + 0.02, 0.035, hp[k], "BasaltoClaro", rot=Vector(hp[k + 1]).__sub__(Vector(hp[k])).to_track_quat("Z", "Y").to_euler(), seg=10)
for k in range(5):
    cone_to(((-0.32 + k * 0.16), -1.98, -0.7), ((-0.32 + k * 0.16), -2.0, -0.98), 0.055, "Osso", verts=4)
for _ in range(4):
    a = random.uniform(-0.8, 0.8)
    box((0.04, 0.06, random.uniform(0.4, 0.7)), (random.uniform(-0.8, 0.8), -0.62, random.uniform(0.6, 1.2)), "Escuro", rot=(0.4, a, 0))
place(n0, Matrix.Translation((0, FY - 1.25, ZS + A3 + 0.95)))

# ================================================================= TORRES LATERAIS
for s in (-1, 1):
    px = s * PX
    tiers = [(0.0, 6.0, 2.8, 1.9), (6.3, 10.5, 2.4, 1.6), (10.8, 13.5, 2.0, 1.3)]
    for (z0, z1, w, d) in tiers:
        cy = -1.0 - d / 2
        box((w, d, z1 - z0), (px, cy, (z0 + z1) / 2), "BasaltoMedio", bevel=0.06)
        box((w + 0.32, d + 0.32, 0.3), (px, cy, z1 + 0.15), "PedraEntalhe", bevel=0.04)
        for sx in (-1, 1):
            cone_to((px + sx * (w / 2 + 0.1), cy - d / 2 - 0.1, z1 + 0.3), (px + sx * (w / 2 + 0.35), cy - d / 2 - 0.5, z1 + 0.95), 0.1, "Ferro")
    for (z, w) in ((3.6, 0.5), (12.1, 0.45)):   # seteiras em brasa
        fy_ = -1.0 - (1.9 if z < 6 else 1.3)
        box((w, 0.1, w * 2.8), (px, fy_ - 0.03, z), "PedraEntalhe", bevel=0.03)
        box((w * 0.34, 0.1, w * 2.1), (px, fy_ - 0.07, z), "Brasa")
    cyl(1.2, 1.8, (px, -1.65, 14.4), "Basalto", verts=4, r2=0.15, rot=(0, 0, math.pi / 4))
    sphere(0.45, (px, -1.65, 15.9), "CristalSangue", sub=1, scale=(1, 1, 2.2))
    # estandarte rasgado com o olho
    bw, bl, z_top, yb_ = 1.5, 3.7, 10.15, -2.68
    cyl(0.06, bw + 0.5, (px, yb_, z_top + 0.05), "Ferro", rot=(0, math.pi / 2, 0), verts=6)
    for sx in (-1, 1):
        sphere(0.09, (px + sx * (bw / 2 + 0.25), yb_, z_top + 0.05), "Latao", sub=1)
    NC, NR = 5, 10
    vv, ff = [], []
    cut = [random.uniform(0.0, 0.7) for _ in range(NC + 1)]
    for j in range(NR + 1):
        for i in range(NC + 1):
            u = i / NC; v = j / NR
            z = z_top - v * (bl - (cut[i] if j == NR else 0.0)) - (0.35 * (1 - abs(u - 0.5) * 2) if j == NR else 0.0)
            vv.append((px - bw / 2 + u * bw, yb_ - 0.03 - 0.09 * v * v * math.sin(u * 5 + v * 4), z))
    for j in range(NR):
        for i in range(NC):
            a = j * (NC + 1) + i
            ff.append([a, a + 1, a + NC + 2, a + NC + 1])
    me = bpy.data.meshes.new("estandarte"); me.from_pydata(vv, [], ff); me.update()
    ob = bpy.data.objects.new("estandarte", me); bpy.context.collection.objects.link(ob)
    sm = ob.modifiers.new("esp", "SOLIDIFY"); sm.thickness = 0.03
    _finish(ob, "Estandarte", None)
    n0 = len(CUR); sigil(0.38, plate="Latao"); place(n0, Matrix.Translation((px, yb_ - 0.08, z_top - 1.1)))
    # braseiro em tripé
    bx, by = px, -4.7
    lathe([(0.35, 1.05), (0.62, 1.2), (0.75, 1.42), (0.7, 1.48), (0.45, 1.3)], "Ferro", n=8, c=(bx, by))
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.3
        tube([(bx + math.cos(a) * 0.45, by + math.sin(a) * 0.45, 1.15), (bx + math.cos(a) * 0.75, by + math.sin(a) * 0.75, 0.0)], 0.05, "Ferro", verts=5)
    for k in range(5):
        sphere(random.uniform(0.14, 0.22), (bx + random.uniform(-0.3, 0.3), by + random.uniform(-0.3, 0.3), 1.38), "Brasa", sub=1, scale=(1, 1, 0.6))
    socket("Fogo", (bx, by, 1.5))

# ---- ameias no topo (algumas quebradas) com espetos e crânios
x = -WALLW / 2 + 0.55
while x < WALLW / 2 - 0.4:
    if not (PX - 1.5 < abs(x) < PX + 1.5):
        hh = 1.1 if random.random() > 0.3 else random.uniform(0.4, 0.75)
        box((0.95, 1.1, hh), (x, FY + 0.6, WALLH + hh / 2), random.choice(["BasaltoMedio", "BasaltoClaro"]), bevel=0.04)
        if random.random() < 0.35:
            cone_to((x, FY + 0.6, WALLH + hh), (x, FY + 0.6, WALLH + hh + 1.2), 0.06, "Ferro", verts=4)
            sphere(0.17, (x, FY + 0.6, WALLH + hh + 0.75), "Osso", sub=2, scale=(1, 1.1, 1))
    x += 1.5

# ================================================================= TÚNEL
for s in (-1, 1):   # revestimento das paredes do túnel
    z = 0.0; row = 0
    while z < ZS - 0.1:
        hh = 0.7; y = FY + (0.4 if row % 2 else 0.0)
        while y < YF - 0.1:
            L = min(random.uniform(0.8, 1.3), YF - 0.08 - y)
            if L > 0.25:
                box((0.12, L - 0.04, hh - 0.04), (s * (R - 0.04), y + L / 2, z + hh / 2), random.choice(["BasaltoMedio", "BasaltoClaro"]))
            y += L
        z += hh; row += 1
# arco de reforço que emoldura as folhas
vous(R - 0.15, R + 0.02, math.pi, 0, 11, 0.78, 0.36, ["BasaltoClaro", "PedraEntalhe"], bevel=0.02)
jamb(R - 0.15, R + 0.02, 0.78, 0.36, 0, ZS - 0.05, ["BasaltoClaro", "PedraEntalhe"], bevel=0.02)
for s in (-1, 1):   # mecanismo de abertura emperrado
    gear((s * (R - 0.18), -0.45, 2.4), 0.8, m="Ferrugem", rot=(math.pi / 2, 0, math.pi / 2), teeth=12, thick=0.18)
    gear((s * (R - 0.16), 0.0, 4.0), 0.42, m="Latao", rot=(math.pi / 2, 0, math.pi / 2), teeth=9, thick=0.14)
    box((0.09, 1.6, 0.09), (s * (R - 0.32), -0.45, 3.0), "Ferro", rot=(0.7, 0, 0))   # barra travando os dentes
    box((0.08, 0.06, 1.1), (s * (R - 0.12), -1.0, 1.2), "Ferrugem")
# piso de lajes (túnel + pátio) e círculo de runas onde se ergue a lanterna
y = -4.3
while y < YF - 0.05:
    x = -R - 0.4
    while x < R + 0.4:
        dy = min(0.74, YF - 0.06 - y)
        if y + 0.74 < FY or abs(x + 0.37) + 0.37 < R - 0.12:
            hh = random.uniform(0.04, 0.07)
            box((0.74, dy, hh), (x + 0.37, y + dy / 2, hh / 2), random.choice(["PedraEscura", "BasaltoClaro", "BasaltoMedio"]), rot=(0, 0, random.uniform(-0.03, 0.03)), bevel=0.02)
        x += 0.78
    y += 0.78
# Adro de lajes para a estrada chegar de frente ao portão.
rf = random.Random(7)
for k in range(1, 5):
    inicio, fim = ((0, 10), (0, 10), (1, 9), (2, 8))[k - 1]
    y = -4.3 - 0.78 * k
    for i in range(inicio, fim):
        if k >= 3 and i in (inicio, fim - 1) and rf.random() < 0.4:
            continue
        hh = rf.uniform(0.03, 0.05) if k >= 3 else rf.uniform(0.04, 0.07)
        rot = (rf.uniform(-0.04, 0.04), rf.uniform(-0.04, 0.04), rf.uniform(-0.03, 0.03)) if k >= 3 else (0, 0, rf.uniform(-0.03, 0.03))
        matriz = Euler(rot).to_matrix()
        fundo = hh / 2 - (0.37 * abs(matriz[2][0]) + 0.37 * abs(matriz[2][1]) + hh / 2 * abs(matriz[2][2]))
        z = hh / 2 + max(0, -0.01 - fundo)
        box((0.74, 0.74, hh), (-R - 0.4 + 0.78 * i + 0.37, y + 0.37, z), rf.choice(["PedraEscura", "BasaltoClaro", "BasaltoMedio"]), rot=rot, bevel=0.02)
CIRC = (0, -0.35)
for (rr, w) in ((1.3, 0.07), (1.08, 0.04)):
    for k in range(28):
        a0 = k * 2 * math.pi / 28; a1 = a0 + 2 * math.pi / 28
        p_ = (CIRC[0] + math.cos(a0) * rr, CIRC[1] + math.sin(a0) * rr); q_ = (CIRC[0] + math.cos(a1) * rr, CIRC[1] + math.sin(a1) * rr)
        box((math.hypot(q_[0] - p_[0], q_[1] - p_[1]), w, 0.012), ((p_[0] + q_[0]) / 2, (p_[1] + q_[1]) / 2, 0.08), "RunaEter", rot=(0, 0, math.atan2(q_[1] - p_[1], q_[0] - p_[0])))
for k in range(8):
    a = k * math.pi / 4 + math.pi / 8
    box((0.05, 0.2, 0.012), (CIRC[0] + math.cos(a) * 1.19, CIRC[1] + math.sin(a) * 1.19, 0.08), "RunaEter", rot=(0, 0, a + math.pi / 2))
# marcas de arrasto das folhas no chão da arena (o portão emperra e raspa)
for s in (-1, 1):
    hx = s * RL
    for r_ in (1.6, 2.35, 2.95):
        for i in range(10):
            a0 = i * (math.pi / 2) / 10; a1 = (i + 1) * (math.pi / 2) / 10
            p_ = (hx - s * math.cos(a0) * r_, YH + math.sin(a0) * r_); q_ = (hx - s * math.cos(a1) * r_, YH + math.sin(a1) * r_)
            if random.random() < 0.85:
                box((math.hypot(q_[0] - p_[0], q_[1] - p_[1]), 0.05, 0.012), ((p_[0] + q_[0]) / 2, (p_[1] + q_[1]) / 2, 0.012), "Escuro", rot=(0, 0, math.atan2(q_[1] - p_[1], q_[0] - p_[0])))
veg("Vines_05", (-(A3 + 0.2), FY - 0.1, WALLH), 0, 1.2, anchor="top")
veg("Vines_04", (A3 + 0.6, FY - 0.1, WALLH - 0.2), 0, 1.0, anchor="top")
socket("Selo", (0, YF - 0.3, ZLOCK))
socket("Empurrar", (0, 0.4, 0.0))   # onde o jogador fica para empurrar (olhando para +Y no Blender)
socket("Lanterna", (CIRC[0], CIRC[1], 0.0))
gate = finish_model("Arena_Portao_Grande", sub="Marcos")
cleanup_cutters()
for o in LEAVES + [CHAINS]:
    o.parent = gate

# ---------------------------------------------------------------- exportar
bpy.ops.object.select_all(action="DESELECT")
gate.select_set(True)
for c in gate.children_recursive: c.select_set(True)
bpy.context.view_layer.objects.active = gate
path = os.path.join(OUT, "Marcos", gate.name + ".fbx")
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                         axis_forward="-Z", axis_up="Y", bake_space_transform=True, object_types={"MESH", "EMPTY"},
                         use_custom_props=True, mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False)
for x in [gate] + list(gate.children_recursive):
    if x.type == "MESH": print("TRIS", x.name, sum(len(p.vertices) - 2 for p in x.data.polygons))
print("FBX", path)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Fonte~", "Portao_Grande.blend"))

# ---------------------------------------------------------------- prévias (não exportadas)
RD = sys.argv[sys.argv.index("--") + 3]
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.01)); gm = mat("Chao", (0.3, 0.38, 0.22)); bpy.context.active_object.data.materials.append(gm)
cyl(0.25, 1.8, (0.7, 0.2, 0.9), "Escuro", verts=10)    # pessoa de 1,8 m para escala
def light(kind, loc, energy, color, rot=None, size=1.0):
    o = bpy.data.objects.new(kind, bpy.data.lights.new(kind, kind)); scene.collection.objects.link(o)
    o.location = loc; o.data.energy = energy; o.data.color = color
    if rot: o.rotation_euler = rot
    if kind == "AREA": o.data.size = size
    return o
light("SUN", (0, 0, 20), 2.2, (1.0, 0.95, 0.88), rot=(math.radians(55), 0, math.radians(200)))
light("SUN", (0, 0, 20), 0.6, (0.5, 0.6, 1.0), rot=(math.radians(60), 0, math.radians(20)))
light("POINT", (0, -1.2, 3.3), 90, (0.35, 0.6, 1.0))
w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
next(n_ for n_ in w.node_tree.nodes if n_.type == "BACKGROUND").inputs[0].default_value = (0.22, 0.26, 0.38, 1)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam); scene.camera = cam
try: scene.render.engine = "BLENDER_EEVEE"
except TypeError: pass
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1400, 900
def shot(name, loc, look, lens=24):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(RD, name); bpy.ops.render.render(write_still=True)
shot("portao_frente.png", (6, -24, 3.5), (0, 0, 7.0), 24)
shot("portao_34.png", (-13, -17, 2.5), (0, 0, 6.5), 26)
shot("portao_portas.png", (2.2, -6.5, 1.7), (0, 0.6, 3.6), 22)
CHAINS.hide_render = True
for lf, s in zip(LEAVES, (-1, 1)):
    lf.rotation_euler = (0, 0, -s * math.radians(75))
bpy.context.view_layer.update()
shot("portao_aberto_dentro.png", (7, 15, 4), (0, 0, 4.5), 24)
print("OK")
