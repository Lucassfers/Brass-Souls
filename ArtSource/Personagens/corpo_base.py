"""Gera um corpo estilizado de 1800-2200 triangulos e previa de frente/perfil.

Na raiz do projeto (PowerShell):
& 'D:/Steam/steamapps/common/Blender/blender.exe' -b --factory-startup --python-exit-code 1 --python ArtSource/Personagens/corpo_base.py -- --saida Assets/Art/Personagens/Modelos/SM_Corpo_Base.fbx

--factory-startup funciona: o script localiza e habilita a extensao MPFB
instalada. Config, logs e cache ficam em .boss/blender_tmp, sem salvar
preferencias. Nao instala nem baixa recursos. Pose de descanso: A, bracos
a 40 graus abaixo da horizontal. Unidade: metro; frente: -Y.
Modificadores geometricos sao aplicados; Armature permanece para o skinning.
Retopologia regional de oito lados precede o Data Transfer dos pesos MPFB.
Cabeca simples, luvas com polegares separados e botas sem dedos geometricos.
O script valida altura, triangulos, costuras, ossos, pesos e ausencia de shape keys.
Na Unity: Rig > Humanoid > Create From This Model > Apply > Configure.
"""

import argparse
import math
import os
from pathlib import Path
import shutil
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).resolve().parent
MODULE = "bl_ext.blender_org.mpfb"
HEIGHT = 1.80
TARGET_TRIANGLES = 2000
SKIN = (0.57, 0.34, 0.22, 1.0)


