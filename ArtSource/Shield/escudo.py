"""Escudo proprio do jogador (substitui a malha derivada do SM_Wep_Shield_02 da Synty).

blender.exe -b --python ArtSource/Shield/escudo.py -- [--sem-fbx]

Tambem roda dentro do Blender aberto (MCP): exec com __file__ apontando para este arquivo.
Saidas: Assets/Art/Models/Weapons/SM_Escudo_Latao.fbx, escudo.blend, previa_escudo.png, validacao_escudo.json.

As medidas vem da malha SM_Wep_Shield_02_Enarmes.asset (espaco da malha na Unity: frente +Z, altura +Y),
para o escudo novo entrar no mesmo pivo e nas mesmas poses do ShieldPoseBuilder.cs sem refazer nada:
- alca do punho centrada em x=+0.159, barra de z=-0.100 a -0.058 (BAR_Z=-0.079, BAR_INNER_Z=-0.058);
- alca do cotovelo em x=-0.091, funda (z ate -0.165) para o antebraco passar;
- alcas de y=-0.115 a 0.153 (centro BAR_Y=0.017); contorno de y=-0.583 (ponta) a 0.395 e x=+-0.334.
A geometria e escrita no espaco da Unity e convertida para o Blender por U2B; o FBX desfaz a conversao.
"""
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
try:
    SOURCE = Path(__file__).resolve().parent
except NameError:  # exec pelo MCP sem __file__
    SOURCE = Path(globals()["ESCUDO_DIR"])
ROOT = SOURCE.parents[1]
sys.path.insert(0, str(ROOT / "ArtSource/Personagens"))

import bpy
import bmesh
from mathutils import Vector
import paleta

NOME = "SM_Escudo_Latao"
FBX = ROOT / "Assets/Art/Models/Weapons" / (NOME + ".fbx")

# ---------------- medidas (espaco da Unity, metros) ----------------
TOPO, PONTA, MEIA_LARGURA = 0.395, -0.583, 0.334
INICIO_CURVA = 0.0          # abaixo daqui os lados fecham em arco ate a ponta
ESPESSURA = 0.022           # placa
ALCAS = (                   # (x, z mais fundo) -> barra com 0.042 de espessura
    ("punho", 0.159, -0.100),
    ("cotovelo", -0.091, -0.165),
)
ALCA_Y = (-0.115, 0.153)
ALCA_LARGURA, ALCA_ESPESSURA = 0.036, 0.042
FAIXA = 0.055               # meia largura da faixa central pintada
UMBO = (0.0, 0.04, 0.085)   # x, y, raio da base

CORES = {
    "placa": "metal_medio", "faixa": "tecido_azul", "verso": "couro_escuro",
    "aro": "vermelho_carmim", "rebite": "bronze", "umbo": "vermelho_carmim", "alca": "couro_marrom",
}


def frente(x, y):
    """z da face da frente: curva para os lados e inclinada (topo mais a frente)."""
    return 0.058 + 0.06 * y - 0.40 * x * x


def verso(x, y):
    return frente(x, y) - ESPESSURA


def U2B(x, y, z):
    """Unity (frente +Z, altura +Y, mao esquerda) -> Blender (frente -Y, altura +Z)."""
    return Vector((-x, -z, y))


# ---------------- contorno (sentido anti-horario visto de frente na Unity) ----------------
def meia_largura(y):
    if y >= INICIO_CURVA:
        return MEIA_LARGURA
    t = (INICIO_CURVA - y) / (INICIO_CURVA - PONTA)
    return MEIA_LARGURA * (1 - t * t)


def contorno():
    pts = []
    passos_curva = 9
    ys = [INICIO_CURVA - (INICIO_CURVA - PONTA) * i / passos_curva for i in range(passos_curva + 1)]
    # lado direito (x>0) descendo: topo -> inicio da curva -> ponta
    pts.append((MEIA_LARGURA, TOPO))
    pts.append((MEIA_LARGURA, TOPO / 2))
    for y in ys[:-1]:
        pts.append((meia_largura(y), y))
    pts.append((0.0, PONTA))
    for y in reversed(ys[:-1]):
        pts.append((-meia_largura(y), y))
    pts.append((-MEIA_LARGURA, TOPO / 2))
    pts.append((-MEIA_LARGURA, TOPO))
    for x in (-MEIA_LARGURA / 2, 0.0, MEIA_LARGURA / 2):  # borda de cima
        pts.append((x, TOPO))
    # garante sentido anti-horario
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return pts if area > 0 else pts[::-1]


