import bpy, bmesh, math, random, os, sys, hashlib
import numpy as np
from contextlib import contextmanager
from mathutils import Vector, Matrix, Euler

random.seed(7)
OUT = sys.argv[sys.argv.index("--") + 1]
BLEND_DIR = os.path.join(OUT, "Fonte~")
os.makedirs(BLEND_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- materiais
MATS = {}
def mat(name, color, rough=0.8, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new("M_Vil_" + name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*color, 1)
    MATS[name] = m
    return m

mat("Pedra", (0.62, 0.56, 0.46))
mat("PedraEscura", (0.42, 0.40, 0.37))
mat("Reboco", (0.86, 0.78, 0.60))
mat("Madeira", (0.30, 0.18, 0.09))
mat("MadeiraClara", (0.55, 0.35, 0.17))
mat("Telhado", (0.20, 0.30, 0.46), rough=0.6)
mat("Musgo", (0.33, 0.52, 0.17))
mat("Janela", (1.0, 0.72, 0.25), emit=(1.0, 0.65, 0.2), strength=1.2)
mat("Vidro", (0.95, 0.90, 0.78))  # M_Vil_Vidro: transparência configurada na Unity.
mat("Porta", (0.12, 0.48, 0.48), rough=0.6)
mat("PortaEscura", (0.09, 0.38, 0.39), rough=0.65)
mat("Latao", (0.85, 0.60, 0.25), rough=0.3, metal=1.0)
mat("Cobre", (0.78, 0.42, 0.22), rough=0.35, metal=1.0)
mat("Cristal", (0.35, 0.75, 1.0), rough=0.1, emit=(0.3, 0.7, 1.0), strength=1.5)
mat("Domo", (0.10, 0.45, 0.42), rough=0.25, metal=0.4)
mat("Lona", (0.92, 0.87, 0.74))
mat("Folha", (0.28, 0.55, 0.18))
mat("Folha2", (0.48, 0.70, 0.22))
mat("HeraFolhas", (0.30, 0.58, 0.24))  # na Unity é remapeado para Materiais/M_Vil_HeraFolhas.mat (Anime Foliage)
mat("Flores", (0.9, 0.8, 0.95))  # Flor_Atlas colorido; na Unity o material usa tint branco
mat("Tronco", (0.33, 0.22, 0.13))
mat("FlorAzul", (0.30, 0.45, 0.95), emit=(0.2, 0.3, 0.8), strength=0.3)
mat("FlorRosa", (0.95, 0.45, 0.65))
mat("FlorLilas", (0.60, 0.45, 0.90))
mat("Agua", (0.30, 0.65, 0.90), rough=0.05, emit=(0.2, 0.5, 0.8), strength=0.4)
mat("AguaTanque", (0.30, 0.65, 0.90), rough=0.05, emit=(0.2, 0.5, 0.8), strength=0.4)
mat("PedraTanque", (0.59, 0.60, 0.58))
mat("Ferro", (0.18, 0.18, 0.20), rough=0.5, metal=0.8)
mat("Corda", (0.70, 0.58, 0.38))
mat("Rejunte", (0.33, 0.29, 0.24), rough=0.95)
mat("RebocoSujo", (0.60, 0.55, 0.45))
mat("MadeiraQueimada", (0.13, 0.10, 0.08), rough=0.95)
mat("JanelaApagada", (0.07, 0.08, 0.09), rough=0.3)
mat("CristalRachado", (0.25, 0.45, 0.55), rough=0.2, emit=(0.2, 0.5, 0.7), strength=0.25)
mat("Terra", (0.45, 0.36, 0.25), rough=1.0)
mat("TerraVaso", (0.20, 0.14, 0.09), rough=1.0)
mat("MadeiraVaso", (0.55, 0.36, 0.19))
mat("FolhasVaso", (0.24, 0.56, 0.12))
mat("Escuro", (0.04, 0.04, 0.04), rough=1.0)
mat("Cortina", (0.62, 0.12, 0.18))
mat("CortinaAzul", (0.18, 0.28, 0.66))
mat("CortinaVerde", (0.10, 0.46, 0.32))

# Texturas do vaso no Blender; o remap dos materiais Unity é feito no Editor.
_vaso_tex_dir = OUT.replace("\\", "/").split("/Assets/")[0] + "/Assets/Art/Models/Vilarejo/Materiais/"
for _key, _filename in (("MadeiraVaso", "Vaso_Madeira.png"), ("TerraVaso", "Vaso_Terra.png"),
                        ("PedraTanque", "Pedra_Tanque.png"),
                        ("FolhasVaso", "Folha_Vaso.png"), ("Cortina", "Cortina_Tecido.png"),
                        ("CortinaAzul", "Cortina_Tecido.png"), ("CortinaVerde", "Cortina_Tecido.png")):
    _m = MATS[_key]
    _nodes, _links = _m.node_tree.nodes, _m.node_tree.links
    _b = next(n for n in _nodes if n.type == "BSDF_PRINCIPLED")
    _tex = _nodes.new("ShaderNodeTexImage")
    _tex.image = bpy.data.images.load(_vaso_tex_dir + _filename, check_existing=True)
    _tex.interpolation = "Closest"
    if _key in ("MadeiraVaso", "TerraVaso", "PedraTanque"):
        _links.new(_tex.outputs["Color"], _b.inputs["Base Color"])
    else:
        _mix = _nodes.new("ShaderNodeMixRGB")
        _mix.blend_type = "MULTIPLY"; _mix.inputs[0].default_value = 1
        _mix.inputs[2].default_value = _m.diffuse_color
        _links.new(_tex.outputs["Color"], _mix.inputs[1])
        _links.new(_mix.outputs[0], _b.inputs["Base Color"])
    if _key == "FolhasVaso":
        _clip = _nodes.new("ShaderNodeMath"); _clip.operation = "GREATER_THAN"; _clip.inputs[1].default_value = .5
        _links.new(_tex.outputs["Alpha"], _clip.inputs[0]); _links.new(_clip.outputs[0], _b.inputs["Alpha"])
        _m.surface_render_method = "DITHERED"
        _m.use_backface_culling = False

RUIN = False
SWAP = {"Reboco": "RebocoSujo", "Janela": "JanelaApagada", "Cristal": "CristalRachado", "Rejunte": "Terra"}
CUTTERS = []
HOUSE_FP = []
VEG = []
HERA = []  # cartões de folha da hera (viram o filho SM_<modelo>_Hera)
FLORES = []  # cartões de flor (viram o filho SM_<modelo>_Flores)
FOLHAS_VASO = []  # atlas próprio; filho SM_<modelo>_FolhasVaso, sem misturar com a hera
OPEN = []  # caixas (mundo) de janelas, portas, lampiões e floreiras do modelo atual
SYN = OUT.replace("\\", "/").split("/Assets/")[0] + "/Assets/Synty/PolygonGeneric/"

SOCK = []  # pontos de encaixe (empties) do modelo atual
FACE_ROT = {"F": 0.0, "R": 90.0, "B": 180.0, "L": -90.0}
def socket(kind, loc, rotz_deg=0.0, scale=(1, 1, 1), asset=""):
    """Empty exportado no FBX: posição/rotação/escala de um asset do projeto (local -Y = para fora da parede)."""
    o = bpy.data.objects.new("Socket_%s_%02d" % (kind, len([x for x in SOCK if x["kind"] == kind]) + 1), None)
    o.empty_display_type = "ARROWS"; o.empty_display_size = 0.4
    o.location = loc; o.rotation_euler = (0, 0, math.radians(rotz_deg)); o.scale = scale
    o["kind"] = kind; o["asset"] = asset
    bpy.context.collection.objects.link(o)
    SOCK.append(o)
    return o

# ---------------------------------------------------------------- helpers
CUR = []  # objetos do modelo atual

def _finish(o, m, rot):
    if rot:
        o.rotation_euler = Euler(rot)
    if m:
        if RUIN:
            m = SWAP.get(m, m)
            if m == "Madeira" and random.random() < 0.35:
                m = "MadeiraQueimada"
        o.data.materials.append(MATS[m])
    CUR.append(o)
    return o

def box(size, loc, m, rot=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.data.transform(Matrix.Diagonal((*size, 1)))
    if bevel > 0:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 1
    return _finish(o, m, rot)

def cyl(r, depth, loc, m, rot=None, verts=12, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=verts)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, location=loc, vertices=verts)
    return _finish(bpy.context.active_object, m, rot)


def uv_box(obj, tile_m):
    """Projeção em metros pela normal LOCAL; não depende do transform do objeto."""
    me = obj.data
    me["uv_ok"] = 1  # UV própria: preservar atlas/escala já escolhidos.
    uv = me.uv_layers.active or me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        dominant = max(range(3), key=lambda axis: abs(poly.normal[axis]))
        axes = ((1, 2), (0, 2), (0, 1))[dominant]
        for li in poly.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (p[axes[0]] / tile_m, p[axes[1]] / tile_m)
    return obj

UV_METERS = frozenset("Reboco RebocoSujo Madeira MadeiraClara MadeiraQueimada Porta PortaEscura Tronco Pedra PedraEscura Telhado Rejunte Terra Musgo Lona Folha Folha2 Latao Cobre Ferro".split())
UV_GRAIN = frozenset("Madeira MadeiraClara MadeiraQueimada Porta PortaEscura Tronco".split())


def uv_meters(obj, model, index):
    """UV por face antes dos modificadores; RNG privado, sem alterar a geometria."""
    if obj.type != "MESH" or obj.data.get("uv_ok"):
        return
    me = obj.data
    keys = [m.name.removeprefix("M_Vil_") if m else "" for m in me.materials]
    if not any(key in UV_METERS for key in keys) or not me.vertices:
        return
    uv = me.uv_layers.active or me.uv_layers.new(name="UVMap")
    rng = random.Random("%s:%s" % (model, index))
    offset = (rng.uniform(0, 8), rng.uniform(0, 8))
    scale = obj.scale
    length = [(max(v.co[a] for v in me.vertices) - min(v.co[a] for v in me.vertices)) * abs(scale[a]) for a in range(3)]
    grain = max(range(3), key=lambda a: length[a])
    world = obj.matrix_world
    normals = world.to_3x3().inverted_safe().transposed()
    world_points = None
    for poly in me.polygons:
        key = keys[poly.material_index] if poly.material_index < len(keys) else ""
        if key not in UV_METERS:
            continue
        normal = (normals @ poly.normal).normalized()
        if key == "Telhado" and abs(normal.z) < .95:
            if world_points is None:
                world_points = [world @ v.co for v in me.vertices]
            up = (Vector((0, 0, 1)) - normal * normal.z).normalized()
            right = up.cross(normal).normalized()
            eave = Vector(obj["uv_roof_eave"]) if "uv_roof_eave" in obj else min(world_points, key=lambda p: p.z)
            row_h = obj.get("uv_roof_row_h", .45)
            for li in poly.loop_indices:
                p = world_points[me.loops[li].vertex_index]
                uv.data[li].uv = (p.dot(right) / 1.8, (p - eave).dot(up) / (4 * row_h))
        else:
            dominant = max(range(3), key=lambda a: abs(poly.normal[a]))
            axes = list(((1, 2), (0, 2), (0, 1))[dominant])
            if key in UV_GRAIN and grain in axes and axes[1] != grain:
                axes.reverse()
            for li in poly.loop_indices:
                p = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = tuple(p[a] * scale[a] + offset[i] for i, a in enumerate(axes))


def sphere(r, loc, m, sub=1, scale=(1, 1, 1), jitter=0.0):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=sub, location=loc)
    o = bpy.context.active_object
    if jitter:
        for v in o.data.vertices:
            v.co += Vector([random.uniform(-jitter, jitter) for _ in range(3)])
    o.data.transform(Matrix.Diagonal((*scale, 1)))
    return _finish(o, m, None)

def torus(R, r, loc, m, rot=None, seg=16):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc,
                                     major_segments=seg, minor_segments=6)
    return _finish(bpy.context.active_object, m, rot)

def mesh_obj(name, verts, faces, m):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return _finish(o, m, None)

def prism(profile, y0, y1, m):
    """Extruda um perfil 2D (x,z) no eixo Y."""
    n = len(profile)
    v = [(x, y0, z) for x, z in profile] + [(x, y1, z) for x, z in profile]
    f = [list(range(n))[::-1], list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        f.append([i, j, n + j, n + i])
    return mesh_obj("prism", v, f, m)

# ---- telhado de duas águas (cumeeira no eixo Y)
def gable_roof(w, d, z0, h, oh=0.35, t=0.18, cx=0, cy=0, moss=True):
    a = math.atan2(h, w / 2)
    run = w / 2 + oh
    rise = run * math.tan(a)
    L = run / math.cos(a)
    rows = int(L / 0.45)
    for s in (1, -1):
        # Origem extrapolada do relevo no beiral: compensa a espessura para
        # que os centros das ripas existentes caiam exatamente em V = n/4.
        eave = (cx + s * run, cy, z0 + h - rise + t / math.cos(a) + 0.01)
        roof = box((L, d + 2 * oh, t),
            (cx + s * run / 2, cy, z0 + h - rise / 2 + t / 2 / math.cos(a)),
            "Telhado", rot=(0, s * a, 0))
        roof["uv_roof_row_h"] = L / rows
        roof["uv_roof_eave"] = eave
        if RUIN:
            nb = int((d + 2 * oh) / 0.6)
            for i in range(nb + 1):
                yy = cy - (d / 2 + oh) + i * (d + 2 * oh) / nb
                if random.random() < 0.2: continue
                frac = random.choice([1, 1, 1, 0.6, 0.4])
                k = frac / 2
                o = box((L * frac, 0.12, 0.16), (cx + s * run * k, yy, z0 + h - rise * k - 0.12), "MadeiraQueimada", rot=(0, s * a, 0))
                o["nocut"] = 1
        # fileiras de telhas (relevo)
        for i in range(1, rows):
            k = i / rows
            rib = box((0.06, d + 2 * oh, 0.05),
                (cx + s * run * k, cy, z0 + h - rise * k + t / math.cos(a) + 0.01),
                "Telhado", rot=(0, s * a, 0))
            rib["uv_roof_row_h"] = L / rows
            rib["uv_roof_eave"] = eave
        if moss:
            for _ in range(3):
                k = random.uniform(0.2, 0.8)
                sphere(random.uniform(0.25, 0.45),
                       (cx + s * run * k, cy + random.uniform(-d / 2, d / 2) * 0.8,
                        z0 + h - rise * k + t), "Musgo", sub=1, scale=(1, 1.4, 0.25), jitter=0.05)
    cyl(0.12, d + 2 * oh + 0.1, (cx, cy, z0 + h + 0.12), "Madeira", rot=(math.pi / 2, 0, 0), verts=8)

# ---- empena triangular
def gable_wall(w, z0, h, y0, y1, cx=0, m="Reboco"):
    prism([(cx - w / 2, z0), (cx + w / 2, z0), (cx, z0 + h)], y0, y1, m)

# ---- janela numa face (face: 'F' frente -Y, 'B', 'R' +X, 'L' -X)
def face_pt(face, hw, hd, u, z, e, cx=0, cy=0):
    if face == "F": return (cx + u, cy - hd - e, z)
    if face == "B": return (cx - u, cy + hd + e, z)
    if face == "R": return (cx + hw + e, cy + u, z)
    return (cx - hw - e, cy - u, z)

def face_size(face, along, thick, height):
    return (along, thick, height) if face in "FB" else (thick, along, height)

def _open(face, hw, hd, u, half, z0, z1, cx=0, cy=0):
    """Registra a caixa (mundo) de uma abertura para a hera desviar. Não sorteia nada."""
    pts = [Vector(face_pt(face, hw, hd, u + s * half, z, e, cx, cy)) for s in (-1, 1) for z in (z0, z1) for e in (-0.1, 0.7)]
    OPEN.append((Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])))