def active(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def enable_mpfb():
    # Resolve a instalacao antes de redirecionar os dados de usuario.
    repos = bpy.context.preferences.extensions.repos
    candidates = [Path(r.directory) for r in repos if r.module == "blender_org"]
    version = f"{bpy.app.version[0]}.{bpy.app.version[1]}"
    candidates.append(Path(os.environ.get("APPDATA", "")) /
                      "Blender Foundation" / "Blender" / version /
                      "extensions" / "blender_org")
    install = next((p for p in candidates if (p / "mpfb/services/humanservice.py").is_file()), None)
    if install is None:
        raise RuntimeError("Extensao MPFB instalada nao encontrada: " + str(candidates))
    temporary = ROOT / ".boss/blender_tmp"
    if shutil.disk_usage(ROOT).free < 512 * 1024 * 1024:
        raise RuntimeError("Sao necessarios 512 MiB livres para gerar os arquivos.")
    temporary.mkdir(parents=True, exist_ok=True)
    os.environ["BLENDER_USER_RESOURCES"] = str(temporary)
    os.environ["BLENDER_USER_CONFIG"] = str(temporary / "config")
    os.environ["BLENDER_USER_EXTENSIONS"] = str(temporary / "extensions")
    sys.dont_write_bytecode = True
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.filepaths.temporary_directory = str(temporary)
    bpy.context.preferences.filepaths.save_version = 0
    repo = next((r for r in repos if r.module == "blender_org"), None)
    if repo is None:
        repo = repos.new(name="blender.org", module="blender_org", custom_directory=str(install))
    repo.use_custom_directory = True
    repo.custom_directory = str(install)
    repo.enabled = True
    bpy.ops.preferences.addon_enable(module=MODULE)
    if MODULE not in bpy.context.preferences.addons:
        raise RuntimeError("Nao foi possivel habilitar " + MODULE)
    print("MPFB:", install / "mpfb", flush=True)


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def stylize(body, targets):
    # Calibra cada target pela variacao real de sua extensao, em metros.
    folder = Path(sys.modules[MODULE].__file__).parent / "data/targets"
    requests = [("torso/measure-shoulder-dist-incr", 0, 0.06)]
    requests += [(f"head/head-scale-{axis}-incr", index, 0.08)
                 for axis, index in (("horiz", 0), ("depth", 1), ("vert", 2))]
    for side in ("l", "r"):
        requests.append((f"hands/{side}-hand-scale-incr", 0, 0.10))
        for region, part in (("arms", "lowerarm"), ("legs", "lowerleg")):
            for axis, index in (("horiz", 0), ("depth", 1)):
                requests.append((f"{region}/{side}-{part}-scale-{axis}-incr", index, 0.05))
    for name, axis, increase in requests:
        path = folder / (name + ".target.gz")
        if not path.is_file():
            raise RuntimeError("Target de proporcao ausente: " + str(path))
        key = targets.load_target(body, str(path), weight=0)
        basis = body.data.shape_keys.reference_key
        indices = [i for i, p in enumerate(key.data)
                   if (p.co - basis.data[i].co).length > 1e-7]
        before = [basis.data[i].co[axis] for i in indices]
        after = [key.data[i].co[axis] for i in indices]
        extent = max(before) - min(before)
        delta = max(after) - min(after) - extent
        if delta <= 1e-7:
            raise RuntimeError("Target nao aumenta a extensao: " + name)
        key.value = increase * extent / delta
        targets.bake_targets(body)


def rest_pose(body, arm, rig_service):
    # A rotacao em coordenadas do objeto evita depender do roll dos ossos.
    for side, sign in (("l", 1), ("r", -1)):
        for part in ("upperarm", "lowerarm", "hand"):
            bone = arm.pose.bones[f"{part}_{side}"]
            bpy.context.view_layer.update()
            direction = Vector((sign * math.cos(math.radians(40)), 0,
                                -math.sin(math.radians(40))))
            rotation = (bone.tail - bone.head).normalized().rotation_difference(direction)
            matrix = bone.matrix.copy()
            pivot = matrix.translation.copy()
            bone.matrix = Matrix.Translation(pivot) @ rotation.to_matrix().to_4x4() @ Matrix.Translation(-pivot) @ matrix
            bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    rig_service.apply_pose_as_rest_pose(arm)


def rename_bones(body, arm):
    names = {"pelvis": "Hips", "spine_01": "Spine", "spine_02": "Chest",
             "spine_03": "UpperChest", "neck_01": "Neck", "head": "Head"}
    for side, label in (("l", "Left"), ("r", "Right")):
        for old, new in (("clavicle", "Shoulder"), ("upperarm", "UpperArm"),
                         ("lowerarm", "LowerArm"), ("hand", "Hand"),
                         ("thigh", "UpperLeg"), ("calf", "LowerLeg"),
                         ("foot", "Foot"), ("ball", "Toes")):
            names[f"{old}_{side}"] = label + new
        for old, new in (("thumb", "Thumb"), ("index", "Index"),
                         ("middle", "Middle"), ("ring", "Ring"), ("pinky", "Little")):
            for index, segment in enumerate(("Proximal", "Intermediate", "Distal"), 1):
                names[f"{old}_{index:02}_{side}"] = label + new + segment
    for old, new in names.items():
        group = body.vertex_groups.get(old)
        if group:
            group.name = new
        arm.data.bones[old].name = new
    active(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    arm.data.edit_bones.remove(arm.data.edit_bones["Root"])
    bpy.ops.object.mode_set(mode="OBJECT")
    for bone in arm.data.bones:
        bone.use_deform = True
    for group in list(body.vertex_groups):
        if group.name not in arm.data.bones:
            body.vertex_groups.remove(group)


def triangle_count(mesh):
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


REGIONS = ("cabeca", "tronco", "bracos", "maos", "pernas", "pes")


def mesh_object(name, vertices, faces, regions):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    attr = mesh.attributes.new("regiao", "INT", "FACE")
    for value, region in zip(attr.data, regions):
        value.value = region
    return obj


class Retopology:
    """Primitivas de oito lados com contornos compartilhados, sem pecas sobrepostas."""

    def __init__(self, source):
        self.vertices, self.faces, self.regions = [], [], []
        source.data.calc_loop_triangles()
        self.surface = BVHTree.FromPolygons(
            [v.co for v in source.data.vertices],
            [t.vertices for t in source.data.loop_triangles], all_triangles=True)

    def vertex(self, point):
        self.vertices.append(Vector(point))
        return len(self.vertices) - 1

    def face(self, indices, region):
        self.faces.append(tuple(indices))
        self.regions.append(region)

    def ring(self, points):
        return [self.vertex(p) for p in points]

    def project(self, center, offset):
        # Shrinkwrap por projecao radial sobre o MPFB. Limites preservam os
        # planos da primitiva e impedem capturar o membro vizinho na axila.
        radius = offset.length
        direction = offset.normalized()
        hit, _, _, _ = self.surface.ray_cast(
            center + direction * radius * 1.6, -direction, radius * 1.6)
        if hit is None:
            return center + offset
        distance = max(radius * .8, min(radius * 1.2, (hit-center).dot(direction)))
        return center + direction * (radius * .4 + distance * .6)

    def ellipse(self, center, u, v, width, depth, project=True, sides=8):
        points = []
        for i in range(sides):
            angle = 2 * math.pi * i / sides
            offset = u * (width * math.sin(angle)) + v * (depth * math.cos(angle))
            points.append(self.project(center, offset) if project else center + offset)
        return self.ring(points)

    def bridge(self, a, b, region, align=False):
        assert len(a) == len(b)
        if align:
            variants = []
            for loop in (b, list(reversed(b))):
                variants.extend(loop[i:]+loop[:i] for i in range(len(loop)))
            b = min(variants, key=lambda loop: sum(
                (self.vertices[x]-self.vertices[y]).length_squared for x,y in zip(a,loop)))
        for i in range(len(a)):
            j = (i+1) % len(a)
            self.face((a[i], a[j], b[j], b[i]), region)
        return b

    def cap(self, ring, region):
        # Leque simetrico quando a tampa cruza o plano X=0.
        center = self.vertex(sum((self.vertices[i] for i in ring), Vector()) / len(ring))
        for i in range(len(ring)):
            self.face((ring[i], ring[(i+1) % len(ring)], center), region)

    def mirrored_object(self):
        # O tronco/cabeca usam aneis completos; os membros sao construidos
        # apenas em +X. Recorta a metade vazia e solda a copia exata em -X.
        obj = mesh_object("SM_Corpo_Base_Retopo", self.vertices, self.faces, self.regions)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                              dist=1e-7, plane_co=(0,0,0), plane_no=(1,0,0),
                              clear_inner=True, clear_outer=False)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        for vert in bm.verts:
            if abs(vert.co.x) < 1e-6:
                vert.co.x = 0
        bm.to_mesh(obj.data)
        bm.free()
        active(obj)
        mirror = obj.modifiers.new("Simetria_X_Soldada", "MIRROR")
        mirror.use_clip = True
        mirror.use_mirror_merge = True
        mirror.merge_threshold = 1e-6
        bpy.ops.object.modifier_apply(modifier=mirror.name)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="FIXED")
        bm.to_mesh(obj.data)
        bm.free()
        return obj