def deslocar(pts, d):
    """Offset para dentro (d>0) com esquadria."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        e1, e2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
        b = (n1 + n2).normalized()
        out.append(tuple(p1 + b * (d / max(b.dot(n1), 0.35))))
    return out


# ---------------- construcao ----------------
class Malha:
    def __init__(self):
        self.bm = bmesh.new()
        self.cores = {}

    def v(self, x, y, z):
        return self.bm.verts.new(U2B(x, y, z))

    def f(self, vs, cor):
        face = self.bm.faces.new(vs)
        self.cores[face] = cor
        return face


def placa(m):
    pts = contorno()
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in pts])
    for x in (-0.26, -0.17, -FAIXA, FAIXA, 0.17, 0.26):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    for y in (0.25, 0.10, -0.06, -0.20, -0.34, -0.46):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, y, 0), plane_no=(0, 1, 0))
    bm.faces.ensure_lookup_table()
    frente_v = {v: m.v(v.co.x, v.co.y, frente(v.co.x, v.co.y)) for v in bm.verts}
    verso_v = {v: m.v(v.co.x, v.co.y, verso(v.co.x, v.co.y)) for v in bm.verts}
    for f in bm.faces:
        c = f.calc_center_median()
        cor = "faixa" if abs(c.x) < FAIXA else "placa"
        # Unity mao esquerda: o anti-horario no plano xy vira horario visto de +Z; U2B espelha x, entao
        # a ordem original ja aponta a normal para a frente (-Y do Blender). Conferido em validar().
        m.f([frente_v[v] for v in f.verts], cor)
        m.f([verso_v[v] for v in reversed(f.verts)], "verso")
    for e in bm.edges:
        if e.is_boundary:
            a, b = e.verts
            lf = e.link_faces[0]
            # mantem a ordem da borda igual a da face para a lateral apontar para fora
            i = list(lf.verts).index(a)
            if lf.verts[(i + 1) % len(lf.verts)] != b:
                a, b = b, a
            m.f([frente_v[b], frente_v[a], verso_v[a], verso_v[b]], "verso")
    bm.free()


def aro(m):
    """Moldura em U abracando a borda da placa."""
    pts = contorno()
    fora, dentro = deslocar(pts, -0.006), deslocar(pts, 0.030)
    aneis = []
    for (xo, yo), (xi, yi) in zip(fora, dentro):
        aneis.append((
            m.v(xo, yo, frente(xo, yo) + 0.006),
            m.v(xi, yi, frente(xi, yi) + 0.009),
            m.v(xi, yi, verso(xi, yi) - 0.005),
            m.v(xo, yo, verso(xo, yo) - 0.005),
        ))
    n = len(aneis)
    for i in range(n):
        a, b = aneis[i], aneis[(i + 1) % n]
        for k in range(4):
            m.f([a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]], "aro")
    return dentro


def rebites(m):
    pts = deslocar(contorno(), 0.014)
    # distribui por comprimento
    seg = [(Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])) for i in range(len(pts))]
    total = sum((b - a).length for a, b in seg)
    alvos = [total * (i + 0.5) / 16 for i in range(16)]
    acum, lugares = 0.0, []
    for a, b in seg:
        L = (b - a).length
        while alvos and alvos[0] <= acum + L:
            lugares.append(a.lerp(b, (alvos.pop(0) - acum) / L))
        acum += L
    for p in lugares:
        r, z0 = 0.011, frente(p.x, p.y) + 0.009
        base = [m.v(p.x + r * math.cos(a), p.y + r * math.sin(a), z0)
                for a in (math.pi / 4 + k * math.pi / 2 for k in range(4))]
        topo = m.v(p.x, p.y, z0 + 0.009)
        for k in range(4):
            m.f([base[k], base[(k + 1) % 4], topo], "rebite")
    return len(lugares)


def umbo(m):
    cx, cy, r = UMBO
    z = frente(cx, cy)
    aneis = [(r, z - 0.004), (r * 0.78, z + 0.026), (r * 0.40, z + 0.044)]
    lados = 8
    rings = []
    for rr, zz in aneis:
        rings.append([m.v(cx + rr * math.cos(a), cy + rr * math.sin(a), zz)
                      for a in (math.pi / lados + k * 2 * math.pi / lados for k in range(lados))])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(lados):
            m.f([r0[k], r0[(k + 1) % lados], r1[(k + 1) % lados], r1[k]], "umbo")
    m.f(rings[-1], "umbo")


def alca(m, x, z_fundo):
    """Alca de couro em U: pontas presas no verso, barra reta na profundidade da alca original."""
    y0, y1 = ALCA_Y
    zc = z_fundo + ALCA_ESPESSURA / 2
    caminho = [  # (y, z do centro, espessura)
        (y0 + 0.004, verso(x, y0) - 0.004, 0.020),
        (y0 + 0.034, zc, ALCA_ESPESSURA),
        (y1 - 0.034, zc, ALCA_ESPESSURA),
        (y1 - 0.004, verso(x, y1) - 0.004, 0.020),
    ]
    secoes = []
    for i, (y, zz, th) in enumerate(caminho):
        a = caminho[max(i - 1, 0)]
        b = caminho[min(i + 1, len(caminho) - 1)]
        t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        nrm = Vector((-t.y, t.x))           # perpendicular no plano yz
        if nrm.y > 0:                       # aponta para fora (-z: longe da placa)
            nrm = -nrm
        h = ALCA_LARGURA / 2
        o, d = nrm * (th / 2), -nrm * (th / 2)
        secoes.append([
            m.v(x - h, y + o.x, zz + o.y), m.v(x + h, y + o.x, zz + o.y),
            m.v(x + h, y + d.x, zz + d.y), m.v(x - h, y + d.x, zz + d.y),
        ])
    for s0, s1 in zip(secoes, secoes[1:]):
        for k in range(4):
            m.f([s0[k], s1[k], s1[(k + 1) % 4], s0[(k + 1) % 4]], "alca")
    m.f(secoes[0][::-1], "alca")
    m.f(secoes[-1], "alca")


def construir():
    for o in [o for o in bpy.data.objects if o.name.startswith(NOME)]:
        bpy.data.objects.remove(o, do_unlink=True)
    m = Malha()
    placa(m)
    aro(m)
    n_rebites = rebites(m)
    umbo(m)
    for _, x, z in ALCAS:
        alca(m, x, z)
    # U2B espelha um eixo (mao esquerda -> direita): em vez de acertar a ordem peca a peca,
    # recalcula as normais para fora em cada ilha (todas fechadas ou rasas o bastante).
    bmesh.ops.recalc_face_normals(m.bm, faces=m.bm.faces[:])
    m.bm.normal_update()
    # pinta antes de triangular (os tris herdam a cor da face)
    mesh = bpy.data.meshes.new(NOME)
    uv = m.bm.loops.layers.uv.new("UVMap")
    for face, cor in m.cores.items():
        face.smooth = False
        for loop in face.loops:
            loop[uv].uv = paleta.uv_da_cor(CORES[cor])
    bmesh.ops.triangulate(m.bm, faces=m.bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    m.bm.to_mesh(mesh)
    m.bm.free()
    mesh.materials.append(paleta.material())
    obj = bpy.data.objects.new(NOME, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj, n_rebites


# ---------------- validacao ----------------
def unity_pts(obj):
    return [(-v.co.x, v.co.z, -v.co.y) for v in obj.data.vertices]


def validar(obj):
    me = obj.data
    me.calc_loop_triangles()
    tris = len(me.loop_triangles)
    P = unity_pts(obj)
    xs, ys, zs = zip(*P)
    # normal das faces da frente da placa deve apontar para +Z da Unity (-Y do Blender)
    uv = me.uv_layers["UVMap"].data
    cor_placa = paleta.uv_da_cor(CORES["placa"])
    frente_ok = [p.normal.y < 0 for p in me.polygons
                 if tuple(round(c, 4) for c in uv[p.loop_start].uv) == tuple(round(c, 4) for c in cor_placa)]

    def ilha_alca(x):
        sel = [p for p in P if abs(p[0] - x) <= ALCA_LARGURA / 2 + 1e-4 and p[2] < verso(p[0], p[1]) - 0.01]
        return {"x": round(sum(p[0] for p in sel) / len(sel), 3), "z_min": round(min(p[2] for p in sel), 3),
                "y": [round(min(p[1] for p in sel), 3), round(max(p[1] for p in sel), 3)]}

    dados = {
        "triangulos": tris,
        "x": [round(min(xs), 3), round(max(xs), 3)],
        "y": [round(min(ys), 3), round(max(ys), 3)],
        "z": [round(min(zs), 3), round(max(zs), 3)],
        "alcas": {nome: ilha_alca(x) for nome, x, _ in ALCAS},
        "frente_para_mais_z": all(frente_ok) and len(frente_ok) > 0,
        "materiais": [m.name for m in me.materials],
    }
    assert 500 <= tris <= 1100, f"orcamento: {tris} triangulos"
    assert abs(dados["y"][0] - PONTA) < 0.01 and abs(dados["y"][1] - TOPO) < 0.02, dados
    assert abs(dados["x"][1] - MEIA_LARGURA) < 0.02, dados
    for nome, x, z in ALCAS:
        a = dados["alcas"][nome]
        assert abs(a["x"] - x) < 0.005 and abs(a["z_min"] - z) < 0.006, (nome, a)
    assert dados["frente_para_mais_z"], "faces da frente invertidas"
    assert len(me.materials) == 1 and me.materials[0].name.split(".")[0] == "M_Personagens"
    return dados


def previa(obj, path):
    original = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    cena = bpy.data.scenes.new("Previa_Escudo")
    if bpy.context.window:
        bpy.context.window.scene = cena
    copias = []
    for nome, x, ang in (("Frente", -0.85, 0), ("Costas", 0.0, math.pi), ("Perfil", 0.70, -math.pi / 2)):
        c = bpy.data.objects.new(nome, obj.data)
        cena.collection.objects.link(c)
        c.location.x, c.rotation_euler.z = x, ang
        copias.append(c)
    cam_d = bpy.data.cameras.new("Camera_Previa_Escudo")
    cam = bpy.data.objects.new("Camera_Previa_Escudo", cam_d)
    cena.collection.objects.link(cam)
    cam.location = (-0.07, -5, -0.09)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam_d.type, cam_d.ortho_scale = "ORTHO", 2.3
    cena.camera = cam
    r = cena.render
    r.engine = "BLENDER_WORKBENCH"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1600, 900, 100
    r.image_settings.file_format = "PNG"
    r.filepath = str(path)
    s = cena.display.shading
    s.light, s.color_type = "STUDIO", "TEXTURE"
    s.studiolight_rotate_z = math.radians(20)
    s.show_shadows = s.show_cavity = True
    s.cavity_type = "WORLD"
    s.show_specular_highlight = False
    s.background_type = "WORLD"
    mundo = bpy.data.worlds.new("Fundo_Previa_Escudo")
    mundo.color = (.035, .045, .065)
    cena.world = mundo
    cena.view_settings.view_transform = "Standard"
    try:
        with bpy.context.temp_override(scene=cena):
            bpy.ops.render.render(write_still=True, scene=cena.name)
    finally:
        if bpy.context.window:
            bpy.context.window.scene = original
        for c in copias + [cam]:
            bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.scenes.remove(cena)
        bpy.data.cameras.remove(cam_d)
        bpy.data.worlds.remove(mundo)


def exportar(obj):
    FBX.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(FBX), use_selection=True, object_types={"MESH"},
        global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=True,
        bake_anim=False, use_mesh_modifiers=False, mesh_smooth_type="OFF",
        path_mode="STRIP", embed_textures=False)
    assert FBX.is_file() and FBX.stat().st_size > 1000


def main(gerar_fbx=True, salvar=True):
    obj, n_rebites = construir()
    dados = validar(obj)
    dados["rebites"] = n_rebites
    if gerar_fbx:
        exportar(obj)
        dados["fbx"] = str(FBX.relative_to(ROOT)).replace("\\", "/")
    (SOURCE / "validacao_escudo.json").write_text(json.dumps(dados, indent=2), encoding="utf-8")
    if salvar:
        previa(obj, SOURCE / "previa_escudo.png")
        bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "escudo.blend"), copy=True)
    print(json.dumps(dados))
    return obj, dados


if __name__ == "__main__" and bpy.app.background:
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    main(gerar_fbx="--sem-fbx" not in args)