def window(face, hw, hd, u, z, w=0.8, h=1.1, arched=True, flowers=False, cx=0, cy=0, curtains=True):
    _open(face, hw, hd, u, w / 2 + 0.25, z - h / 2 - 0.3, z + h / 2 + (w / 2 if arched else 0) + 0.23, cx, cy)
    normal = Vector(face_pt(face, hw, hd, 0, 0, 1)) - Vector(face_pt(face, hw, hd, 0, 0, 0))

    def raw_mesh(name, verts, faces, material):
        # Winding explícito: superfícies abertas não passam pelo recalc do mesh_obj.
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return _finish(o, material, None)

    def surface(name, verts, faces, material):
        outward = []
        for f in faces:
            a, b, c = (Vector(verts[i]) for i in f[:3])
            outward.append(f if (b-a).cross(c-a).dot(normal) > 0 else tuple(reversed(f)))
        return raw_mesh(name, verts, outward, material)

    def slab(name, profile, back, front, material):
        # Perfil anti-horário em (u,z): frente +normal, fundo -normal;
        # paredes laterais fecham o volume com suas próprias normais externas.
        n = len(profile)
        verts = [face_pt(face, hw, hd, x, zz, e, cx, cy)
                 for e in (back, front) for x, zz in profile]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
        return raw_mesh(name, verts, faces, material)

    rot_cyl = (math.pi / 2, 0, 0) if face in "FB" else (math.pi / 2, 0, math.pi / 2)
    box(face_size(face, w + 0.22, 0.12, h + 0.22), face_pt(face, hw, hd, u, z, 0.02, cx, cy), "Madeira")
    box(face_size(face, w, 0.1, h), face_pt(face, hw, hd, u, z, 0.06, cx, cy), "Janela")
    if arched:
        cyl(w / 2 + 0.11, 0.11, face_pt(face, hw, hd, u, z + h / 2, 0.015, cx, cy), "Madeira", rot=rot_cyl, verts=12)
        cyl(w / 2, 0.09, face_pt(face, hw, hd, u, z + h / 2, 0.055, cx, cy), "Janela", rot=rot_cyl, verts=12)
    # caixilhos
    # These two original Madeira calls keep the ruined-wood global draws in order.
    box(face_size(face, 0.045, 0.03, h + (w / 2 if arched else 0)), face_pt(face, hw, hd, u, z + (w / 4 if arched else 0), 0.175, cx, cy), "Madeira")
    bar = box(face_size(face, w, 0.03, 0.045), face_pt(face, hw, hd, u, z - h / 6, 0.175, cx, cy), "Madeira")
    # Reuse its already chosen material; extra ruin details must not draw globally.
    wood = "MadeiraQueimada" if RUIN else "Madeira"
    extra = box(face_size(face, w, 0.03, 0.045), face_pt(face, hw, hd, u, z + h / 6, 0.175, cx, cy), wood)
    extra.data.materials[0] = bar.data.materials[0]
    if arched:
        for s in (-1, 1):
            p = Vector(face_pt(face, hw, hd, u, z + h / 2, 0.175, cx, cy))
            q = Vector(face_pt(face, hw, hd, u + s * w / 2 / math.sqrt(2), z + h / 2 + w / 2 / math.sqrt(2), 0.175, cx, cy))
            o = box((0.04, 0.03, (q - p).length), (p + q) / 2, wood)
            # Align the long axis in the face plane; depth follows the face normal.
            o.rotation_euler = (Matrix.Rotation(math.radians(FACE_ROT[face]), 3, "Z") @ Matrix.Rotation(s * math.pi / 4, 3, "Y")).to_euler()
            o.data.materials[0] = bar.data.materials[0]
        for i in range(7):
            a = math.pi - (i + 0.5) * math.pi / 7
            key = i == 3
            o = box((0.21 if key else 0.16, 0.16 if key else 0.14, (w / 2 + 0.2) * math.pi / 7 - 0.015),
                    face_pt(face, hw, hd, u + math.cos(a) * (w / 2 + 0.2), z + h / 2 + math.sin(a) * (w / 2 + 0.2), 0.035, cx, cy),
                    "Pedra" if i % 2 == 0 else "PedraEscura", bevel=0.015)
            o.rotation_euler = (Matrix.Rotation(math.radians(FACE_ROT[face]), 3, "Z") @ Matrix.Rotation(-a, 3, "Y")).to_euler()
    else:
        box(face_size(face, w + 0.30, 0.14, 0.12), face_pt(face, hw, hd, u, z + h / 2 + 0.17, 0.03, cx, cy), "Pedra", bevel=0.015)
    # peitoril
    box(face_size(face, w + 0.35, 0.25, 0.08), face_pt(face, hw, hd, u, z - h / 2 - 0.12, 0.1, cx, cy), "Pedra")
    for s in (-1, 1):
        box(face_size(face, 0.10, 0.14, 0.12), face_pt(face, hw, hd, u + s * (w / 2 + 0.07), z - h / 2 - 0.22, 0.08, cx, cy), "Pedra", bevel=0.015)
    if curtains and not RUIN:
        fabric = random.Random("curtains:%s:%s:%s:%s" % (cx, cy, hw, hd)).choice(["Cortina", "CortinaAzul", "CortinaVerde"])
        for s in (-1, 1):
            edge = u + s * (w / 2 - 0.015)
            waist = z - h * 0.1
            verts, faces = [], []
            # 7 colunas x 6 linhas; linha 3 corresponde exatamente ao laço (60%).
            for row in range(6):
                t = row / 5
                width = w * (0.10 + (0.22 * ((.6-t)/.6)**1.3 if t <= .6 else .14*((t-.6)/.4)**.8))
                for col in range(7):
                    f = col / 6
                    wave = math.cos(f * math.tau * 3)
                    zz = z + h/2 - t*h + (0.008 * wave if row == 5 else 0)
                    e = .131 + .016 * wave * (.6 + .4*abs(t-.6)/.6)
                    verts.append(face_pt(face, hw, hd, edge-s*width*f, zz, e, cx, cy))
            for row in range(5):
                for col in range(6):
                    a = row*7+col
                    faces.append((a, a+1, a+8, a+7))
            panel = surface("curtain_pleated", verts, faces, fabric)
            uv = panel.data.uv_layers.new(name="UVMap")
            panel.data["uv_ok"] = 1
            for lp in panel.data.loops:
                i = lp.vertex_index
                uv.data[lp.index].uv = ((i%7)/6, 1-(i//7)/5)
            # Ruban cintré devant les plis; la barre brodée est peinte dans le tissu.
            box(face_size(face, w*.115, .018, .028), face_pt(face, hw, hd, edge-s*w*.05, waist, .145, cx, cy), "Latao", bevel=.006)
        rod_rot = (0, math.pi/2, math.radians(FACE_ROT[face]))
        cyl(.014, w-.07, face_pt(face, hw, hd, u, z+h/2+.025, .135, cx, cy), "Latao", rot=rod_rot, verts=8)
        for s in (-1, 1):
            sphere(.028, face_pt(face, hw, hd, u+s*(w/2-.035), z+h/2+.025, .135, cx, cy), "Latao", scale=face_size(face, 1, .7, 1))
        verts = []
        for i in range(25):
            f = i/24
            for zz in (z+h/2+.055, z+h/2-.055-.025*(1-math.cos(f*math.tau*4))):
                verts.append(face_pt(face, hw, hd, u+(f-.5)*w, zz, .15+.005*math.sin(f*math.tau*4), cx, cy))
        valance = surface("curtain_valance", verts, [(i*2,i*2+1,i*2+3,i*2+2) for i in range(24)], fabric)
        uv = valance.data.uv_layers.new(name="UVMap")
        valance.data["uv_ok"] = 1
        for lp in valance.data.loops:
            i = lp.vertex_index
            uv.data[lp.index].uv = ((i//2)/24, 0 if i%2 else .35)
    if not RUIN:
        slab("window_glass", [(u-w/2, z-h/2), (u+w/2, z-h/2),
                              (u+w/2, z+h/2), (u-w/2, z+h/2)], .162, .168, "Vidro")
        if arched:
            # Metade superior de um cilindro de 16 lados, sem invadir o retângulo.
            profile = [(u+math.cos(i*math.pi/8)*w/2, z+h/2+math.sin(i*math.pi/8)*w/2)
                       for i in range(9)]
            slab("window_glass_arch", profile, .162, .168, "Vidro")

    # Fechar o vão entre a moldura antiga (e=.08) e a frente (e=.19).
    # Reutilizar a madeira já sorteada evita novos draws globais nas ruínas.
    reveals = []
    for s in (-1, 1):
        reveals.append(box(face_size(face, .11, .11, h),
                           face_pt(face, hw, hd, u+s*(w/2+.055), z, .135, cx, cy), wood))
    reveals.append(box(face_size(face, w+.22, .11, .11),
                       face_pt(face, hw, hd, u, z-h/2-.055, .135, cx, cy), wood))
    if arched:
        for i in range(12):
            a, b = i*math.pi/12, (i+1)*math.pi/12
            profile = [(u+math.cos(t)*r, z+h/2+math.sin(t)*r)
                       for r, t in ((w/2, a), (w/2+.11, a), (w/2+.11, b), (w/2, b))]
            reveals.append(slab("window_reveal_arch", profile, .08, .19, wood))
    else:
        reveals.append(box(face_size(face, w+.22, .11, .11),
                           face_pt(face, hw, hd, u, z+h/2+.055, .135, cx, cy), wood))
    for o in reveals:
        o.data.materials[0] = bar.data.materials[0]
    box(face_size(face, 0.04, 0.03, 0.06), face_pt(face, hw, hd, u, z, 0.175, cx, cy), "Latao")
    if RUIN and random.random() < 0.4:
        for sg in (1, -1):
            o = box(face_size(face, w + 0.3, 0.05, 0.14), face_pt(face, hw, hd, u, z, 0.17, cx, cy), "MadeiraClara")
            o.rotation_euler = (0, sg * 0.6, 0) if face in "FB" else (sg * 0.6, 0, 0)
            o["nocut"] = 1
    if flowers:
        flower_box(face, hw, hd, u, z - h / 2 - 0.35, w + 0.4, cx, cy)

ATLAS = []
def _atlas():
    if not ATLAS:
        im = bpy.data.images.load(SYN + "Textures/Alts/Generic_01_A.png"); im.scale(512, 512)
        px = np.empty(512 * 512 * 4, np.float32); im.pixels.foreach_get(px)
        ATLAS.append(px.reshape(512, 512, 4)); bpy.data.images.remove(im)
    return ATLAS[0]

VCACHE = {}
def veg_src(asset, anchor):
    """Importa o modelo da Synty uma vez; classifica cada face pela cor do atlas (0 folha, 1 flor, 2 caule)."""
    key = (asset, anchor)
    if key in VCACHE: return VCACHE[key]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=SYN + "Models/SM_Gen_Env_%s.fbx" % asset)
    new = list(set(bpy.data.objects) - before)
    src = next(x for x in new if x.type == "MESH")
    bpy.context.view_layer.update()
    me = src.data.copy(); me.name = "SRC_" + asset
    me.transform(src.matrix_world)
    A = _atlas(); uv = me.uv_layers.active.data
    cls = []
    for p in me.polygons:
        u = sum(uv[i].uv.x for i in p.loop_indices) / p.loop_total
        v = sum(uv[i].uv.y for i in p.loop_indices) / p.loop_total
        r, g, b = A[min(511, max(0, int(v * 512))), min(511, max(0, int(u * 512))), :3]
        if g >= r * 0.95 and g > b * 1.1: cls.append(0)
        elif r >= g >= b and r - b < 0.25: cls.append(2)
        else: cls.append(1)
    co = [vv.co for vv in me.vertices]
    mn = Vector([min(c[i] for c in co) for i in range(3)]); mx = Vector([max(c[i] for c in co) for i in range(3)])
    z = mn.z if anchor == "base" else (mx.z if anchor == "top" else (mn.z + mx.z) / 2)
    me.transform(Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, z))))
    for x in new: bpy.data.objects.remove(x)
    VCACHE[key] = (me, cls)
    return VCACHE[key]

def veg(asset, loc, rotz=0.0, scale=(1, 1, 1), anchor="base", leaf=None, flower=None):
    me, cls = veg_src(asset, anchor)
    m2 = me.copy(); m2.materials.clear()
    for mm in (leaf or random.choice(["Folha", "Folha2", "Folha", "Musgo"]),
               flower or random.choice(["FlorAzul", "FlorRosa", "FlorLilas"]), "Tronco"):
        m2.materials.append(MATS[mm])
    m2.polygons.foreach_set("material_index", cls)
    o = bpy.data.objects.new("veg_" + asset, m2); bpy.context.collection.objects.link(o)
    if isinstance(scale, (int, float)): scale = (scale, scale, scale)
    o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rotz), 4, "Z") @ Matrix.Diagonal((*scale, 1))
    VEG.append(o)
    return o

def flower_box(face, hw, hd, u, z, w, cx=0, cy=0):
    _open(face, hw, hd, u, w / 2 + 0.1, z - 0.25, z + 0.6, cx, cy)
    # Burn exato da antiga seleção Synty, inclusive o material condicional de veg().
    random.choice(range(4))
    for _ in range(max(2, int(w / 0.3))):
        random.choice(range(2)); random.random(); random.random()
        if random.random() >= 0.7:
            random.choice(range(3))
    planter(face_pt(face, hw, hd, u, z, 0.2, cx, cy), w, 0.35, 0.28,
            FACE_ROT[face], wall=True)