def transfer_weights(obj, source):
    # Data Transfer: interpolacao baricentrica na face mais proxima do MPFB
    # de alta resolucao, sem substituir pesos das luvas por pesos artificiais.
    for group in source.vertex_groups:
        obj.vertex_groups.new(name=group.name)
    active(obj)
    transfer = obj.modifiers.new("Pesos_MPFB_Face_Interpolada", "DATA_TRANSFER")
    transfer.object = source
    transfer.use_vert_data = True
    transfer.data_types_verts = {"VGROUP_WEIGHTS"}
    transfer.vert_mapping = "POLYINTERP_NEAREST"
    transfer.layers_vgroup_select_src = "ALL"
    transfer.layers_vgroup_select_dst = "NAME"
    transfer.mix_mode = "REPLACE"
    bpy.ops.object.modifier_apply(modifier=transfer.name)


def simplify(source, arm):
    topo = Retopology(source)
    bones = arm.data.bones
    # Coordenadas em metros no espaco do MPFB, antes de fit_height().
    # Oito planos por secao; mais lacos nas articulacoes e nas transicoes
    # peitoral/costelas/cintura, em vez de diagonais longas de decimation.
    sections = (
        (.080,.202,.112), (.105,.200,.114), (.135,.190,.112),
        (.165,.177,.108), (.195,.166,.102), (.225,.155,.098),
        (.255,.149,.097), (.285,.151,.101), (.315,.159,.109),
        (.345,.170,.117), (.365,.181,.125), (.380,.192,.131),
        (.395,.197,.134), (.410,.202,.136), (.420,.206,.136),
        (.430,.208,.133), (.440,.210,.130), (.520,.210,.121),
        (.600,.188,.094), (.620,.150,.080), (.640,.101,.068),
        (.655,.063,.057), (.670,.048,.050), (.690,.045,.048))
    torso = []
    for z, width, depth in sections:
        center = Vector((0, -.014, z))
        ring = topo.ellipse(center, Vector((1,0,0)), Vector((0,-1,0)),
                            width, depth, project=False)
        # Garante tambem o eixo central perfeitamente plano antes do espelho.
        for i in (0,4):
            topo.vertices[ring[i]].x = 0
        torso.append(ring)
    # Janela 2x2 para o ombro: o contorno possui exatamente oito vertices.
    shoulder_row = 16
    for row in range(len(torso)-1):
        for col in range(8):
            if shoulder_row <= row < shoulder_row+2 and col in (1,2):
                continue
            topo.face((torso[row][col], torso[row][(col+1)%8],
                       torso[row+1][(col+1)%8], torso[row+1][col]), 1)
    shoulder = [torso[r][c] for r,c in (
        (16,1),(16,2),(16,3),(17,3),(18,3),(18,2),(18,1),(17,1))]

    # Cabeca oval fechada, com queixo, maxilar e nariz na propria superficie.
    previous = torso[-1]
    head_sections = (
        (.704,.060,.068,-.045,0), (.720,.078,.077,-.043,0),
        (.742,.087,.086,-.039,0), (.762,.092,.090,-.037,.008),
        (.783,.094,.091,-.035,.018), (.803,.095,.092,-.032,.008),
        (.826,.094,.094,-.029,0), (.850,.091,.092,-.026,0),
        (.878,.082,.084,-.024,0), (.902,.062,.065,-.023,0),
        (.919,.035,.038,-.023,0))
    for z, width, depth, cy, nose in head_sections:
        ring = topo.ellipse(Vector((0,cy,z)), Vector((1,0,0)),
                            Vector((0,-1,0)), width, depth, project=False)
        topo.vertices[ring[0]].y -= nose
        topo.bridge(previous, ring, 0)
        previous = ring
    top = topo.vertex((0,-.023,.9281))
    for i in range(8):
        topo.face((previous[i],previous[(i+1)%8],top), 0)

    # Braco: seccoes alinhadas ao rig em A, com deltoide, biceps e antebraco.
    shoulder_center = bones["LeftUpperArm"].head_local.copy()
    elbow = bones["LeftLowerArm"].head_local.copy()
    wrist = bones["LeftHand"].head_local.copy()
    axis = (wrist-shoulder_center).normalized()
    across = Vector((0,1,0))
    normal = axis.cross(across).normalized()
    previous = shoulder
    arm_sections = [(shoulder_center.lerp(elbow,t), w,d) for t,w,d in (
        (.25,.072,.080),(.34,.077,.083),(.44,.075,.080),
        (.54,.070,.076),(.66,.063,.070),(.80,.054,.058),
        (.93,.046,.049),(1,.044,.047))]
    arm_sections += [(elbow.lerp(wrist,t),w,d) for t,w,d in (
        (.06,.046,.048),(.16,.053,.055),(.30,.058,.058),
        (.46,.054,.053),(.63,.045,.045),(.78,.035,.036),
        (.92,.027,.029),(1,.025,.026))]
    for center, width, depth in arm_sections:
        ring = topo.ellipse(center, across, normal, width, depth)
        topo.bridge(previous, ring, 2, align=True)
        previous = ring

    # Luva: um bloco largo para os quatro dedos, dobrado suavemente na ponta.
    fingers = ("Index","Middle","Ring","Little")
    knuckle = sum((bones["Left"+f+"Proximal"].head_local for f in fingers), Vector()) / 4
    tip = sum((bones["Left"+f+"Distal"].tail_local for f in fingers), Vector()) / 4
    palm_axis = (knuckle-wrist).normalized()
    # Giro moderado da secao deixa o bloco dos dedos legivel de frente,
    # preservando o eixo da mao e o esqueleto de referencia.
    palm_across = (across*.574 + palm_axis.cross(across).normalized()*.819).normalized()
    palm_normal = palm_axis.cross(palm_across).normalized()
    palm_length = (knuckle-wrist).length
    full = (tip-wrist).dot(palm_axis)
    glove = [previous]
    for distance, width, thickness, bend in (
        (palm_length*.52,.045,.025,0), (palm_length,.050,.024,.003),
        (full,.041,.018,.020)):
        glove.append(topo.ellipse(wrist+palm_axis*distance-palm_normal*bend,
                                  palm_across,palm_normal,width,thickness,project=False))
    # O primeiro anel do punho ja usa a mesma ordem angular da palma.
    for row in range(3):
        for col in range(8):
            if row == 0 and col == 5:
                continue  # abertura ligada ao polegar, sem tampa interna
            topo.face((glove[row][col],glove[row][(col+1)%8],
                       glove[row+1][(col+1)%8],glove[row+1][col]),3)
    topo.cap(glove[-1],3)
    previous = [glove[0][5],glove[0][6],glove[1][6],glove[1][5]]
    thumb_end = bones["LeftThumbDistal"].tail_local.copy()
    thumb_base = sum((topo.vertices[i] for i in previous),Vector())/4
    thumb_axis = (thumb_end-thumb_base).normalized()
    thumb_u = thumb_axis.cross(palm_normal).normalized()
    thumb_v = thumb_axis.cross(thumb_u).normalized()
    for t,radius in ((.38,.022),(.72,.018),(1,.012)):
        ring = topo.ellipse(thumb_base.lerp(thumb_end,t),thumb_u,thumb_v,
                            radius,radius,project=False,sides=4)
        topo.bridge(previous,ring,3,align=True)
        previous=ring
    topo.cap(previous,3)

    # Quadril em Y: a borda inferior do tronco e a costura do entrepernas
    # formam o anel da coxa. O espelho compartilha a mesma costura central.
    bottom = torso[0]
    crotch = [topo.vertex((0,y,z)) for y,z in ((.062,.035),(0,.013),(-.074,.035))]
    previous = bottom[:5] + crotch
    hip = bones["LeftUpperLeg"].head_local.copy()
    knee = bones["LeftLowerLeg"].head_local.copy()
    ankle = bones["LeftFoot"].head_local.copy()
    leg_sections = [(hip.lerp(knee,t),w,d) for t,w,d in (
        (.14,.090,.102),(.20,.096,.108),(.27,.099,.110),
        (.34,.097,.108),(.46,.092,.103),(.59,.084,.093),
        (.73,.073,.081),(.86,.061,.066),(.95,.055,.057),(1,.053,.055))]
    leg_sections += [(knee.lerp(ankle,t),w,d) for t,w,d in (
        (.05,.054,.057),(.12,.059,.066),(.22,.066,.080),
        (.34,.069,.085),(.47,.065,.080),(.60,.056,.068),
        (.73,.046,.056),(.84,.038,.046),(.94,.034,.039),(1,.034,.037))]
    for center,width,depth in leg_sections:
        ring=topo.ellipse(center,Vector((1,0,0)),Vector((0,-1,0)),width,depth)
        topo.bridge(previous,ring,4,align=True)
        previous=ring

    # O pe continua o anel do tornozelo. Nao ha tampas ou objetos entre eles.
    sole=min(v.co.z for v in source.data.vertices)
    for z,cy,width,depth in (
        (ankle.z-.022,ankle.y-.027,.047,.078),
        (sole+.048,-.080,.059,.129),
        (sole+.014,-.080,.060,.131),
        (sole,-.080,.057,.128)):
        ring=topo.ellipse(Vector((ankle.x,cy,z)),Vector((1,0,0)),
                          Vector((0,-1,0)),width,depth,project=False)
        topo.bridge(previous,ring,5,align=True)
        previous=ring
    topo.cap(previous,5)

    body=topo.mirrored_object()
    transfer_weights(body,source)
    bpy.data.objects.remove(source,do_unlink=True)
    body.name=body.data.name="SM_Corpo_Base"
    body.parent=arm
    for polygon in body.data.polygons:
        polygon.use_smooth=False
    return body


