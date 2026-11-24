"""Deterministic, flat-shaded Caldeira da Ordem for Blender 5.3.

blender -b --factory-startup --python-exit-code 1 --python ArtSource/Caldeira/build_caldeira.py
Pass -- --no-render to generate BLEND / FBX / painted atlases only.
No external dependencies: numpy ships with Blender. All outputs are deterministic.
Source: meters, Z up, front -Y, origin at the ground center of the stone.
The FBX uses the tree generator's export settings, with FACE smoothing.
Emission is authored in Blender; enable cyan emission on the Eter material
in the Unity project's shader after import (FBX cannot carry shader graphs).
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import random
import shutil
import struct
import sys
import zlib

import bpy
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.io_utils import axis_conversion

# ---------------------------- Artist parameters ----------------------------
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Caldeira"
MODELS = ROOT / "Assets/Art/Environment/Props/Caldeira/Models"
TEXTURES = MODELS.parent / "Textures"
RENDERS = ROOT / ".boss/renders"
SEED = 73129
BASE_WIDTH = 1.0
BASE_HEIGHT = .30
BODY_RADIUS = .35
BODY_BOTTOM = .285
BODY_TOP = 1.04
BODY_SIDES = 16
PIPE_SIDES = 10
PIPE_RADIUS = .038
CORE_HEIGHT = .705
CORE_RADIUS = .139
CORE_EMISSION = 2.4
CHIMNEY_HEIGHT = .30
TARGET_BOUNDS = (1.0, 1.0, 1.4)
BOUNDS_TOLERANCE = .2
MAX_TRIANGLES = 12000
ATLAS_SIZE = 1024
UV_MARGIN_PX = 4
BAKE_SAMPLES = 24
AO_DISTANCE = .085
AO_WEIGHT = .28
PAINT_PATCH_SIZE = .15
EDGE_WEAR_WIDTH = .0045
PATINA_AMOUNT = .78
MOSS_AMOUNT = .48
GAUGE_CENTER = Vector((.265, -.285, .985))
GAUGE_RADIUS = .083
GAUGE_MIN_DEG = 225.
GAUGE_SWEEP_DEG = 270.
GAUGE_AXIS = Vector((0, 1, 0))  # Inward: positive rotation travels clockwise.
VALVE_ANCHOR = Vector((-.18, -.015, .975))
VALVE_AXIS = Vector((-.1, -.72, .69)).normalized()
VALVE_HUB = VALVE_ANCHOR + VALVE_AXIS * .18
CHIMNEY_MOUTH = Vector((.09, .065, 1.325))
WHISTLE_OUTLET = Vector((-.16, .10, 1.162))
FBX_BASIS = axis_conversion(to_forward='-Z', to_up='Y').to_3x3()
RENDER_SIZE = 1000
RENDER_SAMPLES = 64
PREVIEW_SCALE = 1.83
PREVIEW_PIXEL_SIZE = 2  # Render-only pixel finish; FBX geometry is unchanged.
PREVIEW_EXPOSURE = -.6
PREVIEW_GLOW = .16
PALETTE = (
    ("Caldeira_Latao", "B08A3A", .25, .62),
    ("Caldeira_Ferro", "3A3D42", .30, .65),
    ("Caldeira_Pedra", "8C8A84", .0, .92),
    ("Caldeira_Eter", "2EE6F0", .15, .22),
)
BRASS, IRON, STONE, ETHER = range(4)
VIEWS = {
    "front": (0, -4, .95),
    "34": (2.5, -4, 2.65),
    "side": (4, 0, 1.45),
    "back": (0, 4, 1.30),
}


def srgb(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
                 for v in rgb) + (1.,)


def make_materials():
    result = []
    for name, color, metallic, roughness in PALETTE:
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = srgb(color)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = srgb(color)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
        if name == "Caldeira_Eter":
            shader.inputs["Emission Color"].default_value = srgb(color)
            shader.inputs["Emission Strength"].default_value = CORE_EMISSION
            shader.inputs["Coat Weight"].default_value = .35
        mat["base_color_srgb"] = "#" + color
        result.append(mat)
    return result


def basis(axis):
    w = Vector(axis).normalized()
    helper = Vector((0, 1, 0)) if abs(w.y) < .9 else Vector((0, 0, 1))
    u = helper.cross(w).normalized()
    return u, w.cross(u).normalized(), w


class MeshBuilder:
    """Build disconnected, intersecting solid parts directly into one mesh."""
    def __init__(self):
        self.vertices, self.faces, self.materials = [], [], []
        self.tags, self.parts = [], []
        self.paint_tag = 0  # 1: porcelain dial (still the stone material slot).
        self.part = 0

    def add(self, vertices, faces, material):
        offset = len(self.vertices)
        self.vertices.extend(tuple(v) for v in vertices)
        self.faces.extend(tuple(offset + i for i in face) for face in faces)
        self.materials.extend([material] * len(faces))
        self.tags.extend([self.paint_tag] * len(faces))
        self.parts.extend([self.part] * len(faces))
        self.part += 1

    def lathe(self, center, profile, material, sides=BODY_SIDES,
              axis=(0, 0, 1), closed=False, caps=True):
        """Profile = (distance along axis, radius); closed for hollow rings."""
        u, v, w = basis(axis)
        center = Vector(center)
        vertices = [center + w * z + r * (u * math.cos(math.tau * k / sides)
                    + v * math.sin(math.tau * k / sides))
                    for z, r in profile for k in range(sides)]
        faces = []
        for j in range(len(profile) if closed else len(profile) - 1):
            q = (j + 1) % len(profile)
            for k in range(sides):
                n = (k + 1) % sides
                faces.append((j * sides + k, j * sides + n, q * sides + n, q * sides + k))
        if caps and not closed:
            faces += [tuple(reversed(range(sides))),
                      tuple((len(profile) - 1) * sides + k for k in range(sides))]
        # Radius-zero tips share a single vertex: sharp crystals without degenerates.
        unique, lookup, remap = [], {}, []
        for vertex in vertices:
            key = tuple(round(x, 9) for x in vertex)
            if key not in lookup:
                lookup[key] = len(unique)
                unique.append(vertex)
            remap.append(lookup[key])
        faces = [tuple(dict.fromkeys(remap[i] for i in face)) for face in faces]
        vertices, faces = unique, [face for face in faces if len(face) >= 3]
        self.add(vertices, faces, material)

    def cylinder(self, a, b, radius, material, sides=12):
        a, b = Vector(a), Vector(b)
        self.lathe(a, [(0, radius), ((b - a).length, radius)], material, sides, b - a)

    def band(self, center, outer, inner, depth, material, axis=(0, 0, 1), sides=16):
        bevel = min(.009, depth * .22, (outer - inner) * .25)
        self.lathe(center, [(-depth/2, inner), (-depth/2, outer-bevel),
                            (-depth/2+bevel, outer), (depth/2-bevel, outer),
                            (depth/2, outer-bevel), (depth/2, inner)],
                   material, sides, axis, closed=True)

    def box(self, center, size, material, axes=None):
        u, v, w = axes or (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        c = Vector(center)
        vertices = [c + u*x*size[0]/2 + v*y*size[1]/2 + w*z*size[2]/2
                    for x, y, z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                     (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        self.add(vertices, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                            (2,3,7,6),(3,0,4,7)], material)

    def pipe(self, points, radius, material, sides=PIPE_SIDES):
        points = [Vector(p) for p in points]
        vertices, faces = [], []
        for j, p in enumerate(points):
            tangent = (points[min(j+1,len(points)-1)] - points[max(j-1,0)]).normalized()
            # These pipes lie in XZ planes; fixed Y prevents twisting at elbows.
            u = Vector((0, 1, 0))
            v = tangent.cross(u).normalized()
            for k in range(sides):
                a = math.tau*k/sides
                vertices.append(p + radius*(u*math.cos(a)+v*math.sin(a)))
        for j in range(len(points)-1):
            for k in range(sides):
                n = (k+1) % sides
                faces.append((j*sides+k,j*sides+n,(j+1)*sides+n,(j+1)*sides+k))
        faces += [tuple(reversed(range(sides))),
                  tuple((len(points)-1)*sides+k for k in range(sides))]
        self.add(vertices, faces, material)

    def finish(self, materials, name="Caldeira_Ordem", pivot=(0, 0, 0)):
        bpy.ops.object.select_all(action="DESELECT")
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        for vertex in mesh.vertices:
            vertex.co -= Vector(pivot)
        obj.location = pivot
        for mat in materials:
            mesh.materials.append(mat)
        for face, material in zip(mesh.polygons, self.materials):
            face.material_index = material
            face.use_smooth = False
        for name, values in (("paint_tag", self.tags), ("paint_part", self.parts)):
            attr = mesh.attributes.new(name, "INT", "FACE")
            for datum, value in zip(attr.data, values):
                datum.value = value
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        # Triangulate the few n-gon caps so tangent-space FBX export is reliable.
        tri = obj.modifiers.new("Triangulate caps", "TRIANGULATE")
        tri.min_vertices = 5
        bpy.ops.object.modifier_apply(modifier=tri.name)
        obj["seed"] = SEED
        obj["front"] = "-Y; Z up; meters; origin on ground"
        return obj


def build_stone(m):
    rng = random.Random(SEED)

    def block(center, size, bevel=.025):
        # Eight-corner, hand-chipped blocks; each keeps its own paint variation.
        x, y, h = size
        outline = [(-x/2+bevel,-y/2),(x/2-bevel,-y/2),(x/2,-y/2+bevel),
                   (x/2,y/2-bevel),(x/2-bevel,y/2),(-x/2+bevel,y/2),
                   (-x/2,y/2-bevel),(-x/2,-y/2+bevel)]
        verts = []
        for scale,z in ((.90,0),(1,.018),(1,h-.025),(.92,h)):
            verts.extend((center[0]+px*scale,center[1]+py*scale,center[2]+z)
                         for px,py in outline)
        faces = [tuple(reversed(range(8))),tuple(range(24,32))]
        for row in range(3):
            for k in range(8):
                faces.append((row*8+k,row*8+(k+1)%8,(row+1)*8+(k+1)%8,(row+1)*8+k))
        m.add(verts,faces,STONE)

    # Two staggered courses instead of the original monolithic plinth.
    for layer in range(2):
        for row in range(3):
            widths = (.315,.35,.315) if (row+layer)%2 else (.24,.5,.24)
            x = -.5
            for width in widths:
                block((x+width/2,(row-1)*.325,layer*.143),
                      (width-.012,.313,.14+rng.uniform(-.006,.006)))
                x += width
    for c,size in [((-.48,-.39,0),(.13,.12,.08)),
                   ((.43,-.48,0),(.16,.12,.09)),((.46,.42,0),(.10,.14,.07))]:
        block(c,size,.018)
    for x,y,h,r in [(-.40,-.27,.12,.026),(-.36,-.31,.075,.020),
                     (.39,.19,.13,.028),(.27,.39,.09,.024),(-.19,.38,.08,.022)]:
        m.lathe((x,y,.275),[(0,r*.65),(h*.22,r),(h*.72,r*.8),(h,0)],ETHER,5)


def build_body(m):
    m.lathe((0,0,0), [(BODY_BOTTOM,.19),(.33,.26),(.405,.321),(.48,BODY_RADIUS),
                      (.85,BODY_RADIUS),(.94,.315),(1.01,.245),(BODY_TOP,.14)], BRASS)
    for z, radius in [(.445,.344),(.665,.362),(.897,.344)]:
        m.band((0,0,z),radius,radius-.026,.054,IRON)
        for k in range(12):
            a = math.tau*k/12
            n = Vector((math.cos(a),math.sin(a),0))
            p = Vector((0,0,z))+n*(radius-.002)
            m.cylinder(p,p+n*.013,.013,BRASS,6)
    # Vertical panel seams and rivets sit between the horizontal iron hoops.
    for k in range(8):
        angle = math.tau*(k+.5)/8
        n = Vector((math.cos(angle),math.sin(angle),0))
        t = Vector((-n.y,n.x,0))
        radius = BODY_RADIUS*math.cos(math.pi/BODY_SIDES)
        m.box(n*(radius+.001)+Vector((0,0,.675)),(.013,.009,.37),IRON,(t,n,Vector((0,0,1))))
        for z in (.505,.57,.75,.827):
            for side in (-1,1):
                p = n*(radius+.006)+t*.018*side+Vector((0,0,z))
                m.cylinder(p,p+n*.006,.006,BRASS,6)
    # Broad vertical Ether inlays on front shoulders, both sides and back.
    for k in (0,3,4,7,8,11,12,15):
        a = math.tau*(k+.5)/BODY_SIDES
        n = Vector((math.cos(a),math.sin(a),0))
        tangent = Vector((-n.y,n.x,0))
        p = n*(BODY_RADIUS*math.cos(math.pi/BODY_SIDES)+.001)
        for z,h in ((.55,.14),(.778,.16)):
            m.box((p.x,p.y,z),(.034,.007,h),IRON,(tangent,n,Vector((0,0,1))))
            m.box((p.x+n.x*.005,p.y+n.y*.005,z),(.022,.009,h-.012),ETHER,
                  (tangent,n,Vector((0,0,1))))
    for k in range(4):
        a = math.pi/4+k*math.pi/2
        x,y = .235*math.cos(a),.235*math.sin(a)
        m.lathe((x,y,0),[(.276,.058),(.30,.058),(.39,.036)],IRON,6)
    # Rear service panel, attached directly to tank and bands.
    m.box((0,.345,.76),(.19,.023,.15),IRON)
    m.box((0,.359,.76),(.145,.01,.102),BRASS)
    for x in (-.075,.075):
        for z in (.705,.815):
            m.cylinder((x,.352,z),(x,.37,z),.011,BRASS,6)


def build_hatch(m):
    center = Vector((0,-.337,CORE_HEIGHT))
    forward = Vector((0,-1,0))
    m.lathe(center, [(0,.183),(.045,.211),(.073,.211)],IRON,16,forward)
    m.band(center+forward*.082,.214,.151,.064,BRASS,forward)
    m.band(center+forward*.113,.158,.137,.023,IRON,forward)
    m.lathe(center, [(.104,CORE_RADIUS),(.132,CORE_RADIUS),(.144,.111),(.153,.052)],
            ETHER,16,forward)
    # Four raised arrowhead teeth echo the sword's ring and faceted pommel.
    for k in range(4):
        a = math.pi/4+k*math.pi/2
        r = Vector((math.cos(a),0,math.sin(a)))
        t = Vector((-math.sin(a),0,math.cos(a)))
        points = [r*.174-t*.029,r*.222-t*.025,r*.296,r*.222+t*.025,r*.174+t*.029]
        vertices = [center+p+forward*d for d in (.04,.105) for p in points]
        vertices.append(center+r*.222+forward*.128)
        faces = [tuple(reversed(range(5)))]
        for j in range(5):
            n = (j+1)%5
            faces += [(j,n,n+5,j+5),(j+5,n+5,10)]
        m.add(vertices,faces,BRASS)
        p = center+r*.223+forward*.119
        m.cylinder(p,p+forward*.008,.011,ETHER,6)
    for k in range(8):
        a = math.tau*k/8
        p = center+Vector((math.cos(a)*.181,-.115,math.sin(a)*.181))
        m.cylinder(p,p+forward*.011,.010,IRON,6)


    # Side hinge barrels, pin caps and opposite latch.
    for z in (CORE_HEIGHT-.075,CORE_HEIGHT+.075):
        m.box((-.191,-.404,z),(.075,.045,.045),IRON)
        m.cylinder((-.227,-.426,z-.031),(-.227,-.426,z+.031),.020,BRASS,8)
        m.cylinder((-.227,-.426,z-.035),(-.227,-.426,z-.028),.026,IRON,8)
    m.box((.205,-.422,CORE_HEIGHT),(.067,.05,.047),IRON)
    m.cylinder((.23,-.425,CORE_HEIGHT),(.23,-.49,CORE_HEIGHT),.016,BRASS,8)
    m.cylinder((.23,-.49,CORE_HEIGHT-.042),(.23,-.49,CORE_HEIGHT+.042),.012,BRASS,8)


def build_emblem(m):
    c = Vector((0,-.292,.986))
    axis = Vector((0,-1,0))
    m.cylinder(c,c+axis*.02,.075,IRON,12)
    m.band(c+axis*.025,.069,.041,.016,BRASS,axis,12)
    for k in range(10):
        a=math.tau*k/10
        r=Vector((math.cos(a),0,math.sin(a)))
        t=Vector((-r.z,0,r.x))
        m.box(c+r*.070+axis*.025,(.020,.018,.023),BRASS,(t,axis,r))
    # A faceted tear, with a pointed top, rather than a circular gem.
    outline=[(-.025,-.010),(-.020,-.028),(0,-.037),(.020,-.028),(.025,-.010),(0,.044)]
    verts=[c+Vector((x,-.039,z)) for x,z in outline]+[c+Vector((0,-.055,-.009))]
    m.add(verts,[(i,(i+1)%6,6) for i in range(6)],ETHER)


def flange(m, center, axis, radius=.062):
    c=Vector(center)
    u,v,n=basis(axis)
    m.band(c,radius,PIPE_RADIUS*.8,.023,IRON,n,10)
    for k in range(4):
        a=math.tau*k/4+math.pi/4
        p=c+(u*math.cos(a)+v*math.sin(a))*(radius-.011)+n*.0115
        m.cylinder(p,p+n*.009,.008,BRASS,6)


def build_plumbing(m, wheel, needle):
    for sign,y,z in [(-1,.015,.86),(1,.065,.79)]:
        points = [(sign*.29,y,z),(sign*.365,y,z),(sign*.418,y,z-.035),
                  (sign*.439,y,z-.09),(sign*.439,y,.40),
                  (sign*.415,y,.345),(sign*.375,y,.315),(sign*.375,y,.275)]
        m.pipe(points,PIPE_RADIUS,BRASS)
        flange(m,(sign*.323,y,z),(sign,0,0))
        flange(m,(sign*.375,y,.305),(0,0,1))
        flange(m,(sign*.439,y,.51),(0,0,1),.055)
        m.band((sign*.439,y,.56),.044,.034,.025,ETHER,sides=10)
    # T branch, independent small service wheel (static, not the animated main wheel).
    m.cylinder((.439,.065,.65),(.439,-.085,.65),.026,BRASS,8)
    flange(m,(.439,-.035,.65),(0,-1,0),.044)
    m.cylinder((.439,-.085,.65),(.439,-.085,.723),.012,IRON,8)
    m.band((.439,-.085,.725),.040,.029,.012,BRASS,sides=8)
    for k in range(3):
        a=math.tau*k/3
        m.cylinder((.439,-.085,.725),(.439+.033*math.cos(a),-.085+.033*math.sin(a),.725),.006,IRON,6)
    # Locomotive funnel: flared mouth and suspended conical weather cap.
    m.lathe((.09,.065,0),[(1.005,.096),(1.055,.106),(1.23,.083),
                         (1.31,.130),(1.325,.130),(1.325,.103),(1.24,.064)],IRON,12,caps=False)
    m.cylinder((.09,.065,1.235),(.09,.065,1.24),.064,IRON,12)
    m.band((.09,.065,1.075),.111,.081,.038,BRASS,sides=12)
    m.band(CHIMNEY_MOUTH,.132,.104,.017,BRASS,sides=12)
    for k in range(3):
        a=math.tau*k/3
        p=Vector((.09+.097*math.cos(a),.065+.097*math.sin(a),1.32))
        m.cylinder(p,p+Vector((0,0,.066)),.008,BRASS,6)
    m.lathe((.09,.065,0),[(1.381,.145),(1.396,.145),(1.452,.021),(1.457,0)],IRON,12)
    # Brass pressure-release whistle, an open dark outlet at the top.
    m.lathe((-.16,.10,0),[(1.015,.031),(1.06,.031),(1.07,.022),(1.14,.022),(1.15,.035),
                         (1.162,.035),(1.162,.018),(1.145,.018)],BRASS,10,caps=False)
    m.cylinder((-.16,.10,1.14),(-.16,.10,1.143),.018,IRON,10)
    m.box((-.16,.077,1.108),(.025,.003,.013),IRON)
    # Main wheel is built exclusively in a separate builder with an exact hub pivot.
    a,axis,hub=VALVE_ANCHOR,VALVE_AXIS,VALVE_HUB
    m.cylinder(a,hub,.023,IRON)
    m.band(a+axis*.025,.046,.018,.027,BRASS,axis,12)
    wheel.band(hub,.111,.080,.025,BRASS,axis,12)
    u,v,w=basis(axis)
    for k in range(5):
        d=u*math.cos(math.tau*k/5)+v*math.sin(math.tau*k/5)
        wheel.cylinder(hub,hub+d*.09,.010,IRON,6)
    wheel.cylinder(hub-w*.025,hub+w*.025,.031,BRASS,10)
    # Dial normal points to the viewer; positive +Y rotation goes MIN -> MAX.
    c=GAUGE_CENTER
    n=Vector((0,-1,0))
    m.cylinder((.24,-.18,.93),c,.026,IRON,10)
    m.lathe(c,[(-.018,.073),(.008,GAUGE_RADIUS),(.036,GAUGE_RADIUS)],BRASS,16,n)
    m.band(c+n*.040,GAUGE_RADIUS,.067,.024,BRASS,n,16)
    m.band(c+n*.047,.069,.063,.012,IRON,n,16)
    m.paint_tag=1
    m.cylinder(c+n*.038,c+n*.048,.063,STONE,24)
    m.paint_tag=0
    for k in range(19):
        a=math.radians(GAUGE_MIN_DEG-GAUGE_SWEEP_DEG*k/18)
        radial=Vector((math.cos(a),0,math.sin(a)))
        m.cylinder(c+n*.050+radial*(.045 if k%3==0 else .050),
                   c+n*.050+radial*.057,.0016 if k%3 else .0022,IRON,4)
    # Maximum zone follows the final 45 degrees of the same 270-degree scale.
    for k in range(6):
        a0=math.radians(-k*7.5)
        a1=math.radians(-(k+1)*7.5)
        verts=[c+n*.0495+Vector((r*math.cos(a),0,r*math.sin(a)))
               for r,a in ((.0575,a0),(.0615,a0),(.0615,a1),(.0575,a1))]
        m.add(verts,[(0,1,2,3)],ETHER)
    pivot=c+n*.055
    radial=Vector((math.cos(math.radians(GAUGE_MIN_DEG)),0,math.sin(math.radians(GAUGE_MIN_DEG))))
    t=Vector((-radial.z,0,radial.x))
    verts=[pivot-radial*.014-t*.004,pivot+radial*.049,pivot-radial*.014+t*.004,
           pivot+n*.004]
    needle.add(verts,[(0,1,3),(1,2,3),(2,0,3),(2,1,0)],IRON)
    needle.cylinder(pivot-n*.002,pivot+n*.007,.007,BRASS,8)
    return pivot


def bounds(obj):
    vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
    low = Vector(tuple(min(p[i] for p in vertices) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in vertices) for i in range(3)))
    return low,high


def unwrap_atlas(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=0)
    bpy.ops.uv.select_all(action="SELECT")
    # FRACTION is measured relative to the final unit tile, not island scale.
    bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method="FRACTION",
                            margin=UV_MARGIN_PX/ATLAS_SIZE,shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj in objects:
        obj.data.uv_layers.active.name="Caldeira_Atlas"
    print("UV_ATLAS: shared 1024 tile, non-overlapping islands, 4px packing margin",flush=True)


def bake_ao(scene,objects,materials):
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=BAKE_SAMPLES
    scene.cycles.seed=SEED
    scene.cycles.use_animated_seed=False
    scene.render.bake.margin=0
    scene.render.bake.use_clear=False
    # Emit the AO node so the cavity distance is an explicit artist parameter.
    target=bpy.data.images.new("Temporary AO",width=ATLAS_SIZE,height=ATLAS_SIZE,float_buffer=True)
    target.generated_color=(1,1,1,1)
    target.colorspace_settings.name='Non-Color'
    temporary=[]
    for mat in materials:
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        tex=nodes.new('ShaderNodeTexImage')
        tex.image=target
        nodes.active=tex
        ao=nodes.new('ShaderNodeAmbientOcclusion')
        ao.inputs['Distance'].default_value=AO_DISTANCE
        ao.samples=16
        emission=nodes.new('ShaderNodeEmission')
        links.new(ao.outputs['AO'],emission.inputs['Color'])
        links.new(emission.outputs[0],nodes.get('Material Output').inputs['Surface'])
        temporary.append((mat,tex,ao,emission))
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    print('BAKE: soft ambient occlusion, CPU, fixed seed',flush=True)
    bpy.ops.object.bake(type='EMIT')
    pixels=np.empty(ATLAS_SIZE*ATLAS_SIZE*4,dtype=np.float32)
    target.pixels.foreach_get(pixels)
    result=pixels.reshape(ATLAS_SIZE,ATLAS_SIZE,4)[:,:,0].copy()
    for mat,*nodes in temporary:
        for node in nodes:
            mat.node_tree.nodes.remove(node)
        mat.node_tree.links.new(mat.node_tree.nodes.get('Principled BSDF').outputs[0],
                                mat.node_tree.nodes.get('Material Output').inputs['Surface'])
    bpy.data.images.remove(target)
    return result


def write_png(path, rgb):
    """Write explicit sRGB bytes, avoiding view transforms on a data atlas."""
    rgba=np.concatenate((np.clip(rgb*255+.5,0,255).astype(np.uint8),
                         np.full((*rgb.shape[:2],1),255,dtype=np.uint8)),axis=2)
    def chunk(name,data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    raw=b''.join(b'\x00'+row.tobytes() for row in rgba[::-1])
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',ATLAS_SIZE,ATLAS_SIZE,8,6,0,0,0))
    data+=chunk(b'sRGB',b'\x00')+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')
    path.write_bytes(data)


def paint_atlas(objects,ao):
    """Rasterize broad painted shapes in world space, then multiply real baked AO.

    Polygon boundary distance adds hand-painted edge wear without highlighting
    internal triangulation diagonals. Per-component tints distinguish stone blocks.
    Patina pools at the modeled seams, hoops and rivet rows, never orange rust.
    """
    size=ATLAS_SIZE
    albedo=np.zeros((size,size,3),np.float32)
    emission=np.zeros_like(albedo)
    occupied=np.zeros((size,size),bool)
    overlaps=0
    for obj in objects:
        mesh=obj.data
        mesh.calc_loop_triangles()
        uv=mesh.uv_layers.active.data
        world=np.array([tuple(obj.matrix_world@v.co) for v in mesh.vertices])
        for tri in mesh.loop_triangles:
            poly=mesh.polygons[tri.polygon_index]
            coords=np.array([tuple(uv[i].uv) for i in tri.loops])*size
            lo=np.maximum(np.floor(coords.min(axis=0)).astype(int),0)
            hi=np.minimum(np.ceil(coords.max(axis=0)).astype(int),size-1)
            if np.any(hi<lo):
                continue
            xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
            p0,p1,p2=coords
            denom=(p1[0]-p0[0])*(p2[1]-p0[1])-(p1[1]-p0[1])*(p2[0]-p0[0])
            if abs(denom)<1e-9:
                continue
            b1=((xx-p0[0])*(p2[1]-p0[1])-(yy-p0[1])*(p2[0]-p0[0]))/denom
            b2=((p1[0]-p0[0])*(yy-p0[1])-(p1[1]-p0[1])*(xx-p0[0]))/denom
            b0=1-b1-b2
            inside=(b0>1e-7)&(b1>1e-7)&(b2>1e-7)
            if not inside.any():
                continue
            ix=xx[inside].astype(int); iy=yy[inside].astype(int)
            overlaps+=int(occupied[iy,ix].sum())
            occupied[iy,ix]=True
            points=(b0[inside,None]*world[tri.vertices[0]]+
                    b1[inside,None]*world[tri.vertices[1]]+b2[inside,None]*world[tri.vertices[2]])
            x,y,z=points.T
            part=mesh.attributes['paint_part'].data[poly.index].value
            tag=mesh.attributes['paint_tag'].data[poly.index].value
            phase=(part*2.399963+SEED*.001)%math.tau
            wave=(np.sin(x/PAINT_PATCH_SIZE*2.4+np.sin(z*17)+y*9)+
                  np.sin(y*21-z*13+np.sin(x*15))*.55)/1.55
            patch=np.clip((wave+.22)*1.3,0,1)
            # Distance to original polygon edges, not to triangulation edges.
            edge=np.full(len(x),100.)
            pv=world[list(poly.vertices)]
            for a,b in zip(pv,np.roll(pv,-1,axis=0)):
                ab=b-a
                along=np.clip(((points-a)@ab)/max(np.dot(ab,ab),1e-15),0,1)
                edge=np.minimum(edge,np.linalg.norm(points-(a+along[:,None]*ab),axis=1))
            wear=np.exp(-edge/EDGE_WEAR_WIDTH)*(.60+.25*wave)
            mat=poly.material_index
            if mat==BRASS:
                t=np.clip((z-.30)/.85,0,1)
                color=np.array([.43,.31,.12])+(np.array([.80,.65,.32])-[.43,.31,.12])*t[:,None]
                color+=wave[:,None]*np.array([.080,.067,.035])
                angle=np.arctan2(y,x)
                seam=np.exp(-(np.sin(4*angle-math.pi/2)/.26)**2)
                hoop=sum(np.exp(-((z-h)/.018)**2) for h in (.445,.665,.897))
                rivet_rows=sum(np.exp(-((z-h)/.018)**2) for h in (.505,.57,.75,.827))
                tank=(np.abs(np.hypot(x,y)-.348)<.022)
                cavity=np.maximum((1-ao[iy,ix])*.8,(seam*.6+hoop*.48+seam*rivet_rows*.5)*tank)
                patina=np.clip((cavity+np.clip((.57-z)*2,0,.5))*(.40+.60*patch)*PATINA_AMOUNT,0,.65)
                color=color*(1-patina[:,None])+np.array([.12,.43,.37])*patina[:,None]
                color+=wear[:,None]*np.array([.17,.145,.080])
            elif mat==IRON:
                color=np.tile([.18,.205,.235],(len(x),1))+wave[:,None]*.025
                color+=wear[:,None]*np.array([.10,.115,.125])
            elif mat==STONE:
                if tag==1:
                    color=np.tile([.88,.87,.75],(len(x),1))+wave[:,None]*.025
                else:
                    variation=math.sin(phase)*.055
                    color=np.tile([.43+variation,.47+variation,.51+variation],(len(x),1))
                    color+=wave[:,None]*.045+wear[:,None]*.075
                    upward=max(0,poly.normal.z)
                    moss=np.clip((patch-.2)*upward+(.6-edge*25)*patch,0,1)*MOSS_AMOUNT
                    color=color*(1-moss[:,None])+np.array([.22,.34,.22])*moss[:,None]
            else:
                color=np.tile([46/255,230/255,240/255],(len(x),1))
                color*=np.clip(.80+wave*.14+wear*.24,.64,1.12)[:,None]
                emission[iy,ix]=1
            if mat!=ETHER:
                color*=((1-AO_WEIGHT)+AO_WEIGHT*np.clip(ao[iy,ix],0,1))[:,None]
            albedo[iy,ix]=np.clip(color,0,1)
    assert overlaps==0,f'Overlapping UV texels: {overlaps}'
    coverage=float(occupied.mean())
    # Two pixels of color dilation per side preserve a four-pixel island gap.
    valid=occupied.copy()
    for step in range(UV_MARGIN_PX//2):
        new=valid.copy()
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(-1,-1),(1,-1),(-1,1)):
            shifted=np.roll(valid,(dy,dx),(0,1))
            mask=shifted&~new
            if dy>0: mask[:dy,:]=False
            if dy<0: mask[dy:,:]=False
            if dx>0: mask[:,:dx]=False
            if dx<0: mask[:,dx:]=False
            albedo[mask]=np.roll(albedo,(dy,dx),(0,1))[mask]
            emission[mask]=np.roll(emission,(dy,dx),(0,1))[mask]
            new|=mask
        valid=new
    write_png(TEXTURES/'Caldeira_Albedo.png',albedo)
    write_png(TEXTURES/'Caldeira_Emission.png',emission)
    print(f'ATLAS_CHECK: 1024x1024 RGBA, UV coverage {coverage:.1%}, overlapping texels {overlaps}; emission binary white/black',flush=True)
    return coverage


def bind_atlas(materials):
    color=bpy.data.images.load(str(TEXTURES/'Caldeira_Albedo.png'),check_existing=True)
    mask=bpy.data.images.load(str(TEXTURES/'Caldeira_Emission.png'),check_existing=True)
    mask.colorspace_settings.name='Non-Color'
    assert tuple(color.size)==(ATLAS_SIZE,ATLAS_SIZE)==tuple(mask.size)
    for index,mat in enumerate(materials):
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        shader=nodes.get('Principled BSDF')
        tex=nodes.new('ShaderNodeTexImage'); tex.name='Painted Albedo'; tex.image=color
        tex.interpolation='Closest'; tex.location=(-650,150)
        links.new(tex.outputs['Color'],shader.inputs['Base Color'])
        emit=nodes.new('ShaderNodeTexImage'); emit.name='Ether Mask'; emit.image=mask
        emit.interpolation='Closest'; emit.location=(-650,-200)
        # All four slots reference the same atlases. Only Ether can emit.
        strength=nodes.new('ShaderNodeMath'); strength.operation='MULTIPLY'
        strength.name='Ether Power'; strength.inputs[1].default_value=CORE_EMISSION if index==ETHER else 0
        links.new(emit.outputs['Color'],strength.inputs[0])
        links.new(strength.outputs[0],shader.inputs['Emission Strength'])
        links.new(tex.outputs['Color'],shader.inputs['Emission Color'])
        if index==ETHER:
            tint=nodes.new('ShaderNodeMixRGB'); tint.blend_type='MULTIPLY'; tint.name='Ether State'
            tint.inputs[0].default_value=1
            tint.inputs[2].default_value=(1,1,1,1)
            links.new(tex.outputs['Color'],tint.inputs[1])
            links.new(tint.outputs[0],shader.inputs['Base Color'])
    return color,mask


def inspect(objects):
    count=0
    low=Vector((1e9,)*3); high=-low
    digest=hashlib.sha256()
    for obj in objects:
        mesh=obj.data
        mesh.calc_loop_triangles()
        count+=len(mesh.loop_triangles)
        a,b=bounds(obj)
        low=Vector(tuple(min(low[i],a[i]) for i in range(3)))
        high=Vector(tuple(max(high[i],b[i]) for i in range(3)))
        assert [mat.name for mat in mesh.materials]==[p[0] for p in PALETTE]
        assert all(not p.use_smooth for p in mesh.polygons) and not mesh.has_custom_normals
        assert mesh.uv_layers.active
        assert all(t.area>1e-11 for t in mesh.loop_triangles),f'Degenerate triangles: {obj.name}'
        for vertex in mesh.vertices:
            digest.update(str(tuple(round(x,6) for x in vertex.co)).encode())
        for poly in mesh.polygons:
            digest.update(str((tuple(poly.vertices),poly.material_index)).encode())
    assert count<=MAX_TRIANGLES,f'Triangle budget exceeded: {count}'
    assert all(abs(v-t)<=BOUNDS_TOLERANCE for v,t in zip(high-low,TARGET_BOUNDS)),str(high-low)
    assert abs(low.z)<1e-5 and objects[0].location.length==0
    report=dict(triangles=count,bounds_m=[round(x,5) for x in high-low],geometry_sha256=digest.hexdigest(),seed=SEED)
    objects[0]['build_report']=json.dumps(report)
    return report


def validate_motion(needle,wheel):
    # Objects have translation-only transforms; exported local vertices receive C.
    minimum=Vector((math.cos(math.radians(GAUGE_MIN_DEG)),0,math.sin(math.radians(GAUGE_MIN_DEG))))
    maximum=Vector((math.cos(math.radians(GAUGE_MIN_DEG-GAUGE_SWEEP_DEG)),0,
                    math.sin(math.radians(GAUGE_MIN_DEG-GAUGE_SWEEP_DEG))))
    # Use the actual modeled tip, transform the object, and compare world positions.
    tip=max(needle.data.vertices,key=lambda vertex: vertex.co.dot(minimum)).co.copy()
    assert (tip.normalized()-minimum).length<1e-5
    needle.rotation_mode='AXIS_ANGLE'
    needle.rotation_axis_angle=(math.radians(GAUGE_SWEEP_DEG),*GAUGE_AXIS)
    bpy.context.view_layer.update()
    actual=needle.matrix_world@tip-needle.location
    assert (actual.normalized()-maximum).length<1e-5,'Needle did not reach MAX'
    converted_axis=FBX_BASIS@GAUGE_AXIS
    converted_tip=FBX_BASIS@tip
    rotated=Matrix.Rotation(math.radians(GAUGE_SWEEP_DEG),3,converted_axis)@converted_tip
    assert (rotated.normalized()-(FBX_BASIS@maximum)).length<1e-5
    needle.rotation_axis_angle=(0,*GAUGE_AXIS)
    for obj,axis in ((needle,GAUGE_AXIS),(wheel,VALVE_AXIS)):
        local=FBX_BASIS@axis
        obj['rotation_axis_unity_local']=list(local)
        obj['rotation_positive']='MIN to MAX: +270 degrees; clockwise viewed from dial' if obj==needle else 'counterclockwise viewed from wheel face (+axis)'
        obj['rotation_range_degrees']=GAUGE_SWEEP_DEG if obj==needle else 360.
        print('MOTION_REPORT '+json.dumps(dict(object=obj.name,blender_local_axis=list(axis),
              unity_local_axis_after_minus_z_forward_y_up=[round(x,6) for x in local],
              positive_direction=obj['rotation_positive'],
              positive_min_to_max=True if obj==needle else None,
              sweep_degrees=GAUGE_SWEEP_DEG if obj==needle else 360.,
              validated_actual_needle_tip_270_degrees=True if obj==needle else None)),flush=True)
    bpy.context.view_layer.update()


def export_fbx(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects: obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    # FBX understands direct image links, not Blender's state/tint/math nodes.
    # Export a simple atlas + mask material, then restore the preview shader.
    restore=[]
    for index,mat in enumerate(objects[0].data.materials):
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        shader=nodes.get('Principled BSDF')
        for key in ('Base Color','Emission Color','Emission Strength'):
            socket=shader.inputs[key]
            value=socket.default_value
            restore.append((mat,socket,tuple(value) if key!='Emission Strength' else value,
                            [link.from_socket for link in socket.links]))
            for link in list(socket.links): links.remove(link)
        shader.inputs['Base Color'].default_value=(1,1,1,1)
        shader.inputs['Emission Color'].default_value=srgb('2EE6F0') if index==ETHER else (0,0,0,1)
        shader.inputs['Emission Strength'].default_value=CORE_EMISSION if index==ETHER else 0
        links.new(nodes['Painted Albedo'].outputs['Color'],shader.inputs['Base Color'])
        links.new(nodes['Ether Mask'].outputs['Color'],shader.inputs['Emission Color'])
    try:
        bpy.ops.export_scene.fbx(filepath=str(MODELS/'Caldeira_Ordem.fbx'),
            use_selection=True,object_types={'MESH','EMPTY'},global_scale=1.,apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',
            use_space_transform=True,bake_space_transform=True,mesh_smooth_type='FACE',
            use_mesh_modifiers=True,use_triangles=False,use_tspace=True,colors_type='LINEAR',
            use_custom_props=True,add_leaf_bones=False,bake_anim=False,path_mode='RELATIVE',embed_textures=False)
    finally:
        for mat,socket,value,sources in restore:
            for link in list(socket.links): mat.node_tree.links.remove(link)
            socket.default_value=value
            for source in sources: mat.node_tree.links.new(source,socket)


def validate_fbx(objects,reference):
    from io_scene_fbx import parse_fbx
    document,_=parse_fbx.parse(str(MODELS/'Caldeira_Ordem.fbx'))
    records=next(e for e in document.elems if e.id==b'Objects').elems
    connections=next(e for e in document.elems if e.id==b'Connections').elems
    by_id={e.props[0]:e for e in records}
    for record in records:
        if record.id==b'Material':
            linked={e.props[3]:by_id[e.props[1]] for e in connections
                    if e.props[0]==b'OP' and e.props[2]==record.props[0]}
            for channel,filename in ((b'DiffuseColor','Caldeira_Albedo.png'),
                                     (b'EmissiveColor','Caldeira_Emission.png')):
                texture=linked[channel]
                relative=next(e for e in texture.elems if e.id==b'RelativeFilename').props[0].decode()
                path=MODELS/relative.replace('\\','/')
                assert path.is_file() and path.name==filename,(record.props,channel,relative)
    print('FBX_TEXTURE_CHECK: all four materials reference the shared albedo and emission mask via valid relative paths',flush=True)
    # Verify actual serialized local geometry, not just a theoretical basis change.
    # With baked axis conversion all six Model rotations must be identity.
    for record in records:
        if record.id==b'Model':
            for child in record.elems:
                if child.id==b'Properties70':
                    for prop in child.elems:
                        if prop.props[0]==b'Lcl Rotation':
                            assert max(abs(v) for v in prop.props[-3:])<1e-5
        if record.id==b'Geometry':
            name=record.props[1].split(b'\x00')[0].decode()
            original=next((o for o in objects if o.type=='MESH' and o.data.name==name),None)
            assert original is not None,name
            serialized=np.array(next(e for e in record.elems if e.id==b'Vertices').props[0]).reshape(-1,3)
            expected=np.array([tuple(FBX_BASIS@v.co) for v in original.data.vertices])
            assert np.max(np.abs(serialized-expected))<1e-5
            if name=='Caldeira_Ponteiro':
                tip_index=max(range(len(original.data.vertices)),
                              key=lambda i: original.data.vertices[i].co.length)
                tip=Vector(serialized[tip_index])
                rotated=Matrix.Rotation(math.radians(GAUGE_SWEEP_DEG),3,FBX_BASIS@GAUGE_AXIS)@tip
                a=math.radians(GAUGE_MIN_DEG-GAUGE_SWEEP_DEG)
                maximum=FBX_BASIS@Vector((math.cos(a),0,math.sin(a)))
                assert (rotated.normalized()-maximum).length<1e-5
    print('FBX_AXIS_CHECK: serialized local vertices match -Z forward / Y up; model rotations identity; exported needle tip reaches MAX at +270 degrees',flush=True)
    previous=bpy.context.window.scene
    check=bpy.data.scenes.new('FBX_Check')
    # Temporarily free the exact object names so imported names remain exact.
    names=[o.name for o in objects]
    for obj in objects: obj.name='SOURCE_'+obj.name
    bpy.context.window.scene=check
    bpy.ops.import_scene.fbx(filepath=str(MODELS/'Caldeira_Ordem.fbx'),use_custom_normals=False)
    imported={o.name:o for o in check.objects}
    assert set(imported)==set(names),str(list(imported))
    root=imported['Caldeira_Ordem']
    assert root.type=='MESH' and root.parent is None
    assert all(o.parent==root for o in imported.values() if o!=root)
    count=0
    for original,name in zip(objects,names):
        obj=imported[name]
        assert obj.type==original.type
        assert (obj.matrix_world.translation-original.matrix_world.translation).length<1e-5
        if obj.type=='MESH':
            obj.data.calc_loop_triangles(); count+=len(obj.data.loop_triangles)
            assert len(obj.data.materials)==4 and obj.data.uv_layers.active
            assert all(not p.use_smooth for p in obj.data.polygons)
            a,b=bounds(obj); c,d=bounds(original)
            assert (a-c).length<1e-4 and (b-d).length<1e-4
            # Compare every exported/reimported vertex in world space, including moving pivots.
            assert len(obj.data.vertices)==len(original.data.vertices)
            for v,w in zip(obj.data.vertices,original.data.vertices):
                assert (obj.matrix_world@v.co-original.matrix_world@w.co).length<1e-4
    assert count==reference['triangles']
    for obj in list(check.objects):
        mesh=obj.data if obj.type=='MESH' else None
        bpy.data.objects.remove(obj,do_unlink=True)
        if mesh: bpy.data.meshes.remove(mesh)
    bpy.context.window.scene=previous
    bpy.data.scenes.remove(check)
    for obj,name in zip(objects,names): obj.name=name
    for mat in list(bpy.data.materials):
        if mat.users==0: bpy.data.materials.remove(mat)
    print('FBX_CHECK: exact six names, root mesh + two moving meshes + three empties; parentage, pivots, every vertex, UVs, four slots and triangles OK',flush=True)


def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()


def preview(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = RENDER_SAMPLES
    scene.render.resolution_x = scene.render.resolution_y = RENDER_SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = PREVIEW_EXPOSURE
    scene.world = bpy.data.worlds.new("Neutral gray studio")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.19,.19,.19,1)
    bg.inputs["Strength"].default_value = .8
    for name,location,energy,size in [("Key",(-3,-4,5),430,3),
                                      ("Fill",(3,-1,3),240,2.5),
                                      ("Rim",(0,3,4),500,2)]:
        data = bpy.data.lights.new(name,"AREA")
        data.energy, data.shape, data.size = energy,"DISK",size
        obj = bpy.data.objects.new(name,data)
        scene.collection.objects.link(obj)
        obj.location = location
        aim(obj,(0,0,.65))
    data = bpy.data.cameras.new("Preview")
    cam = bpy.data.objects.new("Preview",data)
    scene.collection.objects.link(cam)
    data.type, data.ortho_scale = "ORTHO",PREVIEW_SCALE
    scene.camera = cam
    # Blender 5.3 compositor: subtle cyan bloom followed by a 2px nearest grid.
    graph = bpy.data.node_groups.new("Caldeira preview finish", "CompositorNodeTree")
    graph.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = graph
    layers = graph.nodes.new("CompositorNodeRLayers")
    layers.scene = scene
    glow = graph.nodes.new("CompositorNodeGlare")
    glow.inputs["Type"].default_value = "Fog Glow"
    glow.inputs["Threshold"].default_value = 1.1
    glow.inputs["Strength"].default_value = PREVIEW_GLOW
    glow.inputs["Size"].default_value = .15
    pixels = graph.nodes.new("CompositorNodePixelate")
    pixels.inputs["Size"].default_value = PREVIEW_PIXEL_SIZE
    output = graph.nodes.new("NodeGroupOutput")
    graph.links.new(layers.outputs["Image"],glow.inputs["Image"])
    graph.links.new(glow.outputs["Image"],pixels.inputs["Color"])
    graph.links.new(pixels.outputs["Color"],output.inputs["Image"])
    set_view(scene,"34")
    return cam


def set_view(scene,key):
    if key=='detail':
        scene.camera.location=(.45,-3,1.55)
        scene.camera.data.ortho_scale=.96
        aim(scene.camera,(.06,-.28,.83))
    else:
        scene.camera.location=VIEWS[key]
        scene.camera.data.ortho_scale=PREVIEW_SCALE
        aim(scene.camera,(0,0,.60 if key=='34' else .72))


def set_state(materials,needle,on):
    mat=materials[ETHER]
    mat.node_tree.nodes['Ether Power'].inputs[1].default_value=CORE_EMISSION if on else 0
    mat.node_tree.nodes['Ether State'].inputs[2].default_value=(1,1,1,1) if on else (.36,.15,.18,1)
    shader=mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value=.3 if on else .86
    shader.inputs['Coat Weight'].default_value=.35 if on else 0
    needle.rotation_axis_angle=(math.radians(GAUGE_SWEEP_DEG) if on else 0,*GAUGE_AXIS)
    bpy.context.view_layer.update()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-render',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    for path in (SOURCE,MODELS,TEXTURES,RENDERS):
        path.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(SOURCE).free<512*1024*1024:
        raise RuntimeError('At least 512 MB of free disk space is required on D:.')
    assert bpy.app.version[:2]==(5,3),'This generator targets Blender 5.3 only'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name='Caldeira da Ordem v2'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    m,wheel_builder,needle_builder=MeshBuilder(),MeshBuilder(),MeshBuilder()
    build_stone(m)
    build_body(m)
    build_hatch(m)
    build_emblem(m)
    pivot=build_plumbing(m,wheel_builder,needle_builder)
    materials=make_materials()
    obj=m.finish(materials)
    needle=needle_builder.finish(materials,'Caldeira_Ponteiro',pivot)
    wheel=wheel_builder.finish(materials,'Caldeira_Valvula',VALVE_HUB)
    meshes=[obj,needle,wheel]
    for child in (needle,wheel): child.parent=obj
    empties=[]
    for name,position in [('Caldeira_Fumaca_Chamine',CHIMNEY_MOUTH),
                           ('Caldeira_Fumaca_Apito',WHISTLE_OUTLET),
                           ('Caldeira_Luz',Vector((0,-.337-.153-.15,CORE_HEIGHT)))]:
        empty=bpy.data.objects.new(name,None)
        scene.collection.objects.link(empty)
        empty.parent=obj
        empty.location=position
        empty.empty_display_type='ARROWS'
        empty.empty_display_size=.06
        empty['up_axis_unity_local']=[0.,1.,0.]
        empties.append(empty)
    bpy.context.view_layer.update()
    unwrap_atlas(meshes)
    report=inspect(meshes)
    print('GEOMETRY_REPORT '+json.dumps(report),flush=True)
    validate_motion(needle,wheel)
    ao=bake_ao(scene,meshes,materials)
    report['atlas_uv_coverage']=paint_atlas(meshes,ao)
    images=bind_atlas(materials)
    export_fbx(meshes+empties)
    validate_fbx(meshes+empties,report)
    preview(scene)
    set_state(materials,needle,False)
    set_view(scene,'34')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.shading.type='MATERIAL'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    # Pack as well as keep external textures: the .blend is portable.
    for image in images:
        image.pack()
        image.filepath=bpy.path.relpath(str(TEXTURES/image.name),start=str(SOURCE))
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'Caldeira_Ordem.blend'))
    if not args.no_render:
        for name,key,on in [('on_34','34',True),('on_front','front',True),
                            ('on_back','back',True),('off_34','34',False),('detail','detail',True)]:
            set_state(materials,needle,on)
            set_view(scene,key)
            scene.render.filepath=str(RENDERS/f'caldeira2_{name}.png')
            bpy.ops.render.render(write_still=True)
            assert Path(scene.render.filepath).is_file()
        set_state(materials,needle,False)
        set_view(scene,'34')
    report['textures']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (TEXTURES/'Caldeira_Albedo.png',TEXTURES/'Caldeira_Emission.png')}
    print('CALDEIRA_REPORT '+json.dumps(report),flush=True)
    print('DONE: BLEND, FBX, two 1024px atlases'+(' (renders skipped).' if args.no_render else ', five 1000px previews.'),flush=True)


if __name__=='__main__':
    main()