def planter(center, w, depth, height, rotz=0.0, wall=False):
    """Tábuas, terra aparente e touceiras independentes; exclusivamente RNG local."""
    rng = random.Random("floreira-det03|" + "|".join("%.4f" % v for v in (*center, w, depth, height, rotz)))
    transform = Matrix.Translation(center) @ Matrix.Rotation(math.radians(rotz), 4, "Z")
    n0 = len(CUR)
    bottom = -height/2 + (0 if wall else .055)
    top = height/2
    body_h = top-bottom

    def plank(size, loc, angle=0, tilt=0):
        o = box(size, loc, "MadeiraVaso", bevel=.005)
        uv_box(o, .5)
        offset = Vector((rng.random(), rng.randrange(4)*.25+.125))
        for lp in o.data.uv_layers.active.data:
            lp.uv += offset
        o.rotation_euler = (0, tilt, angle)
        o["nocut"] = 1
        return o

    # Fundo recuado e quatro paredes feitas de três tábuas, não uma caixa maciça.
    plank((w-.04, depth-.04, .035), (0, 0, bottom+.0175))
    missing = rng.randrange(3) if RUIN else -1
    for row in range(3):
        t = (row+.5)/3
        zz = bottom+t*body_h
        flare = .015*t
        for side in (-1, 1):
            size = (w-.03+2*flare+rng.uniform(-.01,.01), .035, body_h/3-.006)
            if RUIN and side == -1 and row == missing:
                continue
            plank(size, (0, side*(depth/2-.0325+flare), zz), tilt=math.radians(rng.uniform(-1,1)))
        for side in (-1, 1):
            plank((depth-.065+2*flare+rng.uniform(-.01,.01), .035, body_h/3-.006),
                  (side*(w/2-.0325+flare), 0, zz), math.pi/2, math.radians(rng.uniform(-1,1)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            plank((.05,.05,body_h+.045), (sx*(w/2-.025), sy*(depth/2-.025), (bottom+top)/2+.012))
    for side in (-1,1):
        plank((w+.03,.055,.035), (0,side*(depth/2-.0125),top+.005))
        plank((depth-.08,.055,.035), (side*(w/2-.0125),0,top+.005),math.pi/2)
        if not wall:
            plank((.095,depth-.045,.065), (side*w*.31,0,-height/2+.0325))
    # Cinta e cantoneiras funcionais, com rebites grossos de seis lados.
    box((w-.07,.014,.028), (0,-depth/2-.007,bottom+body_h*.50), "Ferro", bevel=.003)
    for x in (-w*.35,0,w*.35):
        cyl(.012,.008,(x,-depth/2-.018,bottom+body_h*.50),"Latao",rot=(math.pi/2,0,0),verts=6)
    for s in (-1, 1):
        xx = s*(w/2-.035)
        box((.065,.019,body_h+.01),(xx,-depth/2-.016,(bottom+top)/2),"Latao",bevel=.004)
        box((.019,.085,body_h+.01),(s*(w/2+.009),-depth/2+.025,(bottom+top)/2),"Latao",bevel=.004)
        for zz in (bottom+.035,top-.03):
            cyl(.011,.009,(xx,-depth/2-.029,zz),"Ferro",rot=(math.pi/2,0,0),verts=6)
        if wall:
            p = Vector((s*w*.32,depth/2-.02,-height/2-.08))
            q = Vector((p.x,-depth/2+.02,-height/2-.025))
            o = box((.045,.045,(q-p).length),(p+q)/2,"Ferro")
            o.rotation_euler = (q-p).to_track_quat("Z","Y").to_euler()
            box((.055,depth-.04,.035),(p.x,0,-height/2-.02),"Ferro")

    # Grade 8 x 4 de células: montinhos suaves abaixo do aro, com terra entre touceiras.
    soil_z = top-.03
    phase = rng.uniform(0,math.tau)
    verts = []
    for j in range(5):
        for i in range(9):
            x,y = (i/8-.5)*(w-.10),(j/4-.5)*(depth-.10)
            mound = .02+.03*(.5+.5*math.sin(i*.9+phase)*math.cos(j*1.1+phase))
            verts.append((x,y,soil_z-.035+mound))
    soil = mesh_obj("vaso_terra_grade",verts,[(j*9+i,j*9+i+1,(j+1)*9+i+1,(j+1)*9+i) for j in range(4) for i in range(8)],"TerraVaso")
    uv_box(soil,.4)
    soil["nocut"] = 1

    buffers = {kind:([],[],[],[],[]) for kind in ("folhas","flores")}
    up = Vector((0,0,1))

    stem_verts, stem_faces = [], []

    def stem(p,q,r=.004):
        p,q = Vector(p),Vector(q)
        direction = q-p
        rotation = direction.to_track_quat("Z","Y")
        base = len(stem_verts)
        for point in (p,q):
            for i in range(6):
                angle = math.tau*i/6
                stem_verts.append(tuple(point + rotation @ Vector((r*math.cos(angle),r*math.sin(angle),0))))
        stem_faces.extend((base+i,base+(i+1)%6,base+(i+1)%6+6,base+i+6) for i in range(6))
        stem_faces.append(tuple(base+i for i in reversed(range(6))))
        stem_faces.append(tuple(base+i+6 for i in range(6)))

    def card(kind,p,size,quadrant,N,ao,origin,axis=None):
        verts,normals,colors,uvs,faces = buffers[kind]
        N = Vector(N).normalized()
        if axis is None:
            axis = N.cross(Vector((1,0,0)))
            if axis.length < .01:
                axis = N.cross(up)
            axis.normalize()
            axis = Matrix.Rotation(rng.uniform(-math.pi,math.pi),3,N) @ axis
        else:
            axis = (axis-N*axis.dot(N)).normalized()
        across = axis.cross(N).normalized()
        start = len(verts)
        ou,ov = (quadrant%2)*.5,(quadrant//2)*.5
        for x,y,uu,vv in ((-.5,-.5,0,0),(.5,-.5,1,0),(.5,.5,1,1),(-.5,.5,0,1)):
            v = p+(across*x+axis*y)*size
            verts.append(tuple(transform@v))
            local = v-origin
            normal = (local.normalized()*.55+up*.65).normalized()
            normals.append(tuple(transform.to_3x3()@normal))
            colors.append(ao**2.2)
            uvs.append((ou+uu*.5,ov+vv*.5))
        faces.append(tuple(range(start,start+4)))

    dominant = rng.choice((0,2,3))  # roxo, amarelo ou rosa forte, mais um grupo branco
    clumps = max(3,math.ceil(w/.25))
    for k in range(clumps):
        x = (k/(clumps-1)-.5)*(w-.18)
        y = rng.uniform(-1,1)*(depth-.18)*.22
        origin = Vector((x,y,soil_z))
        peak = rng.uniform(.18,.35)
        spread = min(.23,w/clumps*.63)
        count = 56 if not RUIN else 28
        for i in range(count):
            a = i*2.39996323+rng.uniform(-.25,.25)
            t = (i+.5)/count
            radius = spread*math.sqrt(1-t)*rng.uniform(.75,1.1)
            p = origin+Vector((math.cos(a)*radius,math.sin(a)*min(radius,depth*.36),peak*t))
            N = Vector((math.cos(a)*.55,math.sin(a)*.55,.55+t))
            size = rng.uniform(.14,.22)
            card("folhas",p,size,rng.randrange(3),N,.78+.22*t,origin)
        # Low flower groups, with half spilling over the front edge.
        groups = 2 if not RUIN else (1 if k % 2 == 0 else 0)
        for group in range(groups):
            color = 1 if k == clumps-1 else dominant
            front = (k + group) % 2 == 0
            gx = x + rng.uniform(-.045,.045)
            gy = -depth*.42 if front else y + rng.uniform(-.025,.025)
            flower_top = Vector((gx,gy,soil_z+peak+rng.uniform(.01,.05)))
            stem(origin,flower_top)
            count = rng.randint(4,8) if not RUIN else rng.randint(2,3)
            for i in range(count):
                a = i*math.tau/count
                p = flower_top+Vector((math.cos(a)*.045,math.sin(a)*.045-(.025 if front else 0),rng.uniform(-.015,.015)))
                stem(flower_top-Vector((0,0,.025)),p,.0025)
                card("flores",p,rng.uniform(.12,.16),color,Vector((math.cos(a)*.35,math.sin(a)*.35,1)),1,origin)

    # Pendentes ficam rentes à frente da caixa, sem invadir a hera aderida.
    # Na solta, o comprimento é limitado pelo chão para não enterrar folhas.
    for side in ((-1,) if wall else (-1,1)):
        branches = max(1,round(w*rng.uniform(5,9)))
        for b in range(branches):
            x0 = -w*.41+w*.82*(b+.5)/branches
            length = rng.uniform(.2,.6)
            length = min(length,center[2]+soil_z-.055) if not wall else length
            phase = rng.uniform(0,math.tau)
            steps = max(2,math.ceil(length/.15))
            for j in range(steps):
                f = (j+.5)/steps
                p = Vector((x0+.025*math.sin(phase+f*4),side*(depth/2+.045+.025*f),soil_z-f*length))
                if not RUIN or (b+j)%2 == 0:
                    card("folhas",p,.19,3,Vector((0,side,.1)),.95,Vector((x0,0,soil_z)),Vector((.1,0,-1)))
                if j == steps-1 and b%3 == 0 and not RUIN:
                    for i in range(3):
                        q = p+Vector(((i-1)*.035,side*.025,.02*math.sin(i*2)))
                        card("flores",q,.075,dominant,Vector((0,side,.55)),1,Vector((x0,0,soil_z)))

    if stem_faces:
        me = bpy.data.meshes.new("floreira_hastes")
        me.from_pydata(stem_verts,[],stem_faces)
        me.materials.append(MATS["FolhasVaso"])
        uv = me.uv_layers.new(name="UVMap")
        me["uv_ok"] = 1
        col = me.color_attributes.new(name="LumpOcclusion",type="FLOAT_COLOR",domain="CORNER")
        me.color_attributes.active_color = col
        for lp in me.loops:
            uv.data[lp.index].uv = (.25,.28)
            col.data[lp.index].color = (1,1,1,1)
        me.update()
        obj = bpy.data.objects.new(me.name,me)
        bpy.context.collection.objects.link(obj)
        obj["nocut"] = 1
        FOLHAS_VASO.append(obj)

    bpy.context.view_layer.update()
    for o in CUR[n0:]:
        o.matrix_world = transform@o.matrix_world
    # As hastes desta chamada ainda estão no espaço local.
    for o in FOLHAS_VASO:
        if not o.get("vaso_world"):
            o.matrix_world = transform@o.matrix_world
            o["vaso_world"] = 1

    for kind,material,dest in (("folhas","FolhasVaso",FOLHAS_VASO),("flores","Flores",FLORES)):
        verts,normals,colors,uvs,faces = buffers[kind]
        if not faces:
            continue
        me = bpy.data.meshes.new("floreira_"+kind)
        me.from_pydata(verts,[],faces)
        me.materials.append(MATS[material])
        uv = me.uv_layers.new(name="UVMap")
        me["uv_ok"] = 1
        col = me.color_attributes.new(name="LumpOcclusion",type="FLOAT_COLOR",domain="CORNER")
        me.color_attributes.active_color = col
        for p in me.polygons:
            p.use_smooth = True
        for lp in me.loops:
            uv.data[lp.index].uv = uvs[lp.vertex_index]
            ao = colors[lp.vertex_index]
            col.data[lp.index].color = (ao,ao,ao,1)
        me.normals_split_custom_set([normals[lp.vertex_index] for lp in me.loops])
        me.update()
        obj = bpy.data.objects.new(me.name,me)
        bpy.context.collection.objects.link(obj)
        obj["vaso_world"] = 1
        dest.append(obj)


def ivy(face, hw, hd, u, z0, z1, cx=0, cy=0):
    """Hera trepadeira: ramos sobem pela parede e cada folha (cartão com o atlas Hera_Folha) nasce presa a eles; desvia das aberturas."""
    # O resto do vilarejo deve receber exatamente o sorteio do gerador original.
    z = z0
    while z < z1:
        random.random(); random.random(); random.random(); random.random()
        random.choice("abcd"); random.choice("abc")
        z += 0.3
    rng = random.Random("hera|%s|%.2f|%.2f|%.2f|%.2f|%.2f" % (face, u, z0, z1, cx, cy))

    base = Vector(face_pt(face, hw, hd, 0, 0, 0, cx, cy))
    n = Vector({"F": (0, -1, 0), "B": (0, 1, 0), "R": (1, 0, 0), "L": (-1, 0, 0)}[face])
    t = Vector({"F": (1, 0, 0), "B": (-1, 0, 0), "R": (0, 1, 0), "L": (0, -1, 0)}[face])
    up = Vector((0, 0, 1))
    span = hw if face in "FB" else hd
    bh = next((fp[4] for fp in HOUSE_FP
               if all(abs(a - b) < 1e-6 for a, b in zip(fp[:4], (cx, cy, hw, hd)))), 0)
    # Aberturas deste plano de parede, em coordenadas (a ao longo da parede, z).
    plane, opens = base.dot(n), []
    for mn, mx in OPEN:
        lo, hi = sorted((mn.dot(n), mx.dot(n)))
        if lo <= plane + 0.05 <= hi:
            a0, a1 = sorted(((mn - base).dot(t), (mx - base).dot(t)))
            opens.append((a0, a1, mn.z, mx.z))

    def P(a, height, e):
        return base + t * a + up * height + n * e

    def clearance(height):  # o embasamento de pedra sai até ~0,09 m da parede
        return 0.11 if height < bh + 0.05 else 0.02

    def blocked(a, height, m):
        if abs(a) > span - 0.1:
            return True
        return any(a0 - m < a < a1 + m and b0 - m < height < b1 + m for a0, a1, b0, b1 in opens)

    starts = sorted((u + k * 0.05 for k in range(-16, 17)), key=lambda a: abs(a - u))
    a_start = next((a for a in starts if not blocked(a, z0 + 0.25, 0.15)), None)
    if a_start is None:
        return
    reach = 0.55  # meia-largura máxima da hera em torno do pé

    def grow(a, zz, theta, top, step, wander, max_len):
        """Ramo subindo: vagueia, desvia de aberturas e da borda; sem saída, termina."""
        nodes, length = [(a, zz)], 0.0
        while zz < top and length < max_len:
            for turn in (0.0, 0.45, -0.45, 0.9, -0.9):
                th = max(-1.2, min(1.2, theta + turn))
                a2, z2 = a + math.sin(th) * step, zz + math.cos(th) * step
                if abs(a2 - a_start) < reach and not blocked(a2, z2, rng.uniform(0.05, 0.16)):
                    break
            else:
                break
            a, zz, theta = a2, z2, th * 0.85 + rng.gauss(0, wander)
            nodes.append((a, zz))
            length += step
        return nodes

    mains = []
    count = rng.randint(2, 3)
    for i in range(count):
        spread = (i - (count - 1) / 2) * 0.16
        top = z1 if i == 0 else z1 - rng.uniform(0.2, 0.8)
        nodes = grow(a_start + spread, z0 - 0.05, spread * 2.5 + rng.gauss(0, 0.15), top, 0.09, 0.3, 99)
        if len(nodes) > 2:
            mains.append(nodes)
    if not mains:
        return
    branches = []
    for nodes in mains:
        for a, zz in nodes[2:-2]:
            if rng.random() < 0.13:
                side = rng.choice((-1, 1))
                b = grow(a, zz, side * rng.uniform(0.6, 1.1), min(z1, zz + 0.8), 0.07, 0.2, rng.uniform(0.25, 0.6))
                if len(b) > 2:
                    branches.append(b)
    tendrils = []
    nodes = rng.choice(mains)
    if len(nodes) > 6:
        a, zz = nodes[rng.randrange(int(len(nodes) * 0.7), len(nodes) - 1)]
        phase, hang = rng.uniform(0, math.tau), [(a, zz)]
        for i in range(rng.randint(4, 8)):
            a2, z2 = a + 0.04 * math.sin(phase + i * 0.7), hang[-1][1] - 0.07
            if z2 < z0 or blocked(a2, z2, 0.06):
                break
            hang.append((a2, z2))
        if len(hang) > 2:
            tendrils.append(hang)

    # ---- folhas: um cartão por folha, preso ao ramo pelo pecíolo
    verts, vnorms, occ, quads, uvs = [], [], [], [], []

    def leaf(a, zz, side, progress, kind):
        if kind == "main":
            size = (0.17 - 0.06 * progress) * rng.uniform(0.9, 1.1)
        elif kind == "branch":
            size = (0.14 - 0.04 * progress) * rng.uniform(0.9, 1.1)
        else:
            size = rng.uniform(0.09, 0.12)
        phi = math.radians(rng.uniform(110, 160) if kind == "tendril" else rng.uniform(15, 75)) * side
        N = (n + up * rng.uniform(0.25, 0.55) + t * rng.uniform(-0.2, 0.2)).normalized()
        axis = t * math.sin(phi) + up * math.cos(phi)
        axis = (axis - N * axis.dot(N)).normalized()
        across = axis.cross(N).normalized()
        e = clearance(zz) + rng.uniform(0.02, 0.10)
        root = P(a + side * rng.uniform(0.01, 0.04), zz, e)
        center = root + axis * (0.45 * size)
        ca, cz = (center - base).dot(t), center.z
        m = rng.uniform(-0.02, 0.08)  # margem irregular: a borda junto à porta/janela fica recortada
        if abs(ca) > span - 0.04 or any(a0 - m < ca < a1 + m and b0 - m < cz < b1 + m for a0, a1, b0, b1 in opens):
            return
        corners = [root + across * (x * size) + axis * (y * size) for x, y in ((-0.5, -0.05), (0.5, -0.05), (0.5, 0.95), (-0.5, 0.95))]
        need = max(clearance(p.z) - (p - base).dot(n) for p in corners)
        if need > 0:
            corners = [p + n * need for p in corners]
            e += need
        q = rng.randrange(4)
        ou, ov = (q % 2) * 0.5, (q // 2) * 0.5
        ao = 0.65 + 0.35 * max(0.0, min(1.0, (e - clearance(zz)) / 0.10))
        start = len(verts)
        for p, (uu, vv) in zip(corners, ((0, 0), (1, 0), (1, 1), (0, 1))):
            verts.append(p)
            vnorms.append((N + (p - center).normalized() * 0.3).normalized())  # leve domo: a faixa do toon corta a folha
            occ.append(ao ** 2.2)  # o export grava em sRGB; o arquivo leva 0,65..1
            uvs.append((ou + uu * 0.5, ov + vv * 0.5))
        quads.append(tuple(range(start, start + 4)))

    for kind, group in (("main", mains), ("branch", branches), ("tendril", tendrils)):
        for nodes in group:
            for i, (a, zz) in enumerate(nodes[1:], 1):
                progress = i / (len(nodes) - 1)
                per = {"main": 3, "branch": 2, "tendril": 1}[kind]
                if i == len(nodes) - 1:
                    per = 3  # ponta termina num cacho
                if kind == "main" and progress > 0.7 and rng.random() < 0.3:
                    per -= 1
                for j in range(per):
                    leaf(a, zz + rng.uniform(-0.03, 0.03), 1 if (i + j) % 2 else -1, progress, kind)

    if quads:
        me = bpy.data.meshes.new("hera_folhas_" + face)
        me.from_pydata([tuple(v) for v in verts], [], quads)
        me.materials.append(MATS["HeraFolhas"])
        for p in me.polygons:
            p.use_smooth = True
        uv = me.uv_layers.new(name="UVMap")
        col = me.color_attributes.new(name="LumpOcclusion", type="FLOAT_COLOR", domain="CORNER")
        me["uv_ok"] = 1
        me.color_attributes.active_color = col
        for lp in me.loops:
            uv.data[lp.index].uv = uvs[lp.vertex_index]
            v = occ[lp.vertex_index]
            col.data[lp.index].color = (v, v, v, 1)
        me.normals_split_custom_set([tuple(vnorms[lp.vertex_index]) for lp in me.loops])
        me.update()
        obj = bpy.data.objects.new("hera_folhas_" + face, me)
        bpy.context.collection.objects.link(obj)
        HERA.append(obj)

    # Ramos visíveis: fitas de Tronco no SM_<modelo>_Vegetacao.
    sv, sf = [], []
    for w0, w1, group in ((0.032, 0.014, mains), (0.018, 0.008, branches), (0.014, 0.007, tendrils)):
        for nodes in group:
            k0 = len(sv)
            for i, (a, zz) in enumerate(nodes):
                pa, pz = nodes[max(0, i - 1)], nodes[min(len(nodes) - 1, i + 1)]
                d = Vector((pz[0] - pa[0], pz[1] - pa[1])).normalized()
                half = (w0 + (w1 - w0) * i / (len(nodes) - 1)) / 2
                for sg in (-1, 1):
                    sv.append(P(a + sg * d.y * half, zz - sg * d.x * half, clearance(zz) + 0.015))
            for i in range(len(nodes) - 1):
                k = k0 + 2 * i
                for tri in ((k, k + 1, k + 3), (k, k + 3, k + 2)):
                    a_, b_, c_ = (sv[q] for q in tri)
                    sf.append(tri if (b_ - a_).cross(c_ - a_).dot(n) > 0 else tri[::-1])
    if sf:
        sm = bpy.data.meshes.new("hera_ramos_" + face)
        sm.from_pydata([tuple(v) for v in sv], [], sf)
        sm.materials.append(MATS["Tronco"])
        source, _ = veg_src("Shrub_01", "center")
        sm.uv_layers.new(name=source.uv_layers.active.name)
        sm["uv_ok"] = 1  # Preservar as fitas de Tronco da hera.
        sm.update()
        so = bpy.data.objects.new("hera_ramos_" + face, sm)
        bpy.context.collection.objects.link(so)
        VEG.append(so)

def base_plants(face, hw, hd, span, cx, cy, prob):
    for u in (-span + 0.45, span - 0.45):
        if random.random() < prob:
            a = random.choice(["Bush_Part_01", "Bush_Part_03", "Fern_01"])
            sc = random.uniform(0.6, 0.8) if a == "Fern_01" else random.uniform(0.42, 0.58)
            veg(a, face_pt(face, hw, hd, u, 0, 0.35, cx, cy), FACE_ROT[face] + random.uniform(-40, 40), sc)

# ---- dano (ruína): cortadores booleanos + entulho
def cutter_sphere(loc, r):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=2, location=loc)
    o = bpy.context.active_object
    for v in o.data.vertices:
        v.co *= random.uniform(0.78, 1.12)
    o.name = "CUTTER"; o.display_type = "WIRE"; o.hide_render = True
    o["sphere"] = (loc[0], loc[1], loc[2], r)
    CUTTERS.append(o)
    return o

def cutter_box(loc, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.data.transform(Matrix.Diagonal((*size, 1)))
    o.name = "CUTTER"; o.display_type = "WIRE"; o.hide_render = True
    CUTTERS.append(o)
    return o

SOLVER = [i.identifier for i in bpy.types.BooleanModifier.bl_rna.properties["solver"].enum_items]
SOLVER = "EXACT" if "EXACT" in SOLVER else SOLVER[0]

def _bb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(c[i] for c in cs) for i in range(3)]), Vector([max(c[i] for c in cs) for i in range(3)])

def ground_z(x, y):
    for (cx, cy, hw, hd, bh) in HOUSE_FP:
        if abs(x - cx) < hw - 0.35 and abs(y - cy) < hd - 0.35:
            return 0.1  # topo do assoalho da ruína; em bh o entulho flutuava
    return 0.0

def rubble(x, y, r, n=None):
    n = n or int(16 * r)
    for _ in range(n):
        a = random.uniform(0, 2 * math.pi); dd = r * math.sqrt(random.random())
        px, py = x + math.cos(a) * dd, y + math.sin(a) * dd
        z0 = ground_z(px, py); k = random.random()
        if k < 0.5:
            sz = random.uniform(0.15, 0.45)
            o = box((sz, sz * random.uniform(0.6, 1), sz * random.uniform(0.4, 0.8)), (px, py, z0 + sz * 0.25),
                    random.choice(["Pedra", "PedraEscura", "Reboco"]), bevel=0.02)
        elif k < 0.75:
            o = box((random.uniform(0.7, 1.6), 0.12, 0.08), (px, py, z0 + 0.06), "MadeiraQueimada")
        else:
            o = box((0.45, 0.3, 0.04), (px, py, z0 + 0.03), "Telhado")
        o.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, math.pi))
        o["nocut"] = 1
    # duas vigas caídas encostadas
    for _ in range(2):
        a = random.uniform(0, 2 * math.pi)
        o = box((random.uniform(1.8, 2.6), 0.16, 0.16), (x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5, ground_z(x, y) + 0.5),
                "MadeiraQueimada", rot=(random.uniform(-0.2, 0.2), random.uniform(0.35, 0.6), random.uniform(0, math.pi)))
        o["nocut"] = 1

def apply_damage(exclude=()):
    bpy.context.view_layer.update()
    cbb = [(c, _bb(c)) for c in CUTTERS]
    for o in CUR:
        if o.get("nocut") or o in exclude or o.type != "MESH": continue
        mn, mx = _bb(o)
        for c, (cmn, cmx) in cbb:
            if c.get("skip_floor") and mx.z <= .11:
                continue
            if all(mn[i] <= cmx[i] and mx[i] >= cmn[i] for i in range(3)):
                md = o.modifiers.new("dano", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c
                try: md.solver = SOLVER
                except Exception: pass
    for c in CUTTERS:
        if "sphere" in c:
            x, y, z, r = c["sphere"]
            rubble(x, y, r * 0.95)

def cleanup_cutters():
    for c in CUTTERS:
        bpy.data.objects.remove(c)
    CUTTERS.clear()

def walls_hollow(w, d, z0, z1, m, t, cx, cy, skip_walls=()):
    h = z1 - z0; zc = z0 + h / 2
    # Recuar só a tampa interna da parede adjacente: ela não pode terminar
    # no mesmo plano da face interna da parede compartilhada.
    left = .015 if "L" in skip_walls else 0
    right = .015 if "R" in skip_walls else 0
    for sg in (1, -1):
        if ("B" if sg == 1 else "F") not in skip_walls:
            box((w-left-right, t, h), (cx+(left-right)/2, cy + sg * (d / 2 - t / 2), zc), m)
        if ("R" if sg == 1 else "L") not in skip_walls:
            box((t, d - 2 * t, h), (cx + sg * (w / 2 - t / 2), cy, zc), m)


def omit_solid_wall_faces(obj, skip_walls):
    """Nas casas maciças, preservar piso/teto e todas as faces não omitidas."""
    if not skip_walls:
        return
    for md in list(obj.modifiers):
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=md.name)
    normals = {"F": Vector((0, -1, 0)), "B": Vector((0, 1, 0)),
               "L": Vector((-1, 0, 0)), "R": Vector((1, 0, 0))}
    bm = bmesh.new(); bm.from_mesh(obj.data)
    remove = [f for f in bm.faces if abs(f.normal.z) < .01 and
              any(f.normal.dot(normals[face]) > .5 for face in skip_walls)]
    bmesh.ops.delete(bm, geom=remove, context="FACES_ONLY")
    bm.to_mesh(obj.data); bm.free(); obj.data.update()


@contextmanager
def house_face(omit):
    """Descarta peças da face omitida, mantendo os sorteios históricos do build."""
    if not omit:
        yield
        return
    groups = (CUR, VEG, HERA, FLORES, FOLHAS_VASO, SOCK, CUTTERS, OPEN)
    starts = [len(group) for group in groups]
    try:
        yield
    finally:
        for group, start in zip(groups, starts):
            if group is not OPEN:
                for obj in group[start:]:
                    bpy.data.objects.remove(obj, do_unlink=True)
            del group[start:]

