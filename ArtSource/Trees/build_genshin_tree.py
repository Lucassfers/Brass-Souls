"""Deterministic Blender 4.2+ tree generator (tested with Blender 5.3).

First run generate_leaf_texture.py with system Python. Then:
  blender -b --factory-startup --python-exit-code 1 --python ArtSource/Trees/build_genshin_tree.py
Options after `--`: --no-render, --validate-only, --output-variants C.
--output-variants limits FBX exports and renders; the .blend always includes all trees.

Each scene in the saved .blend contains an editable tree and a preview rig.
Only the two tree meshes are exported. Source coordinates: Z up, meters.
FBX: -Z forward / Y up, baked axis conversion, meter scale, custom normals.
Preview material uses alpha clipping and soft lighting without leaf-card
self-shadows, so the transferred sphere normals determine the canopy light.
In Unity use imported normals, vertex color R and a two-sided alpha-clip shader.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import random
import sys

import bpy
from mathutils import Vector

# ---------------------------- Artist parameters ----------------------------
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Trees"
MODELS = ROOT / "Assets/Art/Environment/Trees/Models"
TEXTURE = ROOT / "Assets/Art/Environment/Trees/Textures/Leaf_Cluster.png"
RENDERS = ROOT / ".boss/renders"
LEAF_SIZE = (.50, .58)  # meters, reference-size square cards; full 0..1 UVs
LEAF_INWARD_DEPTH = .25  # meters in final coordinates, beneath each lump surface
LUMP_SURFACE_PADDING = .35  # replace overlap previously supplied by oversized cards
LOCAL_NORMAL_WEIGHT = 0.70
GLOBAL_NORMAL_WEIGHT = 0.30
LEAF_COLOR = (0.28, 0.49, 0.105, 1.0)  # linear RGB, warm green
BARK_COLOR = (0.34, 0.135, 0.045, 1.0)
RENDER_SIZE = 1000
RENDER_SAMPLES = 64
# Lumps are flattened ellipsoids (center, radii). Extents are fitted below by
# moving card centers, never by scaling the leaf quads or the trunk diameter.
TREES = {
    "A": dict(seed=3103, height=6.0, width=5.0, depth=4.6, crown_height=3.8,
              quads=2800, trunk_layout_quads=528, base_diameter=.50, trunk_height=4.65,
              branch_lumps=[0, 1, 2, 3], crown_center=(0, 0, 4.05), lumps=[
                  ((-1.35, -.12, 3.05), (.70, .78, .56)),
                  (( 1.22, -.48, 3.28), (.78, .81, .61)),
                  ((  .90,  .55, 4.05), (.96, .90, .75)),
                  ((-1.00,  .56, 4.10), (.88, .87, .72)),
                  (( -.04, -.04, 4.65), (1.38, 1.18, .98)),
                  ((  .08, -.88, 3.72), (.83, .70, .63)),
              ]),
    "B": dict(seed=7319, height=7.5, width=6.0, depth=5.4, crown_height=4.5,
              quads=3400, trunk_layout_quads=624, base_diameter=.60, trunk_height=5.85,
              branch_lumps=[0, 1, 2, 3, 4], crown_center=(.08, .04, 5.1), lumps=[
                  ((-1.65, -.18, 3.85), (.80, .83, .60)),
                  (( 1.48, -.60, 4.10), (.85, .78, .65)),
                  (( 1.68,  .47, 5.03), (.93, .89, .79)),
                  (( -.60, 1.00, 5.12), (1.07, .88, .79)),
                  ((-1.48, -.05, 5.14), (.91, .89, .78)),
                  ((  .18, -.92, 4.66), (.90, .79, .71)),
                  ((  .05,  .10, 5.95), (1.57, 1.30, 1.13)),
                  (( 1.08,  .65, 5.95), (.70, .68, .62)),
              ]),
    # Upright rounded poplar/cypress: overlapping tiers taper towards both ends.
    # 5.7 m of foliage leaves 2.8 m (33%) of the 8.5 m tree exposed.
    "C": dict(seed=9281, height=8.5, width=4.0, depth=3.8, crown_height=5.7,
              quads=3300, trunk_layout_quads=640, base_diameter=.45, trunk_height=7.25,
              branch_lumps=[0, 1, 2, 3, 4, 5], crown_center=(0, 0, 5.55),
              exposed_trunk_range=(.32, .34), lumps=[
                  (( -.12, -.02, 3.40), (.67, .68, .66)),
                  ((  .26, -.13, 4.05), (1.00, .93, .78)),
                  (( -.33,  .13, 4.75), (1.12, 1.02, .87)),
                  ((  .23,  .17, 5.42), (1.16, 1.06, .88)),
                  (( -.24, -.17, 6.12), (1.03, .98, .85)),
                  ((  .16,  .09, 6.76), (.88, .83, .78)),
                  (( -.10, -.04, 7.32), (.65, .65, .66)),
                  ((  .04,  .02, 7.75), (.39, .43, .48)),
              ]),
}


def mesh_object(name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    return obj


def materials():
    image = bpy.data.images.load(str(TEXTURE), check_existing=True)
    image.pack()
    leaves = bpy.data.materials.new("Leaf_Cluster_AlphaClip")
    leaves.diffuse_color = LEAF_COLOR
    leaves.use_nodes = True
    leaves.use_backface_culling = False
    leaves.surface_render_method = "DITHERED"
    nodes, links = leaves.node_tree.nodes, leaves.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (800, 50)
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.label = "Shared grayscale tuft / alpha silhouette"
    tex.location = (-700, 170)
    tint = nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1
    tint.inputs[2].default_value = LEAF_COLOR
    tint.location = (-430, 220)
    links.new(tex.outputs["Color"], tint.inputs[1])
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "LumpOcclusion"
    attr.location = (-700, -100)
    ao = nodes.new("ShaderNodeMixRGB")
    ao.blend_type = "MULTIPLY"
    ao.inputs[0].default_value = 1
    ao.location = (-200, 200)
    links.new(tint.outputs[0], ao.inputs[1])
    links.new(attr.outputs["Color"], ao.inputs[2])
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    diffuse.location = (10, 230)
    diffuse.inputs["Roughness"].default_value = 0.8
    links.new(ao.outputs[0], diffuse.inputs["Color"])
    ambient = nodes.new("ShaderNodeEmission")
    ambient.location = (10, 70)
    ambient.inputs["Strength"].default_value = .25
    links.new(ao.outputs[0], ambient.inputs["Color"])
    add = nodes.new("ShaderNodeAddShader")
    add.location = (220, 190)
    links.new(diffuse.outputs[0], add.inputs[0])
    links.new(ambient.outputs[0], add.inputs[1])
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    transparent.location = (220, -100)
    clip = nodes.new("ShaderNodeMath")
    clip.operation = "GREATER_THAN"
    clip.inputs[1].default_value = .48
    clip.location = (-170, -150)
    links.new(tex.outputs["Alpha"], clip.inputs[0])
    mix = nodes.new("ShaderNodeMixShader")
    mix.location = (550, 70)
    links.new(clip.outputs[0], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(add.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs[0])

    bark = bpy.data.materials.new("Warm_Bark")
    bark.diffuse_color = BARK_COLOR
    bark.use_nodes = True
    bsdf = bark.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = BARK_COLOR
    bsdf.inputs["Roughness"].default_value = .88
    return leaves, bark


def sample_cards(cfg, leaf_size=LEAF_SIZE, inward_depth=LEAF_INWARD_DEPTH,
                 surface_padding=LUMP_SURFACE_PADDING):
    rng = random.Random(cfg["seed"])
    cards = []
    # Surface-area weighting lets the large central volume remain full while
    # small edge volumes carry fewer cards rather than identical-sized puffs.
    weights = [(r[0]*r[1] + r[0]*r[2] + r[1]*r[2]) for _, r in cfg["lumps"]]
    allocations = [int(cfg["quads"] * w / sum(weights)) for w in weights]
    for i in range(cfg["quads"] - sum(allocations)):
        allocations[i % len(allocations)] += 1
    for index, (center, radii) in enumerate(cfg["lumps"]):
        center, radii = Vector(center), Vector(radii) + Vector((surface_padding,) * 3)
        count = allocations[index]
        accepted = 0
        while accepted < count:
            z, phi = rng.uniform(-1, 1), rng.uniform(0, math.tau)
            radial = math.sqrt(1 - z * z)
            direction = Vector((radial * math.cos(phi), radial * math.sin(phi), z))
            pos = center + Vector(tuple(direction[i] * radii[i] for i in range(3)))
            # Reject buried intersections, retaining a few cards for interior fill.
            buried = any(sum(((pos[k] - c[k]) / (r[k] + surface_padding)) ** 2 for k in range(3)) < .83
                         for j, (c, r) in enumerate(cfg["lumps"]) if j != index)
            if buried and rng.random() > .07:
                continue
            pos += direction * rng.uniform(-.075, .035)
            outward = Vector(tuple(direction[i] / radii[i] for i in range(3))).normalized()
            # Card normals are outward with small, deterministic irregularity.
            normal = (outward + Vector(tuple(rng.uniform(-.13, .13) for _ in range(3)))).normalized()
            u = normal.cross(Vector((0, 0, 1)))
            if u.length < .01:
                u = normal.cross(Vector((0, 1, 0)))
            u.normalize()
            v = normal.cross(u).normalized()
            angle = rng.uniform(0, math.tau)
            tangent = u * math.cos(angle) + v * math.sin(angle)
            bitangent = normal.cross(tangent)
            size = rng.uniform(*leaf_size)
            offsets = [(tangent * x + bitangent * y) * size / 2
                       for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
            cards.append(dict(pos=pos, offsets=offsets, lump=index))
            accepted += 1
    # Fit the envelope by repositioning centers; preserve card edge lengths.
    scales = [1., 1., 1.]
    translations = [0., 0., 0.]
    for axis, target in [(0, cfg["width"]), (1, cfg["depth"]), (2, cfg["crown_height"])]:
        lo, hi = .2, 2.
        for _ in range(48):
            scale = (lo + hi) / 2
            values = [c["pos"][axis] * scale + d[axis] for c in cards for d in c["offsets"]]
            if max(values) - min(values) < target:
                lo = scale
            else:
                hi = scale
        scales[axis] = (lo + hi) / 2
        translations[axis] = (cfg["height"] - max(values) if axis == 2
                              else -(max(values) + min(values)) / 2)

    def transform(p):
        return Vector(tuple(p[i] * scales[i] + translations[i] for i in range(3)))

    centers = [transform(Vector(c)) for c, _ in cfg["lumps"]]
    global_center = transform(Vector(cfg["crown_center"]))
    for card in cards:
        card["pos"] = transform(card["pos"])
    # Keep the six envelope supports on the surface so dimensions stay exact.
    # Inset all other cards AFTER fitting: depth stays in meters and squares
    # retain their edge lengths, with overlapping layers instead of a thin shell.
    supports = set()
    for axis in range(3):
        for extreme in (min, max):
            supports.add(extreme(range(len(cards)), key=lambda i: extreme(
                cards[i]["pos"][axis] + d[axis] for d in cards[i]["offsets"])))
    for i, card in enumerate(cards):
        depth = rng.uniform(0., inward_depth)
        if i not in supports:
            radial = (card["pos"] - centers[card["lump"]]).normalized()
            card["pos"] -= radial * depth
    return cards, centers, global_center


def build_leaves(cfg, material):
    cards, centers, global_center = sample_cards(cfg)
    verts, faces, normals, occlusion = [], [], [], []
    for card in cards:
        start = len(verts)
        for offset in card["offsets"]:
            p = card["pos"] + offset
            local = (p - centers[card["lump"]]).normalized()
            global_normal = (p - global_center).normalized()
            normal = (local * LOCAL_NORMAL_WEIGHT + global_normal * GLOBAL_NORMAL_WEIGHT).normalized()
            # 0.6 at bottom/inward, 1 at top/outward. Stored in linear vertex R.
            height = max(0., min(1., (local.z + 1.) / 2.))
            outside = max(0., local.dot(global_normal))
            ao = .6 + .4 * max(0., min(1., height * .78 + outside * .22))
            verts.append(tuple(p))
            normals.append(tuple(normal))
            occlusion.append(ao)
        faces.append(tuple(range(start, start + 4)))
    obj = mesh_object("Leaves", verts, faces, material)
    mesh = obj.data
    uv = mesh.uv_layers.new(name="UVMap")
    colors = mesh.color_attributes.new(name="LumpOcclusion", type="FLOAT_COLOR", domain="CORNER")
    mesh.color_attributes.active_color = colors
    for face in mesh.polygons:
        for loop_index, coord in zip(face.loop_indices, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            uv.data[loop_index].uv = coord
            value = occlusion[mesh.loops[loop_index].vertex_index]
            colors.data[loop_index].color = (value, value, value, 1)
    # Blender >= 4.1 uses custom corner normals without use_auto_smooth.
    mesh.normals_split_custom_set([normals[loop.vertex_index] for loop in mesh.loops])
    obj["lump_count"] = len(centers)
    obj["seed"] = cfg["seed"]
    obj["normal_recipe"] = "normalize(0.70 * normalize(p-lump) + 0.30 * normalize(p-crown))"
    obj["occlusion_channel"] = "LumpOcclusion.R, linear 0.6..1.0"
    obj["lump_centers"] = json.dumps([list(c) for c in centers])
    return obj, centers


def build_trunk(cfg, centers, material):
    rng = random.Random(cfg["seed"] + 1)
    verts, faces, uv_faces = [], [], []

    def tube(points, radii, sides):
        start = len(verts)
        phase = rng.uniform(0, math.tau)
        for j, (point, radius) in enumerate(zip(points, radii)):
            direction = points[min(j + 1, len(points) - 1)] - points[max(0, j - 1)]
            direction.normalize()
            u = direction.cross(Vector((0, 1, 0))).normalized()
            v = direction.cross(u).normalized()
            for k in range(sides):
                angle = math.tau * k / sides + phase
                verts.append(point + radius * (u * math.cos(angle) + v * math.sin(angle)))
        for j in range(len(points) - 1):
            for k in range(sides):
                faces.append((start + j * sides + k, start + j * sides + (k + 1) % sides,
                              start + (j + 1) * sides + (k + 1) % sides, start + (j + 1) * sides + k))
                uv_faces.append(((k / sides, j / 3), ((k + 1) / sides, j / 3),
                                 ((k + 1) / sides, (j + 1) / 3), (k / sides, (j + 1) / 3)))
        # Triangle fans keep the caps and tangent-space export well defined.
        cap_uv = [(.5 + .5 * math.cos(k * math.tau / sides),
                   .5 + .5 * math.sin(k * math.tau / sides)) for k in range(sides)]
        for ring, reverse in [(start, True), (start + (len(points) - 1) * sides, False)]:
            for k in range(1, sides - 1):
                indices = (0, k + 1, k) if reverse else (0, k, k + 1)
                faces.append(tuple(ring + i for i in indices))
                uv_faces.append(tuple(cap_uv[i] for i in indices))

    height = cfg["trunk_height"]
    curve_sign = -1 if cfg["seed"] % 2 else 1
    def trunk_pos(z):
        t = z / height
        return Vector((curve_sign * (.20 * math.sin(t * 2.9) + .10 * t), .10 * math.sin(t * 4), z))

    levels = [0, .18, .75, 1.5, 2.35, height * .66, height * .84, height]
    base_radius = cfg["base_diameter"] / 2
    radii = [base_radius * t for t in [1., .87, .73, .64, .56, .47, .32, .08]]
    # Base ring horizontal so every vertex stays above the origin/ground.
    points = [trunk_pos(z) for z in levels]
    points[1].x = points[0].x
    points[1].y = points[0].y
    tube(points, radii, 10)
    for i, lump_index in enumerate(cfg["branch_lumps"]):
        center = centers[lump_index]
        start_z = cfg["height"] - cfg["crown_height"] - .20 + .15 * (i % 3)
        base = trunk_pos(start_z)
        end = center + Vector((0, 0, .12))
        branch = []
        for t in [0., .24, .53, .78, 1.]:
            p = base.lerp(end, t)
            p.z += .20 * math.sin(t * math.pi)
            branch.append(p)
        tube(branch, [base_radius * t for t in [.65, .55, .40, .23, .06]], 7)
    obj = mesh_object("Trunk", verts, faces, material)
    uv = obj.data.uv_layers.new(name="UVMap")
    for face, coords in zip(obj.data.polygons, uv_faces):
        for index, value in zip(face.loop_indices, coords):
            uv.data[index].uv = value
    obj["base_diameter_m"] = cfg["base_diameter"]
    obj["primary_branch_count"] = len(cfg["branch_lumps"])
    return obj


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def preview(scene, cfg):
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = RENDER_SAMPLES
    scene.render.resolution_x = RENDER_SIZE
    scene.render.resolution_y = RENDER_SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -.35
    scene.world = bpy.data.worlds.new(scene.name + "_Sky")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.42, .64, .80, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .7
    light = bpy.data.lights.new(scene.name + "_SideLight", "SUN")
    light.energy = 2.4
    light.angle = .25
    light.use_shadow = False  # broad sphere lighting; no granular card self-shadows
    sun = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(sun)
    sun.location = (-5, -7, 10)
    aim(sun, (0, 0, 3))
    camera_data = bpy.data.cameras.new(scene.name + "_Camera")
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    target = Vector((0, 0, cfg["height"] * .51))
    camera.location = target + Vector((8, -15, 6))
    aim(camera, target)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = cfg["height"] * 1.19
    scene.camera = camera
    # Large blue ground with a soft procedural contact shadow; preview only.
    ground_mat = bpy.data.materials.new(scene.name + "_Backdrop")
    ground_mat.use_nodes = True
    nodes, links = ground_mat.node_tree.nodes, ground_mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    tex = nodes.new("ShaderNodeTexCoord")
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "LENGTH"
    links.new(tex.outputs["Object"], distance.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .03
    ramp.color_ramp.elements[0].color = (.19, .32, .36, 1)
    ramp.color_ramp.elements[1].position = .95
    ramp.color_ramp.elements[1].color = (.43, .65, .79, 1)
    scale = nodes.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = .48
    links.new(distance.outputs["Value"], scale.inputs[0])
    links.new(scale.outputs[0], ramp.inputs[0])
    links.new(ramp.outputs[0], emission.inputs["Color"])
    links.new(emission.outputs[0], out.inputs[0])
    mesh_object(scene.name + "_Ground", [(-200, -200, -.025), (200, -200, -.025),
                                       (200, 200, -.025), (-200, 200, -.025)], [(0, 1, 2, 3)], ground_mat)


def bounds(obj):
    vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector(tuple(min(p[i] for p in vertices) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in vertices) for i in range(3)))
    return lo, hi


def geometry_digest(objects):
    digest = hashlib.sha256()
    for obj in objects:
        mesh = obj.data
        for vertex in mesh.vertices:
            digest.update(str(tuple(round(x, 6) for x in vertex.co)).encode())
        for normal in mesh.corner_normals:
            digest.update(str(tuple(round(x, 6) for x in normal.vector)).encode())
    return digest.hexdigest()


def inspect_tree(key, cfg, trunk, leaves):
    trunk.data.calc_loop_triangles()
    leaves.data.calc_loop_triangles()
    low, high = bounds(leaves)
    trunk_low, _ = bounds(trunk)
    colors = leaves.data.color_attributes["LumpOcclusion"]
    ao = [entry.color[0] for entry in colors.data]
    sizes = [(leaves.data.vertices[p.vertices[0]].co - leaves.data.vertices[p.vertices[1]].co).length
             for p in leaves.data.polygons]
    assert 300 <= len(trunk.data.loop_triangles) <= 800
    assert len(leaves.data.polygons) == cfg["quads"]
    assert all(len(p.vertices) == 4 for p in leaves.data.polygons)
    assert leaves.data.has_custom_normals
    assert min(sizes) >= LEAF_SIZE[0] - .00001 and max(sizes) <= LEAF_SIZE[1] + .00001
    assert min(ao) >= .599 and max(ao) <= 1.001
    assert abs(high.z - cfg["height"]) < .001 and abs(trunk_low.z) < .001
    assert abs(high.x - low.x - cfg["width"]) < .001
    assert abs(high.z - low.z - cfg["crown_height"]) < .001
    exposed_min, exposed_max = cfg.get("exposed_trunk_range", (.35, .401))
    assert exposed_min <= low.z / cfg["height"] <= exposed_max
    for obj in [trunk, leaves]:
        assert obj.location.length == 0 and tuple(obj.scale) == (1., 1., 1.)
    report = dict(variant=key, seed=cfg["seed"], lumps=len(cfg["lumps"]),
                  base_diameter_m=cfg["base_diameter"], primary_branches=len(cfg["branch_lumps"]),
                  exposed_trunk_fraction=round(low.z / cfg["height"], 4),
                  trunk_tris=len(trunk.data.loop_triangles), leaf_quads=len(leaves.data.polygons),
                  leaf_tris=len(leaves.data.loop_triangles), height_m=round(high.z, 4),
                  canopy_xyz_m=[round(v, 4) for v in high - low],
                  leaf_edge_range_m=[round(min(sizes), 4), round(max(sizes), 4)],
                  leaf_edge_mean_m=round(sum(sizes) / len(sizes), 6),
                  leaf_inward_depth_m=LEAF_INWARD_DEPTH,
                  vertex_R_range=[round(min(ao), 4), round(max(ao), 4)],
                  geometry_sha256=geometry_digest([trunk, leaves]))
    print("TREE_REPORT " + json.dumps(report), flush=True)
    return report


def export_fbx(key, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(filepath=str(MODELS / f"Arvore_Genshin_{key}.fbx"),
                             use_selection=True, object_types={"MESH"},
                             global_scale=1., apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                             axis_forward="-Z", axis_up="Y", use_space_transform=True,
                             bake_space_transform=True, mesh_smooth_type="OFF", use_mesh_modifiers=True,
                             use_triangles=False, use_tspace=True, colors_type="LINEAR",
                             use_custom_props=True, add_leaf_bones=False, bake_anim=False,
                             path_mode="RELATIVE", embed_textures=False)


def validate_fbx(key, cfg, reference=None):
    previous = bpy.context.window.scene
    scene = bpy.data.scenes.new("FBX_Check")
    bpy.context.window.scene = scene
    bpy.ops.import_scene.fbx(filepath=str(MODELS / f"Arvore_Genshin_{key}.fbx"),
                             use_custom_normals=True, colors_type="LINEAR")
    objects = list(scene.objects)
    assert len(objects) == 2 and {o.name for o in objects} == {"Trunk", "Leaves"}
    trunk, leaves = scene.objects["Trunk"], scene.objects["Leaves"]
    # Exported FBX coordinates are Y up. Blender importer returns Z up world coordinates.
    low, high = bounds(leaves)
    assert abs(high.z - cfg["height"]) < .002
    assert abs(high.x - low.x - cfg["width"]) < .002
    assert all((o.matrix_world @ Vector((0, 0, 0))).length < .00001 for o in objects)
    assert leaves.data.has_custom_normals and len(leaves.data.polygons) == cfg["quads"]
    assert all(len(p.vertices) == 4 for p in leaves.data.polygons)
    uv = leaves.data.uv_layers.active
    expected_uv = {(0., 0.), (1., 0.), (1., 1.), (0., 1.)}
    for poly in leaves.data.polygons:
        assert {tuple(round(x, 5) for x in uv.data[i].uv) for i in poly.loop_indices} == expected_uv
    attr = leaves.data.color_attributes.active_color
    assert attr is not None
    assert min(c.color[0] for c in attr.data) >= .599
    assert max(c.color[0] for c in attr.data) <= 1.001
    if reference:
        imported_matrix = leaves.matrix_world.to_3x3().inverted().transposed()
        original_matrix = reference.matrix_world.to_3x3().inverted().transposed()
        agreement = min((imported_matrix @ a.vector).normalized().dot((original_matrix @ b.vector).normalized())
                        for a, b in zip(leaves.data.corner_normals, reference.data.corner_normals))
        assert agreement > .9999, f"Custom normals changed during FBX roundtrip: {agreement}"
        print(f"FBX_CHECK {key}: 2 meshes; full UVs; linear vertex colors; normal dot >= {agreement:.7f}; Y-up/meter bounds OK", flush=True)
    else:
        print(f"FBX_CHECK {key}: mesh count, bounds, UVs, colors and custom normals OK", flush=True)
    for obj in objects:
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    bpy.context.window.scene = previous
    bpy.data.scenes.remove(scene)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--output-variants", nargs="+", choices=tuple(TREES), default=list(TREES),
                        help="Export/render only these variants; retain every tree in the source .blend.")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if bpy.app.version < (4, 2, 0):
        raise RuntimeError("Blender 4.2+ is required for the Eevee material API used by this preview.")
    if args.validate_only:
        for key, cfg in TREES.items():
            if key in args.output_variants:
                validate_fbx(key, cfg)
        return
    if not TEXTURE.is_file():
        raise FileNotFoundError("Run ArtSource/Trees/generate_leaf_texture.py with system Python first.")
    for path in (SOURCE, MODELS, RENDERS):
        path.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 artifacts
    leaves_mat, trunk_mat = materials()
    scenes = []
    for key, cfg in TREES.items():
        scene = bpy.context.scene if not scenes else bpy.data.scenes.new("Tree_" + key)
        bpy.context.window.scene = scene
        scene.name = "Tree_" + key
        scene.unit_settings.system = "METRIC"
        scene.unit_settings.scale_length = 1
        leaves, centers = build_leaves(cfg, leaves_mat)
        # Branch endpoints used the previous large-card envelope. Reproduce
        # that deterministic layout to keep the trunk and branches unchanged.
        trunk_cfg = dict(cfg, quads=cfg["trunk_layout_quads"])
        _, trunk_centers, _ = sample_cards(trunk_cfg, leaf_size=(1.10, 1.60),
                                          inward_depth=0., surface_padding=0.)
        trunk = build_trunk(cfg, trunk_centers, trunk_mat)
        report = inspect_tree(key, cfg, trunk, leaves)
        scene["tree_report"] = json.dumps(report)
        if key in args.output_variants:
            export_fbx(key, [trunk, leaves])
        trunk.name, leaves.name = "Trunk_" + key, "Leaves_" + key
        if key in args.output_variants:
            validate_fbx(key, cfg, leaves)
        preview(scene, cfg)
        scene.render.filepath = str(RENDERS / f"genshin_tree_{key}.png")
        scenes.append(scene)
    bpy.context.window.scene = scenes[0]
    # A useful initial view when opening the source file.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "Arvore_Genshin.blend"))
    if not args.no_render:
        for scene in scenes:
            if scene.name.removeprefix("Tree_") in args.output_variants:
                bpy.context.window.scene = scene
                bpy.ops.render.render(write_still=True)
    print("DONE: source .blend and requested FBXs" + (" (render skipped)." if args.no_render else ", and requested previews."), flush=True)


if __name__ == "__main__":
    main()