def clean_weights(body, arm):
    for vertex in body.data.vertices:
        weights = sorted(((g.group, g.weight) for g in vertex.groups if g.weight > 1e-5),
                         key=lambda pair: (-pair[1], pair[0]))[:4]
        if not weights:
            raise RuntimeError(f"Vertice sem peso: {vertex.index}")
        for assignment in list(vertex.groups):
            body.vertex_groups[assignment.group].remove([vertex.index])
        total = sum(weight for _, weight in weights)
        for group, weight in weights:
            body.vertex_groups[group].add([vertex.index], weight / total, "REPLACE")
    # Somente o modificador necessario a deformacao permanece no arquivo.
    skin = body.modifiers.new("Pele", "ARMATURE")
    skin.object = arm
    skin.use_deform_preserve_volume = False


def fit_height(body, arm):
    minimum = min(v.co.z for v in body.data.vertices)
    maximum = max(v.co.z for v in body.data.vertices)
    transform = Matrix.Scale(HEIGHT / (maximum - minimum), 4) @ Matrix.Translation((0, 0, -minimum))
    body.data.transform(transform)
    arm.data.transform(transform)
    body.data.update()
    arm.update_tag()
    # Atualiza as matrizes de repouso antes de o FBX capturar os bind poses.
    bpy.context.view_layer.update()