# ---- casa enxaimel genérica
def house(w, d, base_h, wall_h, roof_h, cx=0, cy=0, front_windows=(), side_windows=(),
          gable_window=True, chimney=None, door=None, timber=True, skip_walls=(), occluded_windows=()):
    hw, hd = w / 2, d / 2
    HOUSE_FP.append((cx, cy, hw, hd, base_h))
    # base de pedra + pedras salientes
    if RUIN:
        walls_hollow(w + 0.1, d + 0.1, 0, base_h, "Pedra", 0.35, cx, cy, skip_walls)
        # assoalho no chão (topo 0,1 = soleira da porta); em base_h ele flutuava na altura do peito
        box((w - 0.6, d - 0.6, 0.1), (cx, cy, 0.05), "MadeiraQueimada")
    else:
        base = box((w + 0.1, d + 0.1, base_h), (cx, cy, base_h / 2), "Pedra", bevel=0.03)
        omit_solid_wall_faces(base, skip_walls)
    for _ in range(int(w * d * 0.8)):
        face = random.choice("FBRL")
        u = random.uniform(-(hw if face in "FB" else hd) + 0.3, (hw if face in "FB" else hd) - 0.3)
        z = random.uniform(0.15, base_h - 0.15)
        with house_face(face in skip_walls):
            box(face_size(face, random.uniform(0.3, 0.6), 0.08, random.uniform(0.18, 0.3)),
                face_pt(face, hw + 0.05, hd + 0.05, u, z, 0.0, cx, cy), random.choice(["Pedra", "PedraEscura"]))
    # parede de reboco
    if RUIN:
        walls_hollow(w, d, base_h, wall_h, "Reboco", 0.25, cx, cy, skip_walls)
        if "F" not in skip_walls:
            gable_wall(w, wall_h, roof_h, cy - hd, cy - hd + 0.25, cx)
        if "B" not in skip_walls:
            gable_wall(w, wall_h, roof_h, cy + hd - 0.25, cy + hd, cx)
    else:
        wall = box((w, d, wall_h - base_h), (cx, cy, base_h + (wall_h - base_h) / 2), "Reboco")
        omit_solid_wall_faces(wall, skip_walls)
        n0 = len(CUR)
        gable_wall(w, wall_h, roof_h, cy - hd, cy + hd, cx)
        omit_solid_wall_faces(CUR[n0], skip_walls)
    if timber:
        tz = (base_h, wall_h)
        for face in "FBRL":
            with house_face(face in skip_walls):
                span = hw if face in "FB" else hd
                for u in (-span, span, 0) if face in "RL" else (-span, span):
                    box(face_size(face, 0.18, 0.1, tz[1] - tz[0]), face_pt(face, hw, hd, u, (tz[0] + tz[1]) / 2, 0.03, cx, cy), "Madeira")
                box(face_size(face, 2 * span + 0.1, 0.12, 0.18), face_pt(face, hw, hd, 0, base_h + 0.05, 0.04, cx, cy), "Madeira")
                box(face_size(face, 2 * span + 0.1, 0.12, 0.2), face_pt(face, hw, hd, 0, wall_h, 0.04, cx, cy), "Madeira")
                # Paired plates meet around each corner; no random material draws.
                for s in (-1, 1):
                    for zz in (base_h + 0.05, wall_h):
                        uu = s * (span - 0.01)
                        box(face_size(face, 0.22, 0.025, 0.24), face_pt(face, hw, hd, uu, zz, 0.09, cx, cy), "Latao")
                        for du, dz in ((-0.065, -0.07), (0.065, -0.07), (0, 0.07)):
                            cyl(0.018, 0.018, face_pt(face, hw, hd, uu + du, zz + dz, 0.111, cx, cy), "Ferro",
                                rot=(math.pi / 2, 0, 0) if face in "FB" else (0, math.pi / 2, 0), verts=6)
        # madeiramento da empena (frente e fundo)
        for face in "FB":
            with house_face(face in skip_walls):
                ang = math.atan2(roof_h, hw)
                L = math.hypot(hw, roof_h)
                for s in (1, -1):
                    o = box(face_size(face, L, 0.12, 0.18), face_pt(face, hw, hd, s * hw / 2, wall_h + roof_h / 2, 0.05, cx, cy), "Madeira")
                    o.rotation_euler = (0, s * ang if face == "F" else -s * ang, 0)
                if face == "F" and gable_window:
                    zc = wall_h + roof_h * 0.35
                    bottom_top = zc - 0.7 / 2 - 0.16
                    bottom_h = bottom_top - wall_h
                    baixo = box(face_size(face, 0.16, 0.12, bottom_h), face_pt(face, hw, hd, 0, wall_h + bottom_h / 2, 0.05, cx, cy), "Madeira")
                    top_bottom = zc + 0.7 / 2 + 0.6 / 2 + 0.31
                    top_h = wall_h + roof_h * 0.9 - top_bottom
                    if top_h >= 0.1:
                        o = box(face_size(face, 0.16, 0.12, top_h), face_pt(face, hw, hd, 0, top_bottom + top_h / 2, 0.05, cx, cy), None)
                        o.data.materials.append(baixo.data.materials[0])
                else:
                    box(face_size(face, 0.16, 0.12, roof_h * 0.9), face_pt(face, hw, hd, 0, wall_h + roof_h * 0.45, 0.05, cx, cy), "Madeira")
                for s in (1, -1):
                    o = box(face_size(face, 0.14, 0.11, roof_h * 0.7), face_pt(face, hw, hd, s * hw * 0.45, wall_h + roof_h * 0.3, 0.05, cx, cy), "Madeira")
                    o.rotation_euler = (0, -s * 0.5 if face == "F" else s * 0.5, 0)
    gable_roof(w, d, wall_h, roof_h, cx=cx, cy=cy)
    for (u, z, fl) in front_windows:
        with house_face("F" in skip_walls):
            window("F", hw, hd, u, z, flowers=fl, cx=cx, cy=cy)
    # Janelas ocultas consomem os mesmos sorteios, sem deixar malha ou aberturas.
    for face, u, z in tuple(side_windows) + tuple(occluded_windows):
        with house_face(face in skip_walls or (face, u, z) in occluded_windows):
            window(face, hw, hd, u, z, cx=cx, cy=cy)
    if gable_window:
        with house_face("F" in skip_walls):
            window("F", hw, hd, 0, wall_h + roof_h * 0.35, w=0.6, h=0.7, cx=cx, cy=cy)
    if chimney:
        x, y, hgt = chimney
        box((0.8, 0.8, hgt), (cx + x, cy + y, wall_h + hgt / 2), "Pedra", bevel=0.03)
        box((0.95, 0.95, 0.15), (cx + x, cy + y, wall_h + hgt), "PedraEscura")
        cyl(0.22, 0.45, (cx + x, cy + y, wall_h + hgt + 0.3), "Latao", verts=10)
        cyl(0.3, 0.08, (cx + x, cy + y, wall_h + hgt + 0.52), "Latao", verts=10)
    if door:
        u, dw, dh = door
        with house_face("F" in skip_walls):
            door_at("F", hw, hd, u, dw, dh, cx, cy)
    for face in "FRL":
        with house_face(face in skip_walls):
            base_plants(face, hw, hd, hw if face in "FB" else hd, cx, cy, 0.85 if RUIN else 0.4)
    if RUIN:
        for face in random.sample("FBRL", 2):
            span = hw if face in "FB" else hd
            with house_face(face in skip_walls):
                veg(random.choice(["Vines_04", "Vines_05"]), face_pt(face, hw, hd, random.uniform(-span + 0.6, span - 0.6), wall_h, 0.12, cx, cy),
                    FACE_ROT[face], random.uniform(0.8, 1.0), anchor="top")

def door_at(face, hw, hd, u, dw, dh, cx=0, cy=0, canopy=True):
    _open(face, hw, hd, u, dw / 2 + 0.42, -0.1, dh + 0.6, cx, cy)
    rot_cyl = (math.pi / 2, 0, 0) if face in "FB" else (math.pi / 2, 0, math.pi / 2)
    zc = (dh - dw / 2) / 2 + 0.25
    if RUIN:
        # e=0,035: frente em 0,115, à frente da viga (0,10); em 0,02 as faces coincidiam e piscavam
        box(face_size(face, dw + 0.4, 0.16, dh - dw / 2 + 0.05), face_pt(face, hw, hd, u, zc, 0.035, cx, cy), "PedraEscura")
        cyl(dw / 2 + 0.2, 0.15, face_pt(face, hw, hd, u, dh - dw / 2 + 0.25, 0.015, cx, cy), "PedraEscura", rot=rot_cyl, verts=16)
        cutter_box(face_pt(face, hw, hd, u, zc + 0.05, -0.1, cx, cy), face_size(face, dw, 1.0, dh - dw / 2 + 0.35))
        length, thickness = dh - 0.3, 0.08
        ground, threshold_top = -0.03, 0.06 + 0.12 / 2
        tilt = math.acos((threshold_top - ground) / length)
        center_z = (ground + threshold_top) / 2 + thickness / 2 * math.sin(tilt)
        # A borda interna, inclusive sua largura girada, fica diante da parede.
        foundation_projection = (0.1 / 2)  # house(): base w + 0.1, d + 0.1
        setback = (length / 2 * math.sin(tilt) + thickness / 2 * math.cos(tilt)) * math.cos(0.35) + dw / 2 * math.sin(0.35) + foundation_projection
        o = box(face_size(face, dw, thickness, length), face_pt(face, hw, hd, u + 0.25, center_z, setback, cx, cy), "Porta")
        sign = 1 if face in "FL" else -1
        o.rotation_euler = (-sign * tilt, 0, 0.35) if face in "FB" else (0, sign * tilt, 0.35)
        o["nocut"] = 1
        box(face_size(face, dw + 0.8, 0.5, 0.12), face_pt(face, hw, hd, u, 0.06, 0.25, cx, cy), "Pedra")
        return
    n0 = len(CUR)
    R = dw / 2; zb = 0.25; rect = dh - R; zt = zb + rect
    # vão escuro atrás das tábuas
    box((dw + 0.04, 0.04, rect + R), (0, 0.0, zb + (rect + R) / 2), "Escuro")
    # tábuas verticais acompanhando o arco
    NP = 5; pw = dw / NP
    for i in range(NP):
        xc = -R + (i + 0.5) * pw
        top = zt + math.sqrt(max(R * R - xc * xc, 0.0)) * 0.98
        box((pw - 0.02, 0.08, top - zb), (xc, -0.03, zb + (top - zb) / 2), "Porta" if i % 2 == 0 else "PortaEscura")
    # faixas de ferro rebitadas + dobradiças
    for zz in (zb + 0.45, zt - 0.12):
        box((dw - 0.06, 0.03, 0.09), (0, -0.085, zz), "Ferro")
        for i in range(NP):
            sphere(0.022, (-R + (i + 0.5) * pw, -0.105, zz), "Latao", sub=1)
        box((0.22, 0.03, 0.05), (-R + 0.09, -0.09, zz + 0.07), "Ferro")
        sphere(0.03, (-R + 0.2, -0.1, zz + 0.1), "Ferro", sub=1)
    # argola de latão
    cyl(0.055, 0.03, (R * 0.5, -0.09, zb + rect * 0.55), "Ferro", rot=(math.pi / 2, 0, 0), verts=8)
    torus(0.075, 0.016, (R * 0.5, -0.11, zb + rect * 0.55 - 0.08), "Latao", rot=(math.pi / 2, 0, 0), seg=12)
    key_z = zb + rect * 0.55 - 0.28
    box((0.07, 0.02, 0.13), (R * 0.5, -0.09, key_z), "Latao", bevel=0.008)
    cyl(0.016, 0.008, (R * 0.5, -0.105, key_z + 0.015), "Escuro", rot=(math.pi / 2, 0, 0), verts=8)
    box((0.012, 0.008, 0.04), (R * 0.5, -0.105, key_z - 0.01), "Escuro")
    eye = zb + rect * 0.8
    box((0.24, 0.025, 0.20), (0, -0.092, eye), "Latao", bevel=0.01)
    box((0.195, 0.012, 0.155), (0, -0.11, eye), "Escuro")
    for xx in (-0.06, 0, 0.06):
        box((0.018, 0.018, 0.155), (xx, -0.125, eye), "Ferro")
    # ombreiras de pedra intercaladas
    for s_ in (-1, 1):
        z = zb - 0.05; k = 0
        while z < zt - 0.05:
            hgt = min(0.42 if k % 2 == 0 else 0.32, zt - z)
            wdt = 0.36 if k % 2 == 0 else 0.26
            box((wdt, 0.22, hgt - 0.02), (s_ * (R + wdt / 2), -0.04, z + hgt / 2), "PedraEscura" if k % 2 == 0 else "Pedra", bevel=0.02)
            z += hgt; k += 1
    # aduelas do arco + chave
    NV = 9
    for i in range(NV):
        a = math.pi - (i + 0.5) * math.pi / NV
        rr = R + 0.15
        o = box((0.3 if i != NV // 2 else 0.38, 0.22 if i != NV // 2 else 0.26, R * math.pi / NV + 0.03), (math.cos(a) * rr, -0.04, zt + math.sin(a) * rr), "PedraEscura" if i % 2 else "Pedra", bevel=0.02)
        o.rotation_euler = (0, -(a - math.pi / 2) + math.pi / 2, 0)
    # degraus
    box((dw + 0.8, 0.5, 0.12), (0, -0.25, 0.06), "Pedra", bevel=0.02)
    box((dw + 0.5, 0.3, 0.12), (0, -0.12, 0.18), "Pedra", bevel=0.02)
    if canopy:
        z_top = zb + rect + R + 0.30
        half = (dw + 0.8) / 2
        eave, rise, advance = z_top + 0.15, 0.35, 0.75
        slope = math.atan2(rise, half)
        length = math.hypot(half, rise)
        for s in (-1, 1):
            box((length, advance, 0.07), (s * half / 2, -advance / 2, eave + rise / 2 + 0.035 / math.cos(slope)),
                "Telhado", rot=(0, s * slope, 0))
            for f in (1 / 3, 2 / 3):
                box((0.045, advance, 0.035), (s * half * f, -advance / 2, eave + rise * (1 - f) + 0.09),
                    "Telhado", rot=(0, s * slope, 0))
        prism([(-half, eave), (half, eave), (0, eave + rise)], -advance, -advance + 0.06, "Madeira")
        for s in (-1, 1):
            p, q = Vector((s * half, -advance - 0.015, eave)), Vector((0, -advance - 0.015, eave + rise))
            o = box((0.035, 0.025, (q - p).length), (p + q) / 2, "Latao")
            o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
        box((dw + 0.8, 0.10, 0.10), (0, -0.05, eave - 0.05), "Madeira")
        for s in (-1, 1):
            x = s * (half - 0.07)
            p, q = Vector((x, -0.04, z_top - 0.25)), Vector((x, -advance + 0.04, eave - 0.04))
            o = box((0.08, 0.08, (q - p).length), (p + q) / 2, "Madeira")
            o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
    bpy.context.view_layer.update()
    base = Vector(face_pt(face, hw, hd, u, 0, 0, cx, cy))
    M = Matrix.Translation(base) @ Matrix.Rotation(math.radians(FACE_ROT[face]), 4, "Z")
    for o in CUR[n0:]:
        o.matrix_world = M @ o.matrix_world

def lantern_wall(face, hw, hd, u, z, cx=0, cy=0):
    _open(face, hw, hd, u, 0.3, z - 0.35, z + 0.55, cx, cy)
    box(face_size(face, 0.12, 0.02, 0.20), face_pt(face, hw, hd, u, z + 0.38, 0.02, cx, cy), "Latao")
    box(face_size(face, 0.035, 0.4, 0.035), face_pt(face, hw, hd, u, z + 0.38, 0.2, cx, cy), "Ferro")
    p = Vector(face_pt(face, hw, hd, u, z + 0.05, 0.03, cx, cy))
    q = Vector(face_pt(face, hw, hd, u, z + 0.38, 0.28, cx, cy))
    o = cyl(0.018, (q - p).length, (p + q) / 2, "Ferro", verts=6)
    o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
    cyl(0.018, 0.075, face_pt(face, hw, hd, u, z + 0.34, 0.38, cx, cy), "Ferro", verts=6)
    cyl(0.15, 0.12, face_pt(face, hw, hd, u, z + 0.21, 0.38, cx, cy), "Latao", verts=6, r2=0.03)
    torus(0.028, 0.009, face_pt(face, hw, hd, u, z + 0.29, 0.38, cx, cy), "Ferro", rot=(math.pi / 2, 0, 0), seg=8)
    for zz in (-0.145, 0.145):
        cyl(0.125, 0.03, face_pt(face, hw, hd, u, z + zz, 0.38, cx, cy), "Latao", verts=6)
    cyl(0.11, 0.26, face_pt(face, hw, hd, u, z, 0.38, cx, cy), "Janela", verts=6)
    cyl(0.08, 0.06, face_pt(face, hw, hd, u, z - 0.16, 0.38, cx, cy), "Latao", verts=6, r2=0.13)
    cyl(0.015, 0.07, face_pt(face, hw, hd, u, z - 0.225, 0.38, cx, cy), "Latao", verts=6, r2=0.06)

def gear(loc, r, m="Latao", rot=(math.pi / 2, 0, 0), teeth=10, thick=0.1):
    """Engrenagem decorativa (anel + dentes + raios) centrada em loc, plano XZ por padrão."""
    objs = []
    objs.append(torus(r, r * 0.12, loc, m, rot=rot, seg=20))
    objs.append(cyl(r * 0.25, thick * 1.3, loc, m, rot=rot, verts=10))
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        o = box((r * 0.22, thick, r * 0.22), (0, 0, 0), m)
        o["_m"] = (math.cos(a) * r * 1.12, math.sin(a) * r * 1.12, -a)
        objs.append(o)
    for i in range(6):
        a = 2 * math.pi * i / 6
        o = box((r * 0.9, thick * 0.8, r * 0.08), (0, 0, 0), m)
        o["_m"] = (math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, -a)
        objs.append(o)
    # orientar os dentes/raios conforme rot
    R = Euler(rot).to_matrix().to_4x4() @ Euler((-math.pi / 2, 0, 0)).to_matrix().to_4x4()
    for o in objs[2:]:
        x, z, ay = o["_m"]; del o["_m"]
        o.rotation_euler = (0, 0, 0)
        o.matrix_world = Matrix.Translation(loc) @ R @ Matrix.Translation((x, 0, z)) @ Euler((0, ay, 0)).to_matrix().to_4x4()
    return objs

def crystal_tank(loc, h=1.6, r=0.38):
    x, y, z = loc
    cyl(r + 0.1, 0.25, (x, y, z + 0.125), "Latao", verts=12)
    cyl(r + 0.05, 0.1, (x, y, z + 0.3), "Cobre", verts=12)
    cyl(r, h, (x, y, z + 0.3 + h / 2), "Cristal", verts=12)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        cyl(0.04, h, (x + math.cos(a) * (r + 0.03), y + math.sin(a) * (r + 0.03), z + 0.3 + h / 2), "Latao", verts=6)
    cyl(r + 0.08, 0.15, (x, y, z + 0.3 + h + 0.07), "Latao", verts=12)
    cyl(r + 0.08, 0.35, (x, y, z + 0.3 + h + 0.3), "Latao", verts=12, r2=0.12)
    cyl(0.06, 0.3, (x, y, z + 0.3 + h + 0.6), "Latao", verts=8)
    sphere(0.09, (x, y, z + 0.3 + h + 0.8), "Latao", sub=1)

def pipe(points, r=0.12, m="Cobre"):
    """Cano de cobre por segmentos retos com juntas esféricas."""
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b)
        v = b - a
        o = cyl(r, v.length, (a + b) / 2, m, verts=10)
        o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    for p in points:
        sphere(r * 1.35, p, "Latao", sub=1)

# ---------------------------------------------------------------- empacotar modelo
MODELS = []
EXPORT_SUB = {}
def _join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    j = bpy.context.active_object
    j.name = j.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    return j

def finish_model(name, moving=None, pivot=None, sub="", extra_moving=None):
    """Mesh estático, água por material e filhos móveis com origem no pivô.
    extra_moving recebe (objetos, pivô, sufixo); sockets continuam filhos do mesh raiz."""
    global CUR, SOCK
    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])
    sys.stdout.flush()
    moving = moving or []
    groups = ([(moving, pivot, "_Giratorio")] if moving else []) + list(extra_moving or [])
    all_moving = {o for objs, _, _ in groups for o in objs}
    bpy.context.view_layer.update()
    # Inclui vegetação e filhos móveis mesmo quando não pertencem a CUR.
    uv_objects = list(dict.fromkeys(CUR + VEG + HERA + FLORES + FOLHAS_VASO +
                                   [o for objs, _, _ in groups for o in objs]))
    for index, obj in enumerate(uv_objects):
        uv_meters(obj, name, index)
    for o in CUR:
        for md in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name)
    water = [o for o in CUR if o not in all_moving and o.data.materials and o.data.materials[0].name == "M_Vil_Agua"]
    tank_water = [o for o in CUR if o not in all_moving and o.data.materials and o.data.materials[0].name == "M_Vil_AguaTanque"]
    static = [o for o in CUR if o not in all_moving and o not in water and o not in tank_water]
    bpy.ops.object.select_all(action="DESELECT")
    for o in static:
        o.select_set(True)
    bpy.context.view_layer.objects.active = static[0]
    for o in static:
        for md in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.context.view_layer.objects.active = static[0]
    bpy.ops.object.join()
    root = bpy.context.active_object
    root.name = root.data.name = "SM_" + name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")  # cursor em 0,0,0 => base no chão
    for objs, group_pivot, suffix in groups:
        if not objs:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        mv = bpy.context.active_object
        mv.name = mv.data.name = "SM_" + name + suffix
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        scene.cursor.location = group_pivot
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
        scene.cursor.location = (0, 0, 0)
        mv.parent = root
        mv.matrix_parent_inverse = root.matrix_world.inverted()
    for o in [root] + list(root.children):
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.object.shade_flat() if hasattr(bpy.ops.object, "shade_flat") else None
    if water:
        w = _join(water, "SM_" + name + "_Agua")
        w.parent = root
    if tank_water:
        w = _join(tank_water, "SM_" + name + "_AguaTanque")
        w.parent = root
    if VEG:
        vg = _join(list(VEG), "SM_" + name + "_Vegetacao")
        vg.parent = root
        VEG.clear()
    if HERA:
        hr = _join(list(HERA), "SM_" + name + "_Hera")
        hr.parent = root
        HERA.clear()
    if FLORES:
        fl = _join(list(FLORES), "SM_" + name + "_Flores")
        fl.parent = root
        FLORES.clear()
    if FOLHAS_VASO:
        fv = _join(list(FOLHAS_VASO), "SM_" + name + "_FolhasVaso")
        fv.parent = root
        FOLHAS_VASO.clear()
    HOUSE_FP.clear()
    OPEN.clear()
    for so in SOCK:
        so.parent = root
    MODELS.append(root)
    EXPORT_SUB[root.name] = sub
    CUR = []
    SOCK = []
    return root

