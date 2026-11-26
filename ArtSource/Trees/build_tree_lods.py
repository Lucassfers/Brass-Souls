"""Gera apenas LOD1/LOD2 e comparações; nunca salva o .blend ou altera LOD0.

blender -b ArtSource/Trees/Arvore_Genshin.blend --python-exit-code 1 \
    --python ArtSource/Trees/build_tree_lods.py
"""
from pathlib import Path
import hashlib
import json
import math
import random
import runpy

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "Assets/Art/Environment/Trees/Models"
RENDERS = ROOT / ".boss/renders"
# Executa só as definições: reutiliza exatamente o exportador original.
GENERATOR = runpy.run_path(str(ROOT / "ArtSource/Trees/build_genshin_tree.py"))
LEVELS = {1: (.45, 1.35, .40), 2: (.18, 1.80, .15)}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def bounds(objects):
    points = [obj.matrix_world @ v.co for obj in objects for v in obj.data.vertices]
    return [Vector(tuple(fn(p[a] for p in points) for a in range(3)))
            for fn in (min, max)]


def triangle_count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def boundary_edges(mesh):
    uses = {}
    for polygon in mesh.polygons:
        for edge in polygon.edge_keys:
            uses[edge] = uses.get(edge, 0) + 1
    return sum(n != 2 for n in uses.values())


def make_trunk(source, key, level, ratio, scene):
    obj = source.copy()
    obj.data = source.data.copy()
    obj.name = f"Trunk_{key}_LOD{level}"
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new("Redução do tronco", "DECIMATE")
    modifier.decimate_type = "COLLAPSE"
    modifier.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    require(boundary_edges(obj.data) == boundary_edges(source.data) == 0,
            f"{obj.name}: tronco aberto após Decimate")
    return obj


def card_order(mesh, seed):
    require(all(len(p.vertices) == 4 for p in mesh.polygons), "Folhas não são quads")
    used = [v for p in mesh.polygons for v in p.vertices]
    require(len(used) == len(set(used)) == len(mesh.vertices), "Cartões não são ilhas soltas")
    # Os seis cartões de suporte garantem a silhueta; os demais usam semente fixa.
    supports = []
    for axis in range(3):
        for extreme in (min, max):
            index = extreme(range(len(mesh.polygons)), key=lambda i: extreme(
                mesh.vertices[v].co[axis] for v in mesh.polygons[i].vertices))
            if index not in supports:
                supports.append(index)
    rest = [i for i in range(len(mesh.polygons)) if i not in supports]
    random.Random(seed).shuffle(rest)
    return supports + rest


def make_leaves(source, key, level, fraction, scale, scene, order):
    original = source.data
    selected = sorted(order[:int(len(order) * fraction)])
    lo, hi = bounds([source])
    require(source.matrix_world == source.matrix_world.Identity(4), "Transform inesperado nas folhas")
    vertices, faces, old_loops = [], [], []
    for index in selected:
        polygon = original.polygons[index]
        coords = [original.vertices[v].co.copy() for v in polygon.vertices]
        center = sum(coords, Vector()) / 4
        coords = [center + (p - center) * scale for p in coords]
        # Só desloca cartões periféricos para dentro da envoltória original.
        # Mantém a escala uniforme em torno do centro, sem deformar UVs/normais.
        shift = Vector()
        for axis in range(3):
            bottom, top = min(p[axis] for p in coords), max(p[axis] for p in coords)
            if bottom < lo[axis]:
                shift[axis] = lo[axis] - bottom
            elif top > hi[axis]:
                shift[axis] = hi[axis] - top
        start = len(vertices)
        vertices.extend(p + shift for p in coords)
        faces.append(tuple(range(start, start + 4)))
        old_loops.extend(polygon.loop_indices)
    mesh = bpy.data.meshes.new(f"Leaves_{key}_LOD{level}")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for mat in original.materials:
        mesh.materials.append(mat)
    for new, old in zip(mesh.polygons, selected):
        new.material_index = original.polygons[old].material_index
        new.use_smooth = original.polygons[old].use_smooth
    for layer in original.uv_layers:
        dest = mesh.uv_layers.new(name=layer.name)
        for dst, old in zip(dest.data, old_loops):
            dst.uv = layer.data[old].uv
    for layer in original.color_attributes:
        require(layer.domain == "CORNER", "Cor de folhas precisa estar por canto")
        dest = mesh.color_attributes.new(name=layer.name, type=layer.data_type, domain=layer.domain)
        for dst, old in zip(dest.data, old_loops):
            dst.color = layer.data[old].color
    mesh.color_attributes.active_color = mesh.color_attributes[original.color_attributes.active_color.name]
    normals = [original.corner_normals[i].vector.copy() for i in old_loops]
    mesh.normals_split_custom_set(normals)
    require(mesh.has_custom_normals, "Normais custom ausentes")
    require(min(a.vector.dot(b) for a, b in zip(mesh.corner_normals, normals)) > .9999,
            "Normais custom alteradas")
    obj = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(obj)
    return obj