def validate(body, arm):
    count = triangle_count(body.data)
    low = min(v.co.z for v in body.data.vertices)
    high = max(v.co.z for v in body.data.vertices)
    assert TARGET_TRIANGLES-200 <= count <= TARGET_TRIANGLES+200, f"Triangulos fora do alvo: {count}"
    assert abs(high - low - HEIGHT) < 0.001 and abs(low) < 1e-5
    assert body.data.shape_keys is None
    assert len(body.data.materials) == 1
    assert all(not p.use_smooth for p in body.data.polygons)
    assert len(body.modifiers) == 1 and body.modifiers[0].type == "ARMATURE"
    required = {"Hips", "Spine", "Chest", "Neck", "Head"}
    for side in ("Left", "Right"):
        required.update(side + part for part in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot"))
    assert required.issubset(arm.data.bones.keys()), "Esqueleto Humanoid incompleto"
    for v in body.data.vertices:
        assert 1 <= len(v.groups) <= 4
        assert abs(sum(g.weight for g in v.groups) - 1) < 1e-5
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bad = [e for e in bm.edges if not e.is_manifold]
    assert not bad, f"Costura aberta ou nao manifold: {len(bad)} arestas"
    assert all(v.is_manifold for v in bm.verts), "Vertice nao manifold"
    remaining = set(bm.verts)
    components = 0
    while remaining:
        components += 1
        pending = [remaining.pop()]
        while pending:
            for edge in pending.pop().link_edges:
                for vertex in edge.verts:
                    if vertex in remaining:
                        remaining.remove(vertex)
                        pending.append(vertex)
    assert components == 1, f"Partes soltas: {components}"
    assert len(bm.verts)-len(bm.edges)+len(bm.faces) == 2, "Superficie com furo/alca"
    assert all(f.calc_area() > 1e-10 for f in bm.faces), "Face degenerada"
    bm.free()
    tree = KDTree(len(body.data.vertices))
    for vertex in body.data.vertices:
        tree.insert(vertex.co, vertex.index)
    tree.balance()
    symmetry = max(tree.find(Vector((-v.co.x,v.co.y,v.co.z)))[2]
                   for v in body.data.vertices)
    assert symmetry < .01, f"Assimetria em X: {symmetry:.6f} m"
    triangles = [tuple(t.vertices) for t in body.data.loop_triangles]
    surface = BVHTree.FromPolygons([v.co for v in body.data.vertices], triangles,
                                   all_triangles=True, epsilon=1e-7)
    intersections = [(a,b) for a,b in surface.overlap(surface)
                     if a < b and not set(triangles[a]).intersection(triangles[b])]
    assert not intersections, f"Faces nao adjacentes cruzadas: {len(intersections)}"
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        assert len(mesh.vertices) == len(body.data.vertices)
        assert max((v.co - body.data.vertices[v.index].co).length for v in mesh.vertices) < 1e-5, "Skinning desloca a malha em repouso"
    finally:
        evaluated.to_mesh_clear()
    print(f"Triangulos: {count}; altura: {high-low:.6f} m; sola: {low:.6f} m", flush=True)
    print(f"Partes soltas: {components}; erro maximo de simetria X: {symmetry:.9f} m; manifold: sim", flush=True)
    regions = body.data.attributes["regiao"]
    counts = [sum(regions.data[p.index].value == i for p in body.data.polygons)
              for i in range(len(REGIONS))]
    assert 150 <= counts[0] <= 220, f"Orcamento da cabeca: {counts[0]}"
    assert 350 <= counts[1] <= 450, f"Orcamento do tronco: {counts[1]}"
    assert 60 <= counts[3] // 2 <= 90, f"Orcamento por mao: {counts[3] // 2}"
    for index, name in enumerate(REGIONS):
        print(f"  {name}: {counts[index]} triangulos", flush=True)
    print(f"  por mao: {counts[3] // 2}; faces nao adjacentes cruzadas: {len(intersections)}", flush=True)
    print("Pose de descanso: A (40 graus abaixo da horizontal); frente: -Y", flush=True)
    print(f"Ossos ({len(arm.data.bones)}), nome <- pai:", flush=True)
    for bone in arm.data.bones:
        print(f"  {bone.name} <- {bone.parent.name if bone.parent else '(raiz)'}", flush=True)


def preview(body, path):
    original = bpy.context.window.scene
    scene = bpy.data.scenes.new("Previa")
    bpy.context.window.scene = scene
    copies = []
    for name, x, angle in (("Frente", -0.48, 0), ("Perfil", 0.68, math.pi / 2)):
        obj = bpy.data.objects.new(name, body.data)
        scene.collection.objects.link(obj)
        obj.location.x = x
        obj.rotation_euler.z = angle
        copies.append(obj)
    camera_data = bpy.data.cameras.new("Camera_Previa")
    camera = bpy.data.objects.new("Camera_Previa", camera_data)
    scene.collection.objects.link(camera)
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in copies for corner in obj.bound_box]
    x_min, x_max = min(p.x for p in points), max(p.x for p in points)
    z_min, z_max = min(p.z for p in points), max(p.z for p in points)
    camera.location = ((x_min + x_max) / 2, -7, (z_min + z_max) / 2)
    camera.rotation_euler = (math.pi / 2, 0, 0)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = max(x_max - x_min, z_max - z_min) * 1.14
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(path)
    shade = scene.display.shading
    shade.light = "STUDIO"
    shade.studiolight_rotate_z = math.radians(25)
    shade.color_type = "MATERIAL"
    shade.show_shadows = True
    shade.show_cavity = True
    shade.cavity_type = "WORLD"
    shade.cavity_ridge_factor = 0.65
    shade.cavity_valley_factor = 0.8
    shade.show_specular_highlight = False
    shade.background_type = "WORLD"
    shade.background_color = (0.045, 0.055, 0.07)
    scene.world = bpy.data.worlds.new("Fundo_Previa")
    scene.world.color = (0.045, 0.055, 0.07)
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = False
    bpy.ops.render.render(write_still=True)
    bpy.context.window.scene = original
    for obj in copies + [camera]:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.scenes.remove(scene)
    bpy.data.cameras.remove(camera_data)