# ================================================================= MODELOS
def build_casa_pequena(ruin):
    global RUIN
    RUIN = ruin
    house(5, 6, 1.2, 3.4, 2.4,
          front_windows=[(-1.3, 1.9, True), (1.3, 1.9, False)],
          side_windows=[("R", -1.2, 2.1), ("R", 1.2, 2.1), ("L", 0, 2.1)],
          chimney=(1.4, 1.6, 2.6), door=None)
    door_at("L", 2.5, 3, 1.5, 1.0, 2.2)
    if not ruin:
        ivy("F", 2.5, 3, 2.35, 0.3, 3.2)
    else:
        ivy("F", 2.5, 3, -2.3, 0.3, 3.2)
        ivy("B", 2.5, 3, 0.8, 0.3, 3.0)
        ivy("L", 2.5, 3, -2.4, 0.3, 2.9)
        cutter_sphere((1.6, 0.4, 5.0), 1.5)
        cutter_sphere((2.6, -3.0, 2.6), 1.3)
        cutter_sphere((1.4, 1.6, 6.6), 0.8)
        cutter_sphere((-1.7, -3.3, 4.1), 1.25)
        apply_damage()
    finish_model("Casa_Pequena" + ("_Destruida" if ruin else ""))
    cleanup_cutters(); RUIN = False

def join_partition_structure(main_parts, wing_parts):
    """Une sólidos da divisa, inclusive pedras/vigas que se cruzam no mesmo plano."""
    bpy.context.view_layer.update()
    parts = []
    structural = {"M_Vil_Pedra", "M_Vil_PedraEscura", "M_Vil_Reboco", "M_Vil_RebocoSujo",
                  "M_Vil_Madeira", "M_Vil_MadeiraQueimada"}
    for o in main_parts + wing_parts:
        if o.type != "MESH" or not o.data.materials:
            continue
        material = o.data.materials[0].name
        if material not in structural or (o in wing_parts and material not in ("M_Vil_Madeira", "M_Vil_MadeiraQueimada")):
            continue
        mn, mx = _bb(o)
        if mn.x > -2.85 or mx.x < -3.45 or mn.z >= 5.3 or mx.z <= .11:
            continue
        for md in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name)
        parts.append(o)
    anchor = parts[0]
    operands = bpy.data.collections.new("Divisa_Uniao")
    for o in parts[1:]:
        operands.objects.link(o)
    md = anchor.modifiers.new("parede_compartilhada", "BOOLEAN")
    md.operation = "UNION"; md.solver = SOLVER
    md.operand_type = "COLLECTION"; md.collection = operands; md.use_self = True
    bpy.context.view_layer.objects.active = anchor
    bpy.ops.object.modifier_apply(modifier=md.name)
    for o in parts[1:]:
        CUR.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(operands)


def ruined_partition_arch():
    """Rombo na divisa: arco livre e alvenaria exposta, sem batente de madeira."""
    x, y, floor, width, height = -3.125, 0.6, 0.1, 1.3, 2.3
    radius = width / 2
    spring = floor + height - radius
    _open("L", 3.25, 3.5, -y, radius + 0.45, floor, floor + height + 0.45)
    # Contorno lascado, com cerca de 40 cm além do vão. Um só volume de pedra
    # atravessa a parede: não há fundos de painéis sobrepostos ao reboco.
    profile = [(-1.06, -.035), (1.05, -.035), (1.03, .52), (1.10, .88),
               (.97, 1.20), (1.05, 1.62), (.95, 2.03), (.62, 2.39),
               (.35, 2.60), (-.05, 2.68), (-.45, 2.58), (-.78, 2.32),
               (-1.02, 2.02), (-1.11, 1.66), (-1.03, 1.30),
               (-1.13, .93), (-1.03, .55)]
    n = len(profile)
    verts = [(x + s * .19, y + u, floor + z) for s in (-1, 1) for u, z in profile]
    faces = [list(range(n))[::-1], list(range(n, 2*n))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    stone = mesh_obj("reboco_caido_divisa", verts, faces, "PedraEscura")
    # A base é 10 cm mais grossa que o reboco. Nas duas faces a pedra fica
    # 1,5 cm saliente; a transição inclinada evita coincidir com o topo da base.
    bm = bmesh.new(); bm.from_mesh(stone.data)
    for z in (1.37, 1.43):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                              plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-6)
    for v in bm.verts:
        t = min(1, max(0, (v.co.z - 1.37) / .06))
        v.co.x = x + (-1 if v.co.x < x else 1) * (.19 - .05*t)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(stone.data); bm.free(); stone.data.update()
    # Substitui a parede nessa área (incluindo o enxaimel e pedras decorativas).
    # Assim o corte do arco não duplica as faces internas de suas ombreiras.
    # O cortador local não entra em CUTTERS/apply_damage.
    timber_cut = stone.copy(); timber_cut.data = stone.data.copy()
    bpy.context.collection.objects.link(timber_cut)
    for v in timber_cut.data.vertices:
        v.co.x = x + (v.co.x-x)*4
    bpy.context.view_layer.update()
    cmn, cmx = _bb(timber_cut)
    for o in CUR:
        if o == stone or o.type != "MESH":
            continue
        mn, mx = _bb(o)
        if mx.z <= floor + .01 or not all(mn[i] < cmx[i] and mx[i] > cmn[i] for i in range(3)):
            continue
        md = o.modifiers.new("reboco_caido", "BOOLEAN")
        md.operation = "DIFFERENCE"; md.solver = SOLVER; md.object = timber_cut
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(timber_cut, do_unlink=True)
    opening = cutter_box((x, y, (-.02+spring)/2), (1.0, width, spring+.02))
    opening["skip_floor"] = 1
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=1.0,
                                       location=(x, y, spring), rotation=(0, math.pi/2, 0))
    arch = bpy.context.object
    arch.name = "CUTTER_arco_divisa"; arch.hide_render = True
    CUTTERS.append(arch)
    # Fecha apenas a faixa entre os assoalhos, sem sobrepor suas superfícies.
    threshold = box((.35, width, .1), (x, y, .05), "Pedra")
    threshold["nocut"] = 1