def statistics(objects):
    lo, hi = bounds(objects)
    return dict(trunk_tris=triangle_count(objects[0]), leaf_tris=triangle_count(objects[1]),
                tris=sum(triangle_count(o) for o in objects),
                bounds_min=list(lo), bounds_max=list(hi), bounds_size=list(hi - lo))


def validate_lod(reference, current, fraction):
    require(current["tris"] <= reference["tris"] * fraction, "Meta de triângulos excedida")
    for axis in range(3):
        size = reference["bounds_size"][axis]
        require(abs(current["bounds_size"][axis] / size - 1) <= .05, "Dimensão fora de ±5%")
        for field in ("bounds_min", "bounds_max"):
            require(abs(current[field][axis] - reference[field][axis]) <= size * .05,
                    "Extremo dos bounds fora de ±5%")


def validate_fbx(key, level, reference):
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new("Validação temporária FBX")
    bpy.context.window.scene = scene
    try:
        bpy.ops.import_scene.fbx(filepath=str(MODELS / f"Arvore_Genshin_{key}_LOD{level}.fbx"),
                                 use_custom_normals=True, colors_type="LINEAR")
        objects = sorted(scene.objects, key=lambda o: o.name)
        require(len(objects) == 2, "FBX precisa ter exatamente dois objetos")
        for source in reference:
            imported = next(o for o in objects if o.name.split(".")[0] == source.name)
            require(triangle_count(imported) == triangle_count(source), "Tris alterados no FBX")
            for a, b in zip(bounds([imported]), bounds([source])):
                require((a - b).length < .002, "Bounds alterados no FBX")
            require((imported.matrix_world.translation - source.matrix_world.translation).length < .00001,
                    "Origem alterada no FBX")
            if source.name.startswith("Leaves"):
                mesh, original = imported.data, source.data
                require(mesh.has_custom_normals, "FBX perdeu normais custom")
                require(len(mesh.polygons) == len(original.polygons), "FBX alterou os cartões")
                normal_matrix = imported.matrix_world.to_3x3().inverted().transposed()
                for a, b in zip(mesh.corner_normals, original.corner_normals):
                    require((normal_matrix @ a.vector).normalized().dot(b.vector) > .9999,
                            "FBX alterou normais custom")
                for a, b in zip(mesh.uv_layers.active.data, original.uv_layers.active.data):
                    require((a.uv - b.uv).length < .00001, "FBX alterou UVs")
                for a, b in zip(mesh.color_attributes.active_color.data,
                                original.color_attributes.active_color.data):
                    require(abs(a.color[0] - b.color[0]) < .00001, "FBX alterou cor R")
    finally:
        for obj in list(scene.objects):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.context.window.scene = previous
        bpy.data.scenes.remove(scene)