def export_fbx(body, arm, output):
    """Exportacao compartilhada: metros, Humanoid, sem animacao ou ossos extras."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    active(body)
    arm.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=str(output), use_selection=True, object_types={"ARMATURE", "MESH"},
        global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=False,
        add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
        use_armature_deform_only=True, armature_nodetype="NULL", bake_anim=False,
        use_mesh_modifiers=False, mesh_smooth_type="OFF", path_mode="STRIP", embed_textures=False)
    assert output.is_file() and output.stat().st_size > 1000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=ROOT / "Assets/Art/Personagens/Modelos/SM_Corpo_Base.fbx")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    output = args.saida.resolve()
    enable_mpfb()
    from bl_ext.blender_org.mpfb.services.humanservice import HumanService
    from bl_ext.blender_org.mpfb.services.rigservice import RigService
    from bl_ext.blender_org.mpfb.services.targetservice import TargetService

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.name = "Corpo_Base"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    macro = TargetService.get_default_macro_info_dict()
    macro.update(gender=1.0, age=0.5, muscle=0.85, weight=0.64, proportions=0.55)
    body = HumanService.create_human(mask_helpers=True, feet_on_ground=False,
                                    scale=0.1, macro_detail_dict=macro)
    TargetService.bake_targets(body)
    stylize(body, TargetService)
    arm = HumanService.add_builtin_rig(body, "game_engine", import_weights=True)
    body.name = body.data.name = "SM_Corpo_Base"
    arm.name = arm.data.name = "Rig_Corpo_Base"
    rest_pose(body, arm, RigService)
    active(body)
    for modifier in list(body.modifiers):
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    rename_bones(body, arm)
    body = simplify(body, arm)
    clean_weights(body, arm)
    fit_height(body, arm)
    body.data.materials.clear()
    material = bpy.data.materials.new("M_Corpo_Base")
    material.diffuse_color = SKIN
    principled = material.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = SKIN
    principled.inputs["Roughness"].default_value = 0.85
    body.data.materials.append(material)
    for polygon in body.data.polygons:
        polygon.material_index = 0
    validate(body, arm)
    export_fbx(body, arm, output)
    png = SOURCE / "previa_corpo_base.png"
    preview(body, png)
    arm.show_in_front = True
    arm.data.display_type = "STICK"
    active(body)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_location = (0, 0, HEIGHT / 2)
                space.region_3d.view_distance = 3.3
                space.region_3d.view_rotation = (math.sqrt(0.5), math.sqrt(0.5), 0, 0)
                space.region_3d.view_perspective = "ORTHO"
                space.shading.color_type = "MATERIAL"
    blend = SOURCE / "corpo_base.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), check_existing=False)
    for path in (output, blend, png):
        assert path.is_file()
        print("Arquivo:", path, flush=True)
    print("CORPO BASE: OK", flush=True)


if __name__ == "__main__":
    main()