def build_casa_grande(ruin):
    global RUIN
    RUIN = ruin
    n_main = len(CUR)
    house(6.5, 7, 1.4, 5.2, 3.2,
          front_windows=[(-2.0, 4.1, True), (2.0, 4.1, True)],
          side_windows=[("R", -2, 2.2), ("R", 1.5, 2.2), ("R", -2, 4.2), ("R", 1.5, 4.2)],
          occluded_windows=[("L", 0, 4.2), ("L", -2, 2.2)],
          chimney=(-1.8, 2.0, 3.6), door=(0, 1.3, 2.7))
    main_parts = list(CUR[n_main:])
    lantern_wall("F", 3.25, 3.5, 1.2, 2.4)
    ivy("F", 3.25, 3.5, -1.0, 0.2, 4.6)
    ivy("F", 3.25, 3.5, -3.1, 0.2, 2.8 if ruin else 3.5)
    # ala lateral baixa (esquerda) com a frente recuada
    n_wing = len(CUR)
    house(4.0, 5.0, 1.2, 3.2, 2.2, cx=-5.0, cy=0.6,
          front_windows=[(-0.9, 1.8, True), (0.9, 1.8, False)],
          side_windows=[("L", 0, 1.9)], chimney=(-1.0, 1.0, 2.4), skip_walls=("R",))
    join_partition_structure(main_parts, list(CUR[n_wing:]))
    # lucarna (dormer) virada para o lado, saindo da água do telhado
    n0 = len(CUR)
    box((1.4, 2.4, 1.5), (0, 0, 6.75), "Reboco")
    gable_wall(1.4, 7.5, 0.7, -1.2, 1.2)
    gable_roof(1.4, 2.4, 7.5, 0.7, oh=0.15, t=0.12, moss=False)
    window("F", 0.7, 1.2, 0, 6.85, w=0.55, h=0.5, arched=False, curtains=False)
    for u in (-0.7, 0.7):
        box((0.12, 0.1, 1.2), (u, -1.23, 6.9), "Madeira")
    box((1.5, 0.12, 0.14), (0, -1.24, 7.5), "Madeira")
    bpy.context.view_layer.update()
    M = Matrix.Translation((1.2, -1.2, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")
    for o in CUR[n0:]:
        o.matrix_world = M @ o.matrix_world
    if ruin:
        ivy("R", 3.25, 3.5, -2.8, 0.2, 4.0)
        ivy("B", 3.25, 3.5, 1.0, 0.2, 4.4)
        cutter_sphere((1.8, 1.8, 6.6), 1.6)
        cutter_sphere((-5.6, 1.5, 4.0), 1.2)
        cutter_sphere((-3.25, -3.5, 4.4), 1.1)
        cutter_sphere((2.3, -3.6, 6.4), 1.3)
        ruined_partition_arch()
        apply_damage()
    finish_model("Casa_Grande" + ("_Destruida" if ruin else ""))
    cleanup_cutters(); RUIN = False

def build_casa_roda(ruin):
    global RUIN
    RUIN = ruin
    house(6, 6, 1.6, 3.6, 2.8,
          front_windows=[(-1.4, 2.2, True), (1.4, 2.2, True)],
          side_windows=[("R", 0, 2.3)], chimney=(1.6, 1.2, 2.8), gable_window=False)
    flower_box("F", 3, 3, 0, 1.15, 4.2)
    gear((0, -3.12, 3.6 + 1.0), 0.55)
    door_at("R", 3, 3, 1.6, 1.0, 2.2)
    crystal_tank((-3.6, -2.0, 2.4), h=1.6)
    box((1.3, 1.3, 2.4), (-3.6, -2.0, 1.2), "Pedra", bevel=0.04)
    pipe([(-3.6, -2.0, 5.3), (-3.6, -2.0, 5.8), (-2.2, -2.0, 5.8), (-2.2, -2.0, 4.3)])
    pipe([(-3.15, -2.0, 2.0), (-3.15, -3.4, 2.0), (-3.15, -3.4, 0.2)])
    WX, WY, WZ, WR = -4.8, 0.9, 2.4, 2.0
    # Os dois esteios antigos passavam por _finish("Madeira") antes dos raios.
    if ruin:
        random.random(); random.random()

    def timber(size, loc, rot=None, bevel=.012):
        o = uv_box(box(size, loc, "MadeiraVaso", rot=rot, bevel=bevel), .8)
        # O veio da textura corre em U. Oriente U pelo eixo longo da tábua.
        long_axis = max(range(3), key=lambda i: size[i])
        uv = o.data.uv_layers.active
        for face in o.data.polygons:
            normal = max(range(3), key=lambda i: abs(face.normal[i]))
            axes = [i for i in range(3) if i != normal]
            if long_axis in axes:
                axes = [long_axis, next(i for i in axes if i != long_axis)]
            for li in face.loop_indices:
                p = o.data.vertices[o.data.loops[li].vertex_index].co
                uv.data[li].uv = (p[axes[0]]/.8, p[axes[1]]/.8)
        return o

    def beam(a, b, width=.13, depth=None):
        a, b = Vector(a), Vector(b)
        o = timber((width, depth or width, (b-a).length), (a+b)/2)
        o.rotation_euler = (b-a).to_track_quat("Z", "Y").to_euler()
        return o

    def water_grid(x0, x1, y0, y1, zfun, material, gutter=False):
        nx, ny = math.ceil((x1-x0)/.25), math.ceil((y1-y0)/.25)
        vertices = [(x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny, zfun(y0+(y1-y0)*j/ny))
                    for j in range(ny+1) for i in range(nx+1)]
        faces = [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i)
                 for j in range(ny) for i in range(nx)]
        o = mesh_obj("lamina_"+material, vertices, faces, material)
        uv = o.data.uv_layers.new(name="UVMap")
        o.data["uv_ok"] = 1
        for face in o.data.polygons:
            for li in face.loop_indices:
                p = o.data.vertices[o.data.loops[li].vertex_index].co
                uv.data[li].uv = ((p.x-x0)/(x1-x0), 4.4-p.y) if gutter else (p.x, p.y)
        return o

    # Tanque realmente oco: duas fiadas, capa de lajes e fundo rebaixado.
    tank_rng = random.Random("roda:tanque")
    def stone(size, loc, cap=False):
        o = uv_box(box(size, loc, "PedraTanque", bevel=.018 if cap else .025), 1.0)
        offset = Vector((tank_rng.random(), tank_rng.random()))
        for loop in o.data.uv_layers.active.data:
            loop.uv += offset
        return o

    # No canto frontal direito, o pedestal existente ocupa o trecho x >= -4.25, y <= -1.35.
    for row in range(2):
        z = .12 + row*.30 + .145
        for xx in (-6.05, -3.85):
            start = -1.9 if xx < -5 else -1.35
            count = math.ceil((3.7-start)/.57)
            length = (3.7-start)/count
            for j in range(count):
                yy = start+(j+.5)*length
                stone((.30, length-.012, .29), (xx+tank_rng.uniform(-.015,.015), yy, z))
        for yy, end in ((-1.75, -4.25), (3.55, -4.0)):
            count = math.ceil((end+5.9)/.57)
            length = (end+5.9)/count
            for j in range(count):
                stone((length-.012, .30, .29), (-5.9+(j+.5)*length, yy+tank_rng.uniform(-.015,.015), z))
    for xx in (-6.05, -3.85):
        start = -1.93 if xx < -5 else -1.35
        count = math.ceil((3.73-start)/.8)
        length = (3.73-start)/count
        for j in range(count):
            stone((.36, length-.01, .10), (xx, start+(j+.5)*length, .77), True)
    for yy, end in ((-1.75,-4.25), (3.55,-4.03)):
        count = math.ceil((end+5.87)/.8)
        length = (end+5.87)/count
        for j in range(count):
            stone((length-.01,.36,.10), (-5.87+(j+.5)*length,yy,.77), True)
    # Recorte em L mantém fundo e lâmina fora do pedestal do cristal.
    box((1.65,5.0,.12),(-5.075,.9,.06),"PedraEscura")
    box((.25,4.75,.12),(-4.125,1.025,.06),"PedraEscura")
    water_grid(-5.90,-4.25,-1.6,3.4,lambda y: .40 if ruin else .62,"AguaTanque")
    water_grid(-4.25,-4.0,-1.35,3.4,lambda y: .40 if ruin else .62,"AguaTanque")

    # Calha aberta: tábuas, cintas externas em U e bica com queda de 15 graus.
    gutter_start = len(CUR)
    slope = .06/4.45
    angle = math.atan(slope)
    timber((.62,4.45,.06),(WX,2.225,4.8+.03-.06),rot=(angle,0,0))
    for sign in (-1,1):
        for row in range(2):
            timber((.06,4.51,.105),(WX+sign*.28,2.225,4.8+.03+.055+row*.11),rot=(angle,0,0))
    timber((.62,.06,.22),(WX,4.45,4.97))
    for yy in (.12,1.15,2.18,3.21,4.30):
        zz = 4.8+slope*yy
        box((.67,.055,.035),(WX,yy,zz-.075),"Latao",rot=(angle,0,0),bevel=.008)
        for sign in (-1,1):
            box((.035,.055,.29),(WX+sign*.325,yy,zz+.05),"Latao",bevel=.006)
            for z in (zz-.02,zz+.15):
                cyl(.023,.02,(WX+sign*.348,yy,z),"Latao",rot=(0,math.pi/2,0),verts=6)
    lip_length=.27
    box((.62,lip_length,.035),(WX,-lip_length/2,4.80-lip_length/2*math.tan(math.radians(15))),
        "Cobre",rot=(math.radians(15),0,0),bevel=.008)
    for sign in (-1,1):
        box((.035,lip_length,.10),(WX+sign*.295,-lip_length/2,4.81),"Cobre",rot=(math.radians(15),0,0))
    gutter_parts = list(CUR[gutter_start:])
    if not ruin:
        water_grid(WX-.24,WX+.24,-lip_length,4.4,
                   lambda y: 4.93+slope*y if y>=0 else 4.93+y*math.tan(math.radians(15)),"Agua",True)
        socket("Cascata",(WX,-lip_length,4.93-lip_length*math.tan(math.radians(15))),
               0,(.48/5,1,4.2/20),asset="Waterfall_5x20")

    # Pórtico: travessa acima do envelope da roda, postes fora dos aros.
    for xx in (-6.05,-3.85):
        timber((.17,.18,3.82),(xx,.15,2.73))
        box((.22,.23,.18),(xx,.15,.91),"Ferro",bevel=.018)
        beam((xx,.15,4.01),(xx+(.49 if xx < WX else -.49),.15,4.65),.11)
    timber((2.38,.18,.12),(-4.95,.15,4.69))
    # Cavalete e mancal externo: eixo contínuo, sem pilar atravessando o tambor.
    for yy in (WY-.45,WY+.45):
        beam((-6.05,yy,.82),(-6.05,WY,2.28),.15)
    timber((.30,.58,.16),(-6.05,WY,2.23))
    cyl(.28,.21,(-6.05,WY,WZ),"Latao",rot=(0,math.pi/2,0),verts=10)
    cyl(.18,3.18,(-4.59,WY,WZ),"Ferro",rot=(0,math.pi/2,0),verts=10)

    # Torre de quatro esteios, contraventada, com escada e estrado de tábuas.
    TX, TY = -4.8, 4.95
    for xx in (TX-.7,TX+.7):
        for yy in (TY-.7,TY+.7):
            stone((.34,.34,.24),(xx,yy,.12))
            timber((.16,.16,4.66),(xx,yy,2.57))
            box((.20,.20,.20),(xx,yy,.32),"Ferro",bevel=.015)
    for xx in (TX-.7,TX+.7):
        timber((.16,1.65,.20),(xx,TY,4.77))
    for j in range(9):
        timber((1.8,.185,.10),(TX,TY-.84+j*.21,4.95))
    for a,b in (((TX-.7,TY-.7,.4),(TX-.7,TY+.7,3.9)),
                ((TX-.7,TY+.7,.4),(TX-.7,TY-.7,3.9)),
                ((TX-.7,TY+.7,.4),(TX+.7,TY+.7,3.9)),
                ((TX+.7,TY+.7,.4),(TX-.7,TY+.7,3.9))):
        beam(a,b,.10)
    for yy in (TY-.37,TY+.37):
        beam((TX-.94,yy,.12),(TX-.94,yy,5.17),.08)
    for j in range(15):
        cyl(.035,.82,(TX-.94,TY,.38+j*.32),"MadeiraClara",rot=(math.pi/2,0,0),verts=8)

    # Caixa de 16 aduelas separadas; tábuas verticais e três aros funcionais.
    tank_start = len(CUR)
    cyl(.73,.08,(TX,TY,5.04),"MadeiraClara",verts=16)
    for i in range(16):
        a=(i+.5)*math.tau/16
        timber((.07,2*.78*math.tan(math.pi/16)-.01,1.25),
               (TX+.745*math.cos(a),TY+.745*math.sin(a),5.625),rot=(0,0,a))
    for zz in (5.14,5.64,6.14):
        torus(.788,.035,(TX,TY,zz),"Latao",seg=16)
        for i in range(8):
            a=i*math.tau/8
            sphere(.028,(TX+.816*math.cos(a),TY+.816*math.sin(a),zz),"Latao")
    cyl(.95,.12,(TX,TY,6.29),"Telhado",verts=16)
    cyl(.95,.60,(TX,TY,6.65),"Telhado",verts=16,r2=.055)
    cyl(.065,.16,(TX,TY,7.0),"Latao",verts=8,r2=.025)
    tank_parts=list(CUR[tank_start:])
    # Saída com cotovelo e registro: boca sobre a água do início da calha.
    pipe([(TX,TY-.73,5.20),(TX,4.12,5.20),(TX,4.12,5.14)],.075)
    torus(.09,.025,(TX,4.12,5.14),"Latao",seg=10)
    cyl(.035,.18,(TX-.10,4.12,5.20),"Ferro",rot=(0,math.pi/2,0),verts=8)
    torus(.16,.022,(TX-.21,4.12,5.20),"Latao",rot=(0,math.pi/2,0),seg=12)
    for i in range(4):
        a=i*math.pi/2
        cyl(.015,.15,(TX-.21,4.12+.075*math.cos(a),5.20+.075*math.sin(a)),"Latao",
            rot=(a-math.pi/2,0,0),verts=6)
    if not ruin:
        socket("Bica",(TX,4.12,5.14),asset="Saida_Caixa_Dagua")

    # Bomba de éter: corpo, visor, manômetro, sucção e recalque rastreáveis.
    PX,PY=-3.45,4.6
    stone((.8,.8,.25),(PX,PY,.125))
    cyl(.24,.12,(PX,PY,.31),"Latao",verts=10)
    cyl(.20,.70,(PX,PY,.72),"Latao",verts=10)
    cyl(.207,.23,(PX,PY,.74),"Cristal",verts=10)
    for zz in (.57,.90):
        cyl(.23,.065,(PX,PY,zz),"Cobre",verts=10)
    for i in range(4):
        a=i*math.pi/2
        cyl(.025,.65,(PX+.22*math.cos(a),PY+.22*math.sin(a),.74),"Latao",verts=6)
    sphere(.22,(PX,PY,1.065),"Latao",sub=2,scale=(1,1,.55))
    pipe([(PX,PY,1.1),(TX+.91,PY,1.3),(TX+.91,TY,1.3),
          (TX+.91,TY,6.10),(TX+.72,TY,6.10)],.07)
    for zz in (1.4,2.6,3.8,4.9,6.0):
        beam_o=box((.24,.09,.07),(TX+.82,TY,zz),"Latao",bevel=.01)
        torus(.085,.019,(TX+.91,TY,zz),"Latao",seg=10)
    pipe([(PX,PY,.48),(PX,3.95,.16),(-4.40,3.95,.16),
          (-4.40,3.95,1.02),(-4.40,3.18,1.02),(-4.40,3.18,.30)],.075)
    cyl(.14,.09,(-4.40,3.18,.30),"Latao",verts=10)
    for dx in (-.075,0,.075):
        box((.018,.18,.012),(-4.40+dx,3.18,.25),"Escuro")
    # Mostrador virado para -Y, de leitura fácil entre o tubo e o volante.
    pipe([(PX,PY-.1,.98),(PX,PY-.27,1.17)],.028)
    cyl(.135,.055,(PX,PY-.28,1.17),"Latao",rot=(math.pi/2,0,0),verts=12)
    cyl(.105,.012,(PX,PY-.313,1.17),"Lona",rot=(math.pi/2,0,0),verts=12)
    box((.018,.012,.085),(PX+.018,PY-.324,1.195),"Escuro",rot=(0,math.radians(30),0))
    for i in range(7):
        a=math.radians(-120+i*40)
        box((.012,.009,.022),(PX+math.sin(a)*.083,PY-.324,1.17+math.cos(a)*.083),"Escuro",rot=(0,a,0))
    BP=(PX,PY-.53,.70)
    cyl(.05,.46,(PX,PY-.32,.70),"Ferro",rot=(math.pi/2,0,0),verts=8)
    pump_start=len(CUR)
    torus(.38,.032,BP,"Ferro",rot=(math.pi/2,0,0),seg=12)
    cyl(.09,.10,BP,"Latao",rot=(math.pi/2,0,0),verts=10)
    for i in range(6):
        a=i*math.tau/6
        o=box((.036,.035,.32),(PX+.21*math.sin(a),BP[1],BP[2]+.21*math.cos(a)),"Latao",rot=(0,a,0),bevel=.006)
    bomba=list(CUR[pump_start:])

    # Cambotas retas, raios e pás radiais; tudo no mesmo pivô móvel.
    wheel = []
    for side in (-0.36, 0.36):
        for i in range(16):
            a=(i+.5)*math.tau/16
            # Seção trapezoidal entre os raios 1.80 e 2.02, extrudada em X.
            verts=[]
            for xx in (WX+side-.04,WX+side+.04):
                for radius,aa in ((1.80,a-math.pi/16),(2.02,a-math.pi/16),
                                  (2.02,a+math.pi/16),(1.80,a+math.pi/16)):
                    verts.append((xx,WY+radius*math.cos(aa),WZ+radius*math.sin(aa)))
            o=mesh_obj("cambota",verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"MadeiraVaso")
            uv_box(o,.8)
            # Faces dos aros: U tangente ao segmento, V radial.
            for face in o.data.polygons:
                for li in face.loop_indices:
                    p=o.data.vertices[o.data.loops[li].vertex_index].co
                    o.data.uv_layers.active.data[li].uv=((-math.sin(a)*(p.y-WY)+math.cos(a)*(p.z-WZ))/.8,
                                                        (math.cos(a)*(p.y-WY)+math.sin(a)*(p.z-WZ))/.8)
            wheel.append(o)
            if i%2==0:
                aa=i*math.tau/16
                xx=WX+side+(.055 if side>0 else -.055)
                wheel.append(box((.025,.29,.15),(xx,WY+1.91*math.cos(aa),WZ+1.91*math.sin(aa)),
                                 "Latao",rot=(aa,0,0),bevel=.012))
                for da in (-.045,.045):
                    wheel.append(cyl(.025,.025,(xx+(.02 if side>0 else -.02),WY+1.91*math.cos(aa+da),WZ+1.91*math.sin(aa+da)),
                                     "Latao",rot=(0,math.pi/2,0),verts=6))
        wheel.append(torus(WR * 0.45, 0.06, (WX + side, WY, WZ), "Latao", rot=(0, math.pi / 2, 0), seg=16))
    wheel.append(cyl(0.35, 0.9, (WX, WY, WZ), "Latao", rot=(0, math.pi / 2, 0), verts=12))
    for i in range(8):
        a = i * math.pi / 4
        for side in (-0.35, 0.35):
            if ruin and random.random() < 0.3: continue
            o = timber((0.08, 0.12, WR * 2), (WX + side, WY, WZ), rot=(a,0,0)); wheel.append(o)
    for i in range(16):
        a = i * math.pi / 8
        if ruin and random.random() < 0.4: continue
        wheel.append(timber((.80,.52,.06),(WX,WY+1.96*math.cos(a),WZ+1.96*math.sin(a)),
                            rot=(a+math.radians(12),0,0)))
        wheel.append(timber((.80,.06,2*1.70*math.tan(math.pi/16)-.012),
                            (WX,WY+1.70*math.cos(a),WZ+1.70*math.sin(a)),rot=(a,0,0)))
    if ruin:
        bpy.context.view_layer.update()
        P = Vector((WX, WY, WZ))
        Mt = Matrix.Translation(P) @ Matrix.Rotation(math.radians(9), 4, "Z") @ Matrix.Translation(-P)
        for o in wheel:
            o.matrix_world = Mt @ o.matrix_world
            o["nocut"] = 1
        ivy("F", 3, 3, -2.5, 1.7, 3.4)
        ivy("B", 3, 3, 0.0, 0.3, 3.4)
        cutter_sphere((-1.6, -0.8, 5.4), 1.5)
        cutter_sphere((3.0, 3.0, 1.8), 1.4)
        cutter_sphere((1.9, -3.1, 4.9), 1.25)
        apply_damage(exclude=wheel+bomba)
        # Dano novo usa RNG local; sem registro 'sphere' para não gerar entulho global.
        # Aplique só à caixa/calha, preservando a mesma lista de dano da casa acima.
        damage_rng=random.Random("roda:ruina")
        for pos,radius,parts in (((TX-.67,TY-.30,5.85),.60,tank_parts),
                                 ((WX,1.42,4.99),.45,gutter_parts)):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=radius,subdivisions=2,location=pos)
            cutter=bpy.context.object; cutter.name="CUTTER_roda_local"; cutter.hide_render=True
            for v in cutter.data.vertices:
                v.co *= damage_rng.uniform(.78,1.12)
            CUTTERS.append(cutter)
            for o in parts:
                md=o.modifiers.new("quebra_roda_local","BOOLEAN")
                md.operation="DIFFERENCE"; md.object=cutter; md.solver=SOLVER
    finish_model("Casa_Roda_Dagua" + ("_Destruida" if ruin else ""), moving=wheel, pivot=(WX, WY, WZ),
                 extra_moving=[(bomba,BP,"_Bomba")])
    cleanup_cutters(); RUIN = False

for _ruin in (False, True):
    build_casa_pequena(_ruin)
    build_casa_grande(_ruin)
    build_casa_roda(_ruin)

# 4) Moinho de vento steampunk
cyl(2.5, 7.0, (0, 0, 3.5), "Pedra", verts=16, r2=2.1)
# Porta e janelas no CENTRO de faces planas da torre (vértices do cone a cada 22.5°, faces em 11.25° + k*22.5°).
# Porta em -78.75°: de frente para a ponta do caminho que chega pelo oeste na cena.
MOINHO_PORTA_GIRO = math.radians(11.25)
MOINHO_PORTA_ANG = -math.pi / 2 + MOINHO_PORTA_GIRO
MOINHO_JANELA_Z = 4.2  # todas na mesma altura, uma acima da porta
# -11.25° em vez de +11.25°: o cano do tanque de cristal (2.6, 0.9, 4.3) passaria na frente da janela.
MOINHO_JANELA_ANGS = [MOINHO_PORTA_ANG + math.radians(d) for d in (0, -90, 67.5, 180)]
_dang = lambda a, b: abs((a - b + math.pi) % (2 * math.pi) - math.pi)
for _ in range(60):
    a = random.uniform(0, 2 * math.pi); z = random.uniform(0.3, 6.6)
    rr = 2.5 - 0.4 * z / 7 + 0.02
    m_ = random.choice(["Pedra", "PedraEscura"])  # sorteado antes do filtro: sequência global intacta
    if (z < 3.1 and _dang(a, MOINHO_PORTA_ANG) < 0.45) or \
       (abs(z - MOINHO_JANELA_Z - 0.2) < 1.0 and any(_dang(a, w) < 0.38 for w in MOINHO_JANELA_ANGS)):
        continue  # pedra decorativa atravessaria a porta ou uma janela
    o = box((0.5, 0.1, 0.28), (math.cos(a) * rr, math.sin(a) * rr, z), m_)
    o.rotation_euler = (0, 0, a + math.pi / 2)
torus(2.15, 0.15, (0, 0, 7.0), "Latao", seg=24)
bpy.ops.mesh.primitive_uv_sphere_add(radius=2.15, location=(0, 0, 7.0), segments=16, ring_count=8)
dome = bpy.context.active_object
bm = bmesh.new(); bm.from_mesh(dome.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS")
bm.to_mesh(dome.data); bm.free()
dome.data.transform(Matrix.Diagonal((1, 1, 0.75, 1)))
_finish(dome, "Domo", None)
for i in range(8):
    a = i * math.pi / 4
    pts = [(math.cos(a) * 2.18 * math.cos(t), math.sin(a) * 2.18 * math.cos(t), 7.0 + 0.75 * 2.18 * math.sin(t))
           for t in [k * math.pi / 2 / 4 for k in range(5)]]
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(p), Vector(q); v = q - p
        o = cyl(0.05, v.length, (p + q) / 2, "Latao", verts=6); o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
cyl(0.25, 0.6, (0, 0, 8.9), "Latao", verts=10)
sphere(0.2, (0, 0, 9.3), "Latao", sub=1)
cyl(0.05, 0.6, (0, 0, 9.6), "Latao", verts=6)
# janelas arqueadas e porta
# Antes: 3,0 / 4,2 / 5,4 m em quinas do cone. Agora montadas de frente em -Y, 5 cm fora da apótema e giradas.
apotema_janela = (2.5 - 0.4 * MOINHO_JANELA_Z / 7) * math.cos(math.pi / 16)
for ang in MOINHO_JANELA_ANGS:
    n_janela = len(CUR)
    window("F", 0, apotema_janela + 0.05, 0, MOINHO_JANELA_Z, w=0.8, h=1.0, curtains=False)
    bpy.context.view_layer.update()
    for o in CUR[n_janela:]:
        o.matrix_world = Matrix.Rotation(ang + math.pi / 2, 4, "Z") @ o.matrix_world
# Antes: plano y = -2.5 com u = 1.1, solto 25-56 cm da parede cônica. Agora montada de frente em -Y com o plano
# 5 cm dentro da apótema da base (2.452) e girada para a face da torre; a engrenagem gira junto.
n_porta = len(CUR)
door_at("F", 0, 2.40, 0, 1.0, 2.1, canopy=False)
gear((0.1, -2.366, 2.6), 0.45)  # rente à parede (apótema 2.306 em z = 2.6)
bpy.context.view_layer.update()
for o in CUR[n_porta:]:
    o.matrix_world = Matrix.Rotation(MOINHO_PORTA_GIRO, 4, "Z") @ o.matrix_world
# casa de máquinas + tanque
crystal_tank((2.6, 0.9, 0.0), h=2.4, r=0.45)
pipe([(2.6, 0.9, 3.6), (2.6, 0.9, 4.3), (2.0, 0.9, 4.3)])
pipe([(-2.0, -1.1, 6.2), (-2.6, -1.1, 6.2), (-2.6, -1.1, 3.0), (-2.75, -1.1, 2.6), (-2.75, -1.1, 0.2)], r=0.13)
# eixo e pás (giratório)
cyl(0.22, 1.6, (0, -2.4, 7.6), "Latao", rot=(math.pi / 2, 0, 0), verts=12)
HUB = (0, -3.3, 7.6)
sails = []
sails.append(cyl(0.45, 0.4, HUB, "Latao", rot=(math.pi / 2, 0, 0), verts=12))
sails.append(sphere(0.3, (HUB[0], HUB[1] - 0.3, HUB[2]), "Latao", sub=1))
sails += gear((HUB[0], HUB[1] + 0.05, HUB[2]), 0.75)
for i in range(4):
    a = i * math.pi / 2 + math.radians(20)
    def P(r, off=0.0):
        return Vector((HUB[0] + math.cos(a) * r - math.sin(a) * off, HUB[1] - 0.1, HUB[2] + math.sin(a) * r + math.cos(a) * off))
    # vara principal
    p, q = P(0.3), P(5.2); v = q - p
    o = cyl(0.08, v.length, (p + q) / 2, "Latao", verts=8); o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); sails.append(o)
    # lona (quad) + moldura
    c = [P(1.4, 0.15), P(5.0, 0.15), P(5.0, 1.35), P(1.4, 1.05)]
    o = mesh_obj("lona", [tuple(x) for x in c], [[0, 1, 2, 3]], "Lona"); sails.append(o)
    sol = o.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.04
    for p, q in zip(c, c[1:] + c[:1]):
        v = q - p
        o = cyl(0.04, v.length, (p + q) / 2, "Latao", verts=6); o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); sails.append(o)
    for k in (2.6, 3.8):
        p, q = P(k, 0.15), P(k, 0.15 + 1.2 * (k - 1.4) / 3.6 * 0.25 + 0.9 + (k - 1.4) * 0.08)
        v = q - p
        o = cyl(0.03, v.length, (p + q) / 2, "Latao", verts=6); o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); sails.append(o)