def render_comparison(key, levels):
    scene = bpy.data.scenes.new(f"Comparação LOD {key}")
    bpy.context.window.scene = scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.background_type = "WORLD"
    shading.show_shadows = False
    shading.show_cavity = False
    shading.show_specular_highlight = False
    scene.world = bpy.data.worlds.new(f"Fundo claro {key}")
    scene.world.color = (.82, .85, .88)
    height = statistics(levels[0])["bounds_size"][2]
    width = statistics(levels[0])["bounds_size"][0]
    spacing = width + 2
    for level, objects in enumerate(levels):
        x = (level - 1) * spacing
        for source in objects:
            obj = source.copy()
            scene.collection.objects.link(obj)
            obj.location.x += x
        text = bpy.data.curves.new(f"Legenda LOD{level}", "FONT")
        text.body = f"LOD{level}  |  {sum(triangle_count(o) for o in objects):,} tris"
        text.align_x = "CENTER"
        text.size = .36
        label = bpy.data.objects.new(text.name, text)
        scene.collection.objects.link(label)
        label.location = (x, 0, -.8)
        label.rotation_euler = (math.pi / 2, 0, 0)
    camera_data = bpy.data.cameras.new(f"Câmera LOD {key}")
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    target = Vector((0, 0, height * .45))
    camera.location = target + Vector((0, -30, 1.5))
    GENERATOR["aim"](camera, target)
    camera_data.type = "PERSP"
    camera_data.lens = 36
    camera_data.sensor_width = 36
    camera_data.sensor_fit = "HORIZONTAL"
    scene.camera = camera
    scene.render.filepath = str(RENDERS / f"otim-lod-{key}.png")
    bpy.ops.render.render(write_still=True)


def main():
    require(bpy.app.version >= (5, 3, 0), "Requer Blender 5.3 ou superior")
    require(Path(bpy.data.filepath).resolve() == ROOT / "ArtSource/Trees/Arvore_Genshin.blend",
            "Abra o .blend original com -b antes de executar")
    MODELS.mkdir(parents=True, exist_ok=True)
    RENDERS.mkdir(parents=True, exist_ok=True)
    protected = [ROOT / "ArtSource/Trees/Arvore_Genshin.blend",
                 ROOT / "ArtSource/Trees/build_genshin_tree.py"]
    protected += [MODELS / f"Arvore_Genshin_{k}.fbx{s}" for k in "ABC" for s in ("", ".meta")]
    digests = {p: hashlib.sha256(p.read_bytes()).digest() for p in protected}
    previews = []
    for key in "ABC":
        scene = bpy.data.scenes[f"Tree_{key}"]
        bpy.context.window.scene = scene
        source = [scene.objects[f"Trunk_{key}"], scene.objects[f"Leaves_{key}"]]
        original_digest = GENERATOR["geometry_digest"](source)
        levels = [source]
        report = dict(variant=key, LOD0=statistics(source))
        order = card_order(source[1].data, GENERATOR["TREES"][key]["seed"])
        for level, (fraction, scale, ratio) in LEVELS.items():
            objects = [make_trunk(source[0], key, level, ratio, scene),
                       make_leaves(source[1], key, level, fraction, scale, scene, order)]
            bpy.context.view_layer.update()
            stats = statistics(objects)
            validate_lod(report["LOD0"], stats, fraction)
            stats["ratio"] = stats["tris"] / report["LOD0"]["tris"]
            stats["leaf_cards"] = len(objects[1].data.polygons)
            stats["card_scale"] = scale
            report[f"LOD{level}"] = stats
            # O sufixo altera só o destino; todas as opções vêm de export_fbx.
            GENERATOR["export_fbx"](f"{key}_LOD{level}", objects)
            validate_fbx(key, level, objects)
            levels.append(objects)
        require(GENERATOR["geometry_digest"](source) == original_digest, "LOD0 alterado em memória")
        report["passed"] = True
        print("TREE_LOD_REPORT " + json.dumps(report), flush=True)
        previews.append((key, levels))
    for key, levels in previews:
        render_comparison(key, levels)
    require(all(hashlib.sha256(p.read_bytes()).digest() == digest for p, digest in digests.items()),
            "Um arquivo protegido foi alterado")
    print("DONE: 6 FBXs e 3 renders; metas, atributos e LOD0 verificados.", flush=True)


if __name__ == "__main__":
    main()