for o in sails:
    for md in list(o.modifiers):
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=md.name)
finish_model("Moinho_Vento", moving=sails, pivot=HUB)

# 5) Poço
# Boca aberta: 16 faces, sem tampas sobre a agua. O raio interno livre
# e 0.85 nas faces (apotema), para o poligono nao invadir o disco r < 0.84.
poco_inner_r = 0.85 / math.cos(math.pi / 16)
poco_outer = [(1.1 * math.cos(i * 2 * math.pi / 16),
               1.1 * math.sin(i * 2 * math.pi / 16), z)
              for z in (0.0, 0.9) for i in range(16)]
poco_inner = [(poco_inner_r * math.cos(i * 2 * math.pi / 16),
               poco_inner_r * math.sin(i * 2 * math.pi / 16), z)
              for z in (0.01, 0.9) for i in range(16)]
mesh_obj("Poco_Parede_Externa", poco_outer,
         [(i, (i + 1) % 16, (i + 1) % 16 + 16, i + 16) for i in range(16)], "Pedra")
poco_inner_wall = mesh_obj("Poco_Parede_Interna", poco_inner,
                          [(i, i + 16, (i + 1) % 16 + 16, (i + 1) % 16) for i in range(16)], "PedraEscura")
# mesh_obj recalcula normais para fora; esta superficie e a face de dentro.
for face in poco_inner_wall.data.polygons:
    if face.normal.x * face.center.x + face.normal.y * face.center.y > 0:
        face.flip()
poco_inner_wall.data.update()
mesh_obj("Poco_Anel_Topo", poco_outer[16:] + poco_inner[16:],
         [(i, (i + 1) % 16, (i + 1) % 16 + 16, i + 16) for i in range(16)], "Pedra")
mesh_obj("Poco_Fundo_Interno", [(x, y, 0.05) for x, y, z in poco_inner[:16]],
         [tuple(range(16))], "PedraEscura")
cyl(0.8, 0.05, (0, 0, 0.6), "Agua", verts=16)
torus(1.05, 0.12, (0, 0, 0.92), "Pedra", seg=16)
for _ in range(25):
    a = random.uniform(0, 2 * math.pi); z = random.uniform(0.1, 0.8)
    o = box((0.35, 0.08, 0.2), (math.cos(a) * 1.1, math.sin(a) * 1.1, z), random.choice(["Pedra", "PedraEscura"]))
    o.rotation_euler = (0, 0, a + math.pi / 2)
for s in (1, -1):
    box((0.18, 0.18, 2.3), (s * 0.95, 0, 0.9 + 1.15), "Madeira")
gable_roof(1.9, 1.6, 3.0, 0.9, oh=0.25, t=0.1, moss=True)
cyl(0.08, 2.1, (0, 0, 2.3), "Madeira", rot=(0, math.pi / 2, 0), verts=8)
def poco_tube(name, points, radius, material, sides=6):
    """Tubo facetado contínuo; transporte do referencial evita juntas/esferas."""
    points = [Vector(p) for p in points]
    verts, faces, normal = [], [], None
    for i, p in enumerate(points):
        tangent = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        if normal is None:
            normal = min((Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))),
                         key=lambda axis: abs(axis.dot(tangent)))
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        bitangent = tangent.cross(normal)
        for j in range(sides):
            a = j * 2 * math.pi / sides
            verts.append(tuple(p + radius * (normal * math.cos(a) + bitangent * math.sin(a))))
        if i:
            for j in range(sides):
                k = (j + 1) % sides
                faces.append(((i - 1) * sides + j, (i - 1) * sides + k, i * sides + k, i * sides + j))
    faces += [tuple(reversed(range(sides))), tuple((len(points) - 1) * sides + j for j in range(sides))]
    return mesh_obj(name, verts, faces, material)

# Uma unica corda: 10 voltas completas mais meia volta traseira de entrada.
# O ultimo quarto de radiano alivia o avanço axial, chegando vertical ao prumo.
rope_radius, rope_pitch, rope_twist = 0.0225, 0.046, 0.07
roll_r, roll_z = 0.08 + rope_radius, 2.3
roll_angle, roll_ease = 21 * math.pi, 0.25
roll_advance = rope_pitch / (2 * math.pi)
roll_width = roll_advance * (roll_angle - roll_ease / 2)
roll_length = math.hypot(roll_r, roll_advance) * roll_angle
roll_steps = math.ceil(roll_length / rope_twist * 6)
rope_centers = []
for j in range(roll_steps + 1):
    q = roll_angle * j / roll_steps
    ease = max(0.0, q - (roll_angle - roll_ease))
    x = -roll_width / 2 + roll_advance * (q - ease * ease / (2 * roll_ease))
    a = q - roll_angle
    rope_centers.append(Vector((x, -roll_r * math.cos(a), roll_z - roll_r * math.sin(a))))
# Ponta inicial escondida na madeira, atras da primeira volta.
rope_centers.insert(0, Vector((-roll_width / 2, 0.078, roll_z + 0.025)))
roll_end = len(rope_centers) - 1
bucket_x, bucket_y = rope_centers[-1].x, rope_centers[-1].y
bucket_base, bucket_rim, handle_rise = 1.0, 1.32, 0.22
handle_top = bucket_rim + handle_rise
# Fios e fase continuam sem emenda ate a alca. Mesma bitola/passo no rolo e no prumo.
rope_bottom = handle_top + 0.028
rope_length = roll_z - rope_bottom
rope_steps = math.ceil(rope_length / rope_twist * 6)
rope_centers += [Vector((bucket_x, bucket_y, roll_z - rope_length * j / rope_steps))
                 for j in range(1, rope_steps + 1)]
rope_frames, normal, distance = [], None, 0.0
for j, p in enumerate(rope_centers):
    tangent = (rope_centers[min(j + 1, len(rope_centers) - 1)] -
               rope_centers[max(j - 1, 0)]).normalized()
    if normal is None:
        normal = Vector((1, 0, 0))
    normal = (normal - tangent * normal.dot(tangent)).normalized()
    if j:
        distance += (p - rope_centers[j - 1]).length
    rope_frames.append((normal.copy(), tangent.cross(normal), distance))
for strand in range(3):
    points = [p + 0.011 * (n * math.cos(strand * 2 * math.pi / 3 + s * 2 * math.pi / rope_twist) +
                           b * math.sin(strand * 2 * math.pi / 3 + s * 2 * math.pi / rope_twist))
              for p, (n, b, s) in zip(rope_centers, rope_frames)]
    fio = poco_tube("Poco_Fio", points, rope_radius - 0.011, "Corda", sides=5)
    # Colapsos preservam a superficie continua. Orçamento conservador inclui o prumo:
    # 3 x 2300 tris, abaixo de 7000 mesmo contando a ponta escondida.
    fio.data.calc_loop_triangles()
    simplify = fio.modifiers.new("Poco_Orcamento_Corda", "DECIMATE")
    simplify.ratio = min(1.0, 2300 / len(fio.data.loop_triangles))
    bpy.context.view_layer.objects.active = fio
    bpy.ops.object.modifier_apply(modifier=simplify.name)
    # Normais da superficie dos fios, sem destacar as diagonais da simplificacao.
    # Normais customizadas sobrevivem ao shade_flat de finish_model e ao FBX.
    from mathutils.kdtree import KDTree
    tree = KDTree(len(points))
    for idx, point in enumerate(points):
        tree.insert(point, idx)
    tree.balance()
    normals = []
    for vertex in fio.data.vertices:
        _, idx, _ = tree.find(vertex.co)
        tangent = (points[min(len(points) - 1, idx + 1)] - points[max(0, idx - 1)]).normalized()
        radial = vertex.co - points[idx]
        normals.append((radial - tangent * radial.dot(tangent)).normalized())
    fio.data.normals_split_custom_set_from_vertices(normals)

# Manivela preservada; criada depois da corda para manter a ordem dos materiais.
box((0.06, 0.06, 0.45), (1.15, 0, 2.1), "Ferro")
box((0.25, 0.06, 0.06), (1.25, 0, 1.9), "Ferro")

# Doze aduelas fechadas individualmente, com 3 cm de parede e topo aberto.
for i in range(12):
    a0 = i * 2 * math.pi / 12 + 0.0025
    a1 = (i + 1) * 2 * math.pi / 12 - 0.0025
    verts = [(bucket_x + r * math.cos(a), bucket_y + r * math.sin(a), z)
             for z, outer in ((bucket_base, 0.22), (bucket_rim, 0.26))
             for r in (outer, outer - 0.03) for a in (a0, a1)]
    mesh_obj("Poco_Aduela", verts,
             [(0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2),
              (1, 3, 7, 5), (0, 2, 3, 1), (4, 5, 7, 6)], "MadeiraClara")

# Fundo interno em cinco tábuas recortadas ao dodecágono; superfície a z=1,04.
floor_profile = [(0.196 * math.cos(i * 2 * math.pi / 12),
                  0.196 * math.sin(i * 2 * math.pi / 12)) for i in range(12)]
for i in range(5):
    poly = list(floor_profile)
    for bound, sign in ((-0.20 + i * 0.08 + 0.0005, 1), (-0.20 + (i + 1) * 0.08 - 0.0005, -1)):
        clipped = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            pin, qin = sign * (p[1] - bound) >= 0, sign * (q[1] - bound) >= 0
            if pin:
                clipped.append(p)
            if pin != qin:
                t = (bound - p[1]) / (q[1] - p[1])
                clipped.append((p[0] + t * (q[0] - p[0]), bound))
        poly = clipped
    n = len(poly)
    verts = [(bucket_x + x, bucket_y + y, z) for z in (1.02, 1.04) for x, y in poly]
    faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
    faces += [(j, (j + 1) % n, (j + 1) % n + n, j + n) for j in range(n)]
    mesh_obj("Poco_Fundo_Tabua", verts, faces, "Madeira")

for z in (1.07, 1.26):
    r = 0.22 + (z - bucket_base) / (bucket_rim - bucket_base) * 0.04
    torus(r + 0.003, 0.013, (bucket_x, bucket_y, z), "Ferro", seg=24)
# Orelhas no plano XZ, eixo dos pinos em Y, alça semicircular sem a metade enterrada.
for side in (-1, 1):
    x = bucket_x + side * 0.252
    box((0.032, 0.044, 0.065), (x, bucket_y, 1.2975), "Ferro", bevel=0.004)
    cyl(0.022, 0.055, (x, bucket_y, bucket_rim), "Ferro",
        rot=(math.pi / 2, 0, 0), verts=8)
poco_tube("Poco_Alca", [(bucket_x + 0.252 * math.cos(j * math.pi / 20), bucket_y,
                         bucket_rim + handle_rise * math.sin(j * math.pi / 20)) for j in range(21)],
          0.015, "Ferro")
# Olhal de corda abraça a tangente horizontal da alça; nó recebe os três fios.
torus(0.024, 0.010, (bucket_x, bucket_y, handle_top), "Corda",
      rot=(0, math.pi / 2, 0), seg=12)
torus(0.014, 0.013, (bucket_x, bucket_y, rope_bottom), "Corda", seg=10)
finish_model("Poco")

# 6) Ponte de pedra em arco
L, H, R, W = 7.0, 1.9, 2.1, 2.4
prof = [(-L / 2, 0), (-R, 0)]
for k in range(1, 12):
    t = math.pi - k * math.pi / 12
    prof.append((math.cos(t) * R, math.sin(t) * R * 0.75))
prof += [(R, 0), (L / 2, 0), (L / 2, H - 0.3)]
for k in range(1, 8):
    x = L / 2 - k * L / 8
    prof.append((x, H - 0.3 + 0.35 * math.cos(x / (L / 2) * math.pi / 2)))
prof.append((-L / 2, H - 0.3))
prism(prof, -W / 2, W / 2, "Pedra")
# parapeitos
for s in (1, -1):
    top = []
    for k in range(9):
        x = -L / 2 + k * L / 8
        top.append((x, H - 0.3 + 0.35 * math.cos(x / (L / 2) * math.pi / 2)))
    p = [(x, z - 0.05) for x, z in top] + [(x, z + 0.55) for x, z in reversed(top)]
    prism(p, s * W / 2 - (0.3 if s > 0 else 0), s * W / 2 + (0 if s > 0 else 0.3), "PedraEscura")
# aduelas do arco
for k in range(13):
    t = math.pi - k * math.pi / 12
    o = box((0.28, 0.1, 0.45), (math.cos(t) * (R + 0.2), -W / 2 - 0.03, math.sin(t) * (R + 0.2) * 0.75), "PedraEscura")
    o.rotation_euler = (0, -(t - math.pi / 2), 0)
    o2 = box((0.28, 0.1, 0.45), (math.cos(t) * (R + 0.2), W / 2 + 0.03, math.sin(t) * (R + 0.2) * 0.75), "PedraEscura")
    o2.rotation_euler = (0, -(t - math.pi / 2), 0)
for _ in range(40):
    x = random.uniform(-L / 2 + 0.2, L / 2 - 0.2); z = random.uniform(0.1, H - 0.4)
    if (x / R) ** 2 + (z / (R * 0.75 + 0.5)) ** 2 < 1: continue
    for s in (1, -1):
        box((random.uniform(0.3, 0.55), 0.08, 0.22), (x, s * (W / 2 + 0.03), z), random.choice(["Pedra", "PedraEscura"]))
for x in (-L / 2 + 0.2, L / 2 - 0.2):
    for s in (1, -1):
        box((0.6, 0.6, 1.2), (x, s * (W / 2 - 0.1), H + 0.3), "Pedra", bevel=0.03)
for x, sg in ((-1.4, 1), (1.6, 1), (0.2, -1)):
    veg("Vines_01", (x, sg * -(W / 2 + 0.12), H + 0.25), 0 if sg > 0 else 180, (0.6, 0.6, 0.6), anchor="top")
finish_model("Ponte_Pedra")

# 7) Lampião de cristal
cyl(0.35, 0.2, (0, 0, 0.1), "Pedra", verts=8)
cyl(0.22, 0.15, (0, 0, 0.27), "Latao", verts=10)
cyl(0.07, 1.4, (0, 0, 1.05), "Latao", verts=8)
torus(0.1, 0.03, (0, 0, 0.6), "Latao", seg=10)
cyl(0.25, 0.25, (0, 0, 1.85), "Latao", verts=10, r2=0.12)
cyl(0.26, 0.05, (0, 0, 1.98), "Latao", verts=10)
sphere(0.2, (0, 0, 2.15), "Cristal", sub=1, scale=(1, 1, 1.1))
cyl(0.2, 0.5, (0, 0, 2.45), "Cristal", verts=8, r2=0.0)
for i in range(3):
    a = i * 2 * math.pi / 3
    o = cyl(0.025, 0.65, (math.cos(a) * 0.22, math.sin(a) * 0.22, 2.25), "Latao", verts=6)
    o.rotation_euler = (math.sin(a) * -0.25, math.cos(a) * 0.25, 0)
finish_model("Lampiao_Cristal")

# 8) Cerca de madeira (segmento de 3 m)
for x in (-1.5, 1.5):
    box((0.16, 0.16, 1.2), (x, 0, 0.6), "MadeiraClara", bevel=0.02)
    cyl(0.1, 0.08, (x, 0, 1.24), "MadeiraClara", verts=4, r2=0.0)
for z in (0.45, 0.9):
    box((3.2, 0.08, 0.14), (0, 0.1, z), "MadeiraClara", rot=(0, random.uniform(-0.02, 0.02), 0))
finish_model("Cerca_Madeira")

# 9) Barril
bpy.ops.mesh.primitive_cylinder_add(radius=0.4, depth=1.0, location=(0, 0, 0.5), vertices=14)
b = bpy.context.active_object
bm = bmesh.new(); bm.from_mesh(b.data)
bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.5], cuts=3)
for v in bm.verts:
    v.co.x *= 1 + 0.18 * (1 - (v.co.z * 2) ** 2) if abs(v.co.z) < 0.5 else 1
    v.co.y *= 1 + 0.18 * (1 - (v.co.z * 2) ** 2) if abs(v.co.z) < 0.5 else 1
bm.to_mesh(b.data); bm.free()
_finish(b, "MadeiraClara", None)
for z, rr in ((0.12, 0.45), (0.88, 0.45), (0.35, 0.49), (0.65, 0.49)):
    torus(rr, 0.03, (0, 0, z), "Latao", seg=14)
cyl(0.36, 0.02, (0, 0, 1.0), "Madeira", verts=14)
finish_model("Barril")

# 10) Floreira (mesmo plantio das caixas de parede, pendentes nos dois lados)
for _ in range(3):
    random.choice(range(2)); random.random(); random.choice(range(3))
planter((0, 0, 0.2), 1.2, 0.5, 0.4)
finish_model("Floreira")

# 12) Pedras
for i in range(5):
    sphere(random.uniform(0.35, 0.8), (random.uniform(-1.2, 1.2), random.uniform(-0.8, 0.8), 0.2),
           random.choice(["Pedra", "PedraEscura"]), sub=1, scale=(1.2, 1, 0.65), jitter=0.12)
for i in range(3):
    sphere(0.25, (random.uniform(-1, 1), random.uniform(-0.8, 0.8), 0.25), "Musgo", sub=1, scale=(1.4, 1.2, 0.3), jitter=0.05)
finish_model("Pedras")

# 13) Tanque de cristal avulso
crystal_tank((0, 0, 0), h=1.8, r=0.42)
pipe([(0.45, 0, 1.0), (1.0, 0, 1.0), (1.0, 0, 0.1)], r=0.1)
finish_model("Tanque_Cristal")


# ================================================================= ESTRADA DE PEDRA STEAMPUNK (modular)
RW = 3.0          # largura total (meio-fio a meio-fio)
CURB = 0.28       # largura do meio-fio

def tilt_objs(objs, center, rx, ry):
    bpy.context.view_layer.update()
    c = Vector(center)
    Mt = Matrix.Translation(c) @ Euler((rx, ry, 0)).to_matrix().to_4x4() @ Matrix.Translation(-c)
    for o in objs:
        o.matrix_world = Mt @ o.matrix_world

def cobble(size, loc, rotz=0.0):
    """Paralelepípedo; na ruína alguns somem e outros ficam tortos/levantados."""
    if RUIN and random.random() < 0.18:
        return None
    o = box(size, loc, random.choice(["Pedra", "Pedra", "PedraEscura"]), bevel=0.025)
    o.rotation_euler = (0, 0, rotz)
    if RUIN and random.random() < 0.3:
        o.rotation_euler = (random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25), rotz + random.uniform(-0.3, 0.3))
        o.location.z += random.uniform(0.0, 0.04)
    return o

def cobble_field(x0, x1, y0, y1, keep=None, avoid=None, row=0.34, gap=0.035):
    rows = max(1, round((y1 - y0) / row)); rh = (y1 - y0) / rows
    for i in range(rows):
        yc = y0 + (i + 0.5) * rh
        cuts = [x0]
        x = x0 + (random.uniform(0.12, 0.3) if i % 2 else random.uniform(0.3, 0.5))
        while x < x1 - 0.2:
            cuts.append(x); x += random.uniform(0.28, 0.5)
        cuts.append(x1)
        for a, b in zip(cuts, cuts[1:]):
            xc = (a + b) / 2
            if keep and random.random() > keep(yc):
                continue
            if avoid and avoid(xc, yc):
                continue
            hgt = 0.12 + random.uniform(0, 0.025)
            cobble((b - a - gap, rh - gap, hgt), (xc, yc, hgt / 2))

def seg_box(size_xz, x, z, y0, y1, m, step=0.5, broken=False):
    """Caixa longa no eixo Y quebrada em segmentos (para poder curvar)."""
    n = max(1, round((y1 - y0) / step)); L = (y1 - y0) / n
    for i in range(n):
        if broken and random.random() < 0.3: continue
        o = box((size_xz[0], L, size_xz[1]), (x, y0 + (i + 0.5) * L, z), m)
        if broken and random.random() < 0.5:
            o.rotation_euler = (random.uniform(-0.15, 0.15), 0, random.uniform(-0.12, 0.12)); o.location.z += 0.02

def curbs(L, y_end=None):
    y_end = L if y_end is None else y_end
    for s in (-1, 1):
        y = 0.0
        while y < y_end - 0.05:
            l = min(random.uniform(0.55, 0.85), y_end - y)
            if y_end - y - l < 0.25: l = y_end - y
            if not (RUIN and random.random() < 0.15):
                o = box((CURB, l - 0.03, 0.24), (s * (RW / 2 - CURB / 2), y + l / 2, 0.12), "PedraEscura", bevel=0.03)
                if RUIN and random.random() < 0.3:
                    o.rotation_euler = (random.uniform(-0.1, 0.1), random.uniform(-0.2, 0.2), random.uniform(-0.15, 0.15)); o.location.z -= 0.04
            y += l

def manhole(x, y):
    cyl(0.42, 0.06, (x, y, 0.1), "PedraEscura", verts=20)
    if RUIN:
        cyl(0.34, 0.02, (x, y, 0.135), "Escuro", verts=20)
        n0 = len(CUR)
        cyl(0.36, 0.05, (x + 0.38, y + 0.2, 0.2), "Cobre", verts=20)
        gear((x + 0.38, y + 0.2, 0.23), 0.24, m="Latao", rot=(0, 0, 0), teeth=12, thick=0.03)
        tilt_objs(CUR[n0:], (x + 0.38, y + 0.2, 0.2), 0.3, -0.25)
        return
    cyl(0.36, 0.05, (x, y, 0.13), "Cobre", verts=20)
    gear((x, y, 0.16), 0.24, m="Latao", rot=(0, 0, 0), teeth=12, thick=0.03)
    for i in range(8):
        a = i * math.pi / 4
        sphere(0.025, (x + math.cos(a) * 0.32, y + math.sin(a) * 0.32, 0.16), "Latao", sub=1)

def grate(x, y):
    o = box((0.62, 0.42, 0.06), (x, y, 0.1), "Latao")
    if RUIN:
        box((0.5, 0.3, 0.02), (x, y, 0.125), "Escuro")
    for k in range(6):
        if RUIN and random.random() < 0.5: continue
        b_ = box((0.06, 0.34, 0.03), (x - 0.25 + k * 0.1, y, 0.14), "Ferro")
        if RUIN: b_.rotation_euler = (random.uniform(-0.3, 0.3), 0, random.uniform(-0.2, 0.2))

def weeds(x0, x1, y0, y1, n):
    for _ in range(n):
        a = random.choice(["Fern_01", "Fern_01", "Bush_Part_03", "Shrub_01"])
        sc = random.uniform(0.3, 0.45) if a != "Shrub_01" else random.uniform(0.5, 0.7)
        veg(a, (random.uniform(x0, x1), random.uniform(y0, y1), 0.04), random.uniform(0, 360), sc)

def road_piece(L, copper=True, keep=None, end=None):
    seg_box((RW, 0.06), 0, 0.03, 0, L, "Rejunte")
    curbs(L, end)
    holes = []
    if copper:
        holes = [(0.45, L * 0.62, 0.45), ("g", -0.05, L * 0.2)]
    def avoid(xc, yc):
        if copper and -0.66 < xc < -0.44:
            return True
        for h in holes:
            if h[0] == "g":
                if abs(xc - h[1]) < 0.36 and abs(yc - h[2]) < 0.26: return True
            elif math.hypot(xc - h[0], yc - h[1]) < h[2]: return True
        return False
    cobble_field(-RW / 2 + CURB + 0.02, RW / 2 - CURB - 0.02, 0, L, keep=keep, avoid=avoid)
    if copper:
        ystop = L if end is None else end
        # trilho de cobre rebitado
        seg_box((0.14, 0.03), -0.55, 0.125, 0, ystop, "Cobre", broken=RUIN)
        n = int(ystop / 0.4)
        for i in range(n):
            for dx in (-0.05, 0.05):
                if RUIN and random.random() < 0.5: continue
                sphere(0.022, (-0.55 + dx, 0.2 + i * 0.4, 0.145), "Latao", sub=1)
        # cano de cobre ao lado do meio-fio, com luvas nas pontas e registro no meio
        xp = RW / 2 + 0.13
        k = max(1, round(ystop / 0.5)); sl = ystop / k
        brk = k // 2 if RUIN else -99
        for i in range(k):
            if i == brk: continue
            o = cyl(0.075, sl, (xp, (i + 0.5) * sl, 0.15), "Cobre", rot=(math.pi / 2, 0, 0), verts=10)
            if i == brk - 1:
                o.rotation_euler = (math.pi / 2 + 0.3, 0, 0.25); o.location.z -= 0.03
        for yy in ((0.04, ystop - 0.04) if end is None else (0.04,)):
            cyl(0.11, 0.08, (xp, yy, 0.15), "Latao", rot=(math.pi / 2, 0, 0), verts=10)
        for yy in [y + 0.5 for y in range(int(ystop))]:
            box((0.2, 0.06, 0.18), (xp, yy, 0.09), "Ferro")
        yv = ystop / 2 + (0.6 if RUIN else 0)
        cyl(0.11, 0.24, (xp, yv, 0.15), "Latao", rot=(math.pi / 2, 0, 0), verts=10)
        cyl(0.035, 0.22, (xp, yv, 0.3), "Latao", verts=8)
        torus(0.11, 0.02, (xp, yv, 0.41), "Cobre", seg=12)
        if end is not None:
            sphere(0.1, (xp, ystop, 0.15), "Latao", sub=1)
        manhole(0.45, L * 0.62)
        grate(-0.05, L * 0.2)
    if RUIN:
        weeds(-RW / 2 + 0.2, RW / 2 - 0.2, 0.2, (L if end is None else end) - 0.1, int(2 * L))
        for _ in range(4):  # pedras soltas fora da estrada
            sd = random.choice((-1, 1))
            o = box((0.3, 0.25, 0.12), (sd * random.uniform(RW / 2 + 0.25, RW / 2 + 0.8), random.uniform(0.3, L - 0.3), 0.05), "Pedra", bevel=0.02)
            o.rotation_euler = (random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), random.uniform(0, 3))

def bend(obj_list, R):
    """Curva a peça reta (eixo +Y) em arco para a esquerda com raio R no eixo central."""
    for o in obj_list:
        if o.type != "MESH": continue
        for v in o.data.vertices:
            r = R + v.co.x; t = v.co.y / R
            v.co.x = -R + r * math.cos(t); v.co.y = r * math.sin(t)

def in_entry(x, y, rmin=3.0):
    for ang in range(4):
        t = ang * math.pi / 2
        rad = x * math.cos(t) + y * math.sin(t); lat = -x * math.sin(t) + y * math.cos(t)
        if abs(lat) < RW / 2 and rad > rmin: return True
    return False

def build_praca():
    PR = 4.0
    cyl(PR, 0.06, (0, 0, 0.03), "Rejunte", verts=40)
    cyl(1.55, 0.1, (0, 0, 0.05), "PedraEscura", verts=32)
    torus(1.62, 0.05, (0, 0, 0.11), "Cobre", seg=40)
    for i in range(16):
        if RUIN and random.random() < 0.5: continue
        a = i * math.pi / 8
        sphere(0.03, (math.cos(a) * 1.62, math.sin(a) * 1.62, 0.16), "Latao", sub=1)
    if RUIN:  # rachaduras no centro
        for _ in range(6):
            a = random.uniform(0, 2 * math.pi); ln = random.uniform(0.5, 1.2)
            o = box((ln, 0.035, 0.012), (math.cos(a) * ln / 2, math.sin(a) * ln / 2, 0.104), "Escuro"); o.rotation_euler = (0, 0, a)
    rr_ = 1.75
    while rr_ < 3.6:
        rc = rr_ + 0.16
        n = max(6, int(2 * math.pi * rc / 0.42))
        off = random.uniform(0, 1)
        for i in range(n):
            a = (i + off) * 2 * math.pi / n
            x, y = math.cos(a) * rc, math.sin(a) * rc
            if in_entry(x, y): continue
            if any(abs(((a - (k * math.pi / 2 + math.pi / 4)) + math.pi) % (2 * math.pi) - math.pi) * rc < 0.12 for k in range(4)): continue
            hgt = 0.12 + random.uniform(0, 0.025)
            cobble((0.3, 2 * math.pi * rc / n - 0.04, hgt), (x, y, hgt / 2), a)
        rr_ += 0.34
    n = 44
    for i in range(n):
        a = i * 2 * math.pi / n
        x, y = math.cos(a) * (3.6 + CURB / 2), math.sin(a) * (3.6 + CURB / 2)
        if in_entry(x, y, 2.5): continue
        if RUIN and random.random() < 0.15: continue
        o = box((CURB, 2 * math.pi * 3.75 / n - 0.04, 0.24), (x, y, 0.12), "PedraEscura", bevel=0.03)
        o.rotation_euler = (0, 0, a)
        if RUIN and random.random() < 0.3:
            o.rotation_euler = (random.uniform(-0.15, 0.15), random.uniform(-0.15, 0.15), a); o.location.z -= 0.04
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        for j in range(4):
            if RUIN and random.random() < 0.4: continue
            rr = 1.85 + j * 0.45
            o = box((0.44, 0.12, 0.03), (math.cos(a) * rr, math.sin(a) * rr, 0.125), "Cobre"); o.rotation_euler = (0, 0, a)
            if RUIN and random.random() < 0.4:
                o.rotation_euler = (random.uniform(-0.15, 0.15), random.uniform(-0.15, 0.15), a + random.uniform(-0.2, 0.2)); o.location.z += 0.02
    for ang in range(4):
        t = ang * math.pi / 2
        n0 = len(CUR); v0 = len(VEG)
        cobble_field(-RW / 2 + CURB + 0.02, RW / 2 - CURB - 0.02, 3.0, PR)
        for s_ in (-1, 1):
            box((CURB, PR - 3.3, 0.24), (s_ * (RW / 2 - CURB / 2), 3.3 + (PR - 3.3) / 2, 0.12), "PedraEscura", bevel=0.03)
        bpy.context.view_layer.update()
        Mr = Matrix.Rotation(t - math.pi / 2, 4, "Z")
        for o in CUR[n0:]:
            o.matrix_world = Mr @ o.matrix_world
    if RUIN:
        for _ in range(12):
            a = random.uniform(0, 2 * math.pi); rr = random.uniform(1.8, 3.8)
            veg(random.choice(["Fern_01", "Bush_Part_03", "Shrub_01"]), (math.cos(a) * rr, math.sin(a) * rr, 0.04), random.uniform(0, 360), random.uniform(0.35, 0.5))

def build_estradas(ruin):
    global RUIN
    RUIN = ruin
    suf = "_Destruida" if ruin else ""
    road_piece(4.0, copper=False)
    finish_model("Estrada_Reta" + suf, sub="Estrada")
    road_piece(4.0, copper=True)
    finish_model("Estrada_Reta_Cobre" + suf, sub="Estrada")
    RC = 6.0
    for cu in (False, True):
        road_piece(RC * math.pi / 4, copper=cu)
        r_ = finish_model("Estrada_Curva45" + ("_Cobre" if cu else "") + suf, sub="Estrada")
        bend([r_] + list(r_.children), RC)
    road_piece(2.0, copper=True, keep=lambda y: max(0.0, 1.0 - (y / 2.0) ** 1.4), end=1.2)
    for s_ in (-1, 1):
        o = cyl(0.2, 0.5, (s_ * (RW / 2 - CURB / 2), 1.35, 0.25), "PedraEscura", verts=8)
        if ruin and s_ > 0:
            o.rotation_euler = (0.5, 0.3, 0); o.location.z -= 0.08
        else:
            sphere(0.12, (s_ * (RW / 2 - CURB / 2), 1.35, 0.55), "Latao", sub=1)
    finish_model("Estrada_Fim" + suf, sub="Estrada")
    build_praca()
    finish_model("Estrada_Praca" + suf, sub="Estrada")
    RUIN = False

build_estradas(False)
build_estradas(True)

# ---------------------------------------------------------------- organizar, salvar e exportar
for o in MODELS:
    for c in o.children:
        pass

# exportar cada modelo na origem
fbx_dir = OUT
SO = sys.argv[sys.argv.index("--so") + 1].split(",") if "--so" in sys.argv else None  # exportar só estes
for o in MODELS:
    if SO and o.name not in SO:
        continue
    bpy.ops.object.select_all(action="DESELECT")
    o.location = (0, 0, 0)
    o.select_set(True)
    for c in o.children:
        c.select_set(True)
    bpy.context.view_layer.objects.active = o
    d = os.path.join(fbx_dir, EXPORT_SUB.get(o.name, ""))
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, o.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, object_types={"MESH", "EMPTY"}, use_custom_props=True, mesh_smooth_type="FACE",
                             use_mesh_modifiers=True, add_leaf_bones=False)
    print("FBX", path)

# vitrine: lado a lado no .blend
layout = {
    "SM_Casa_Pequena": (-22, 0), "SM_Casa_Grande": (-9, 0), "SM_Casa_Roda_Dagua": (6, 0),
    "SM_Moinho_Vento": (20, 4), "SM_Poco": (-14, -12), "SM_Ponte_Pedra": (-3, -13),
    "SM_Lampiao_Cristal": (5, -12), "SM_Cerca_Madeira": (10, -12), "SM_Barril": (14, -12),
    "SM_Floreira": (16.5, -12), "SM_Pedras": (21, -12), "SM_Tanque_Cristal": (25, -12),
    "SM_Estrada_Reta": (-24, -26), "SM_Estrada_Reta_Cobre": (-24, -22), "SM_Estrada_Curva45": (-14, -26),
    "SM_Estrada_Curva45_Cobre": (-6, -26), "SM_Estrada_Fim": (-24, -18), "SM_Estrada_Praca": (6, -24),
    "SM_Casa_Pequena_Destruida": (-22, -46), "SM_Casa_Grande_Destruida": (-9, -46), "SM_Casa_Roda_Dagua_Destruida": (6, -46),
    "SM_Estrada_Reta_Destruida": (-24, -66), "SM_Estrada_Reta_Cobre_Destruida": (-24, -62), "SM_Estrada_Fim_Destruida": (-24, -58),
    "SM_Estrada_Curva45_Destruida": (-14, -66), "SM_Estrada_Curva45_Cobre_Destruida": (-6, -66), "SM_Estrada_Praca_Destruida": (6, -63),
}
for o in MODELS:
    x, y = layout.get(o.name, (0, 0))
    o.location = (x, y, 0)


# chão, luz e câmera para pré-visualização
bpy.ops.mesh.primitive_plane_add(size=220, location=(0, 0, -0.01))
g = bpy.context.active_object; g.name = "Preview_Chao"
gm = mat("Grama", (0.32, 0.5, 0.2)); g.data.materials.append(gm)
bpy.ops.object.light_add(type="SUN", location=(0, 0, 30))
sun = bpy.context.active_object; sun.name = "Preview_Sol"
sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
world = bpy.data.worlds.new("W"); scene.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.55, 0.7, 0.9, 1); bg.inputs[1].default_value = 0.8
bpy.ops.object.camera_add(location=(2, -55, 24))
cam = bpy.context.active_object; cam.name = "Preview_Camera"
cam.location = (-2, -100, 48)
cam.rotation_euler = (math.radians(68), 0, 0); cam.data.lens = 35
scene.camera = cam

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "Vilarejo_Steampunk.blend"))
print("SALVO")

if "--render" in sys.argv:
    try:
        scene.view_settings.view_transform = "Standard"
    except TypeError as e:
        print("vt", e)
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError as e:
        print("engine", e)
    scene.render.resolution_x, scene.render.resolution_y = 1600, 800
    scene.render.filepath = os.path.join(sys.argv[sys.argv.index("--render") + 1], "preview_all.png")
    if not SO:
        bpy.ops.render.render(write_still=True)
    # close-ups
    shots = {"casas": ((-12, -24, 10), (72, 0, 0)), "moinho": ((22, -20, 9), (78, 0, 8)), "props": ((8, -26, 5), (78, 0, 0)), "roda": ((-10, -6, 5), (80, 0, -58)),
             "estrada": ((-12, -38, 8), (58, 0, 0)), "lucarna": ((1, -17, 12), (62, 0, 25)), "praca": ((6, -33, 8), (52, 0, 0)),
             "ruinas": ((-8, -70, 11), (76, 0, 0)), "ruina_perto": ((-17, -58, 9), (70, 0, -20)),
             "estrada_ruina": ((-10, -80, 9), (55, 0, 0))}
    if SO:
        shots = {}
        for o in MODELS:
            if o.name not in SO:
                continue
            x, y = o.location.xy
            loc = Vector((x-13, y-17, 10))
            rot = (Vector((x-2, y, 2.7))-loc).to_track_quat("-Z", "Y").to_euler()
            shots[o.name] = (loc, tuple(math.degrees(a) for a in rot))
    for nm, (loc, rot) in shots.items():
        cam.location = loc; cam.rotation_euler = [math.radians(r) for r in rot]
        scene.render.filepath = os.path.join(sys.argv[sys.argv.index("--render") + 1], f"preview_{nm}.png")
        bpy.ops.render.render(write_still=True)
    print("RENDER OK")
