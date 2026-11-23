"""Reusable orthographic, emission-only watercolor scene builder for Blender 5.3.

All textures stay external and unchanged. Animation is baked into ordinary
keyframes so the saved blend works without Python handlers. Only bpy, numpy,
and the Python standard library are needed. No lights, addons, or encoder.

Scene: paper_image (shared L0), out_start/out_end (seconds), pan/pan_y
(frame width/height fractions; positive pan_y moves camera down), push_in.
Layer: image (optional path), fit=cover/bottom, pos=(x,y) in bottom-left
frame coordinates plus width (frame-width fraction). Real PNG aspect is kept.
direction=(dx,dy) or 'radial', center=(x,y) in frame coordinates for radial.
paper_fill defaults True for ink; wet_edge defaults .12 with ink, .04 without.
rotate is degrees/second counterclockwise around the layer center; rotation
is its initial angle, rotate_step optionally quantizes time (clock ticks).
move=(dx,dy) is linear total displacement in frame-width fractions on both
axes; bob=(height fraction, seconds); glow_pulse=(seconds, amplitude) varies
emission around 1. Existing ether, sway, drift, parallax, extra_scale remain.
watercolor=(hex,hex) creates a procedural organic wash without a source PNG.
No blend is written unless blend_path is explicitly supplied by the caller.
"""
import argparse
import math
from pathlib import Path
import shutil
import struct
import sys

import bpy
import numpy as np


def ease(value):
    value = min(1.0, max(0.0, value))
    return value * value * (3.0 - 2.0 * value)


def srgb_to_linear(value):
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


class Graph:
    """Small socket helpers; numeric arguments become default input values."""
    def __init__(self, tree):
        self.tree = tree

    def node(self, kind, label=""):
        node = self.tree.nodes.new(kind)
        if label:
            node.label = node.name = label
        return node

    def put(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math(self, operation, a, b=None):
        node = self.node("ShaderNodeMath")
        node.operation = operation
        self.put(node.inputs[0], a)
        if b is not None:
            self.put(node.inputs[1], b)
        return node.outputs[0]

    def smooth(self, value, low, high):
        node = self.node("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        node.clamp = True
        for socket, item in zip(node.inputs[:5], (value, low, high, 0.0, 1.0)):
            self.put(socket, item)
        return node.outputs[0]

    def mix(self, factor, first, second, operation="MIX"):
        node = self.node("ShaderNodeMixRGB")
        node.blend_type = operation
        for socket, value in zip(node.inputs, (factor, first, second)):
            self.put(socket, value)
        return node.outputs[0]


def animate_value(node, start, end, scene, reverse=False):
    """Frame 1 is time zero; outgoing transitions finish on the last frame."""
    for frame in range(scene.frame_start, scene.frame_end + 1):
        time = (frame - 1) / scene.render.fps
        if reverse:
            time = (frame - 1) * (scene.frame_end / scene.render.fps) / max(1, scene.frame_end - 1)
        amount = ease((time - start) / (end - start))
        node.outputs[0].default_value = 1.08 * (1 - amount if reverse else amount)
        node.outputs[0].keyframe_insert("default_value", frame=frame)


def reveal_mask(graph, field, start, end, edge, scene, label, reverse=False):
    if start is None:
        return 1.0
    progress = graph.node("ShaderNodeValue", label)
    animate_value(progress, start, end, scene, reverse)
    # A centered front completes at p=1.08, even with the 0.10 color edge.
    # Fade its leading tip from zero so clamped field=0 pixels cannot leak
    # through before the configured start time.
    lower = graph.math("SUBTRACT", progress.outputs[0], edge * 0.5)
    upper = graph.math("ADD", progress.outputs[0], edge * 0.5)
    mask = graph.math("SUBTRACT", 1.0, graph.smooth(field, lower, upper))
    onset = graph.smooth(progress.outputs[0], 0.0, edge)
    return graph.math("MULTIPLY", mask, onset)


def reveal_field(graph, uv, direction, scale, detail, weight, offset, center=(0.5, 0.5)):
    separate = graph.node("ShaderNodeSeparateXYZ")
    graph.put(separate.inputs[0], uv)
    if direction == "radial":
        squares = [graph.math("POWER", graph.math("SUBTRACT", separate.outputs[i], center[i]), 2)
                   for i in range(2)]
        radius = math.hypot(max(center[0], 1-center[0]), max(center[1], 1-center[1]))
        gradient = graph.math("DIVIDE", graph.math("SQRT", graph.math("ADD", *squares)), radius)
    else:
        total = abs(direction[0]) + abs(direction[1])
        if total == 0:
            raise ValueError("direction must be a nonzero vector or 'radial'")
        axes = []
        for index, component in enumerate(direction):
            axis = separate.outputs[index]
            if component < 0:
                axis = graph.math("SUBTRACT", 1.0, axis)
            axes.append(graph.math("MULTIPLY", axis, abs(component) / total))
        gradient = graph.math("ADD", *axes)
    mapping = graph.node("ShaderNodeVectorMath")
    mapping.operation = "ADD"
    graph.put(mapping.inputs[0], uv)
    mapping.inputs[1].default_value = (offset, offset * 0.73, 0.0)
    noise = graph.node("ShaderNodeTexNoise", "Watercolor fibers")
    graph.put(noise.inputs["Vector"], mapping.outputs[0])
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.6
    # Expand the noise's central range before the weighted directional blend.
    spread = graph.node("ShaderNodeMapRange")
    graph.put(spread.inputs[0], noise.outputs["Fac"])
    spread.inputs[1].default_value = 0.25
    spread.inputs[2].default_value = 0.75
    spread.clamp = True
    field = graph.math("ADD", graph.math("MULTIPLY", gradient, weight),
                       graph.math("MULTIPLY", spread.outputs[0], 1.0 - weight))
    normalize = graph.node("ShaderNodeMapRange")
    graph.put(normalize.inputs[0], field)
    normalize.inputs[1].default_value = 0.16
    normalize.inputs[2].default_value = 0.84
    normalize.clamp = True
    return normalize.outputs[0]


def ether_color(graph, color, image, settings, scene):
    # The specified HSV thresholds are sRGB thresholds. Decode the image's
    # linear shader color back to sRGB before classifying blue ether pixels.
    channels = graph.node("ShaderNodeSeparateColor")
    graph.put(channels.inputs[0], color)
    encoded = graph.node("ShaderNodeCombineColor")
    for index in range(3):
        linear = channels.outputs[index]
        low = graph.math("MULTIPLY", linear, 12.92)
        high = graph.math("SUBTRACT", graph.math("MULTIPLY",
                           graph.math("POWER", linear, 1 / 2.4), 1.055), 0.055)
        use_high = graph.math("GREATER_THAN", linear, 0.0031308)
        result = graph.math("ADD", graph.math("MULTIPLY", low,
                            graph.math("SUBTRACT", 1.0, use_high)),
                            graph.math("MULTIPLY", high, use_high))
        graph.put(encoded.inputs[index], result)
    hsv = graph.node("ShaderNodeSeparateColor", "Ether HSV in sRGB")
    hsv.mode = "HSV"
    graph.put(hsv.inputs[0], encoded.outputs[0])
    conditions = [graph.math("GREATER_THAN", hsv.outputs[0], settings["hue"][0]),
                  graph.math("LESS_THAN", hsv.outputs[0], settings["hue"][1]),
                  graph.math("GREATER_THAN", hsv.outputs[1], settings["saturation"]),
                  graph.math("GREATER_THAN", hsv.outputs[2], settings["value"])]
    mask = conditions[0]
    for condition in conditions[1:]:
        mask = graph.math("MULTIPLY", mask, condition)
    pulse = graph.node("ShaderNodeValue", "Ether pulse 1.00 to 1.25")
    for frame in range(1, scene.frame_end + 1):
        time = (frame - 1) / scene.render.fps
        pulse.outputs[0].default_value = settings["amplitude"] * (
            0.5 - 0.5 * math.cos(2 * math.pi * time / settings["period"]))
        pulse.outputs[0].keyframe_insert("default_value", frame=frame)
    intensity = graph.math("ADD", 1.0, graph.math("MULTIPLY", mask, pulse.outputs[0]))
    return graph.mix(1.0, color, intensity, "MULTIPLY")


def rgb_hex(value):
    return tuple(srgb_to_linear(int(value.lstrip("#")[i:i+2], 16) / 255)
                 for i in (0, 2, 4)) + (1.0,)


def paper_sample(graph, config):
    """The same cover crop in screen space for L0 and every ink underpainting."""
    image = bpy.data.images.load(str(config["paper_image"]), check_existing=True)
    screen = graph.node("ShaderNodeTexCoord").outputs["Window"]
    aspect = image.size[0] / image.size[1]
    frame_aspect = config["resolution"][0] / config["resolution"][1]
    sx, sy = min(1.0, frame_aspect / aspect), min(1.0, aspect / frame_aspect)
    mapping = graph.node("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY_ADD"
    graph.put(mapping.inputs[0], screen)
    mapping.inputs[1].default_value = (sx, sy, 1)
    mapping.inputs[2].default_value = ((1-sx)/2, (1-sy)/2, 0)
    texture = graph.node("ShaderNodeTexImage", "Screen-fixed paper")
    texture.image = image
    graph.put(texture.inputs[0], mapping.outputs[0])
    return texture.outputs["Color"]


def make_material(image, layer, config, scene):
    material = bpy.data.materials.new(layer["name"] + " | ink and watercolor")
    material.use_nodes = True
    material.surface_render_method = "BLENDED"
    material.use_transparent_shadow = False
    material.node_tree.nodes.clear()
    graph = Graph(material.node_tree)
    coords = graph.node("ShaderNodeTexCoord")
    uv = coords.outputs["UV"]
    if layer.get("paper"):
        color, alpha = paper_sample(graph, config), 1.0
    elif layer.get("watercolor"):
        wash = layer["watercolor"]
        separate = graph.node("ShaderNodeSeparateXYZ")
        graph.put(separate.inputs[0], uv)
        distance = graph.math("SQRT", graph.math("ADD", *[
            graph.math("POWER", graph.math("MULTIPLY", graph.math("SUBTRACT", separate.outputs[i], 0.5), 2), 2)
            for i in range(2)]))
        noise = graph.node("ShaderNodeTexNoise", "Organic wash boundary")
        graph.put(noise.inputs[0], uv)
        noise.inputs["Scale"].default_value = layer.get("wash_lobes", 3.2)
        noise.inputs["Detail"].default_value = 4.0
        fibers = graph.node("ShaderNodeTexNoise", "Soft branching wash fringe")
        graph.put(fibers.inputs[0], uv)
        fibers.inputs["Scale"].default_value = 24.0
        fibers.inputs["Detail"].default_value = 5.0
        grain = graph.node("ShaderNodeTexNoise", "Pigment granulation")
        graph.put(grain.inputs[0], uv)
        grain.inputs["Scale"].default_value = 180.0
        grain.inputs["Detail"].default_value = 2.0
        # Strong low-frequency lobes, with finer feathering at the perimeter.
        pools = graph.smooth(noise.outputs["Fac"], 0.28, 0.72)
        distortion = graph.math("MULTIPLY", graph.math("SUBTRACT", pools, 0.5),
                                layer.get("wash_distortion", 0.65))
        distortion = graph.math("MULTIPLY", distortion,
                                graph.math("SUBTRACT", 1.0, graph.smooth(distance, 0.82, 1.0)))
        fringe = graph.math("MULTIPLY", graph.math("SUBTRACT", fibers.outputs["Fac"], 0.5), 0.12)
        field = graph.math("ADD", graph.math("ADD", distance, distortion), fringe)
        # Keep the central pool connected; lobes feather outwards instead of
        # punching dry holes through the lettering.
        field = graph.math("MINIMUM", field, graph.math("MULTIPLY", distance, 1.04))
        alpha = graph.math("SUBTRACT", 1.0, graph.smooth(field, 0.68, 0.73))
        # A narrow pigment deposit inside the wet boundary, never black.
        rim = graph.math("MULTIPLY", graph.smooth(field, 0.64, 0.67),
                         graph.math("SUBTRACT", 1.0, graph.smooth(field, 0.68, 0.70)))
        value = graph.math("ADD", graph.math("MULTIPLY", graph.smooth(pools, 0.15, 0.85), 0.80),
                           graph.math("MULTIPLY", grain.outputs["Fac"], 0.20))
        value = graph.math("MULTIPLY", value, graph.math("SUBTRACT", 1.0, rim))
        color = graph.mix(value, rgb_hex(wash[0]), rgb_hex(wash[1]))
    else:
        texture = graph.node("ShaderNodeTexImage", "Original unmodified sRGB PNG")
        texture.image = image
        texture.interpolation = "Linear"
        texture.extension = "CLIP"
        graph.put(texture.inputs[0], uv)
        color, alpha = texture.outputs["Color"], texture.outputs["Alpha"]
    if "alpha" in layer:
        alpha = graph.smooth(alpha, *layer["alpha"])
    # Optional clock ring band clipping/shading in screen space, unaffected by rotation.
    if "clock_band" in layer:
        center, band, shade = layer["clock_band"]
        separate = graph.node("ShaderNodeSeparateXYZ")
        graph.put(separate.inputs[0], coords.outputs["Window"])
        delta = graph.math("SUBTRACT", separate.outputs[1], center)
        alpha = graph.math("MULTIPLY", alpha, graph.math("GREATER_THAN", graph.math("ABSOLUTE", delta), band))
        lower = graph.math("LESS_THAN", delta, 0)
        color = graph.mix(1.0, color, graph.math("SUBTRACT", 1.0, graph.math("MULTIPLY", lower, 1-shade)), "MULTIPLY")
    direction = layer.get("direction", (0.6, 0.4))
    if layer.get("color_start") is not None:
        # Radial centers are defined in frame coordinates, even on moving pieces.
        field_uv = coords.outputs["Window"] if direction == "radial" else uv
        center = layer.get("center", (0.5, 0.5))
        ink_field = reveal_field(graph, field_uv, direction, 3.5, 8.0, 0.6, 0.0, center)
        color_field = reveal_field(graph, field_uv, direction, 2.2, 6.0, 0.5, 4.71, center)
        color_mask = reveal_mask(graph, color_field, layer["color_start"], layer["color_end"], 0.10, scene, "Color bloom")
        has_ink = layer.get("ink_start") is not None
        line_mask, ink = 0.0, 0.0
        if has_ink:
            luminance = graph.node("ShaderNodeRGBToBW")
            graph.put(luminance.inputs[0], color)
            ink = graph.math("SUBTRACT", 1.0, graph.smooth(luminance.outputs[0], 0.16, 0.40))
            line_mask = reveal_mask(graph, ink_field, layer["ink_start"], layer["ink_end"], 0.03, scene, "Ink drawing")
        if config.get("out_start") is not None:
            start, end = config["out_start"], config["out_end"]
            color_out = reveal_mask(graph, color_field, start, start + (end-start)*(0.65 if has_ink else 1.0),
                                    0.10, scene, "Color recedes", True)
            color_mask = graph.math("MULTIPLY", color_mask, color_out)
            if has_ink:
                ink_out = reveal_mask(graph, ink_field, start+(end-start)*0.35, end, 0.03, scene, "Ink recedes", True)
                line_mask = graph.math("MULTIPLY", line_mask, ink_out)
        ink_mask = graph.math("MULTIPLY", ink, line_mask)
        fill = has_ink and layer.get("paper_fill", True)
        coverage = graph.math("MAXIMUM", line_mask if fill else ink_mask, color_mask)
        alpha = graph.math("MULTIPLY", alpha, coverage)
        wet = graph.math("MULTIPLY", graph.math("MULTIPLY", color_mask, graph.math("SUBTRACT", 1.0, color_mask)), 4.0)
        hsv = graph.node("ShaderNodeHueSaturation", "Wet edge saturation only")
        graph.put(hsv.inputs["Color"], color)
        graph.put(hsv.inputs["Saturation"], graph.math("ADD", 1.0, graph.math("MULTIPLY", wet, layer.get("wet_edge", 0.12 if has_ink else 0.04))))
        hsv.inputs["Value"].default_value = 1.0
        color = hsv.outputs[0]
        if layer.get("ether"):
            color = ether_color(graph, color, image, layer["ether"], scene)
        ink_color = rgb_hex(config.get("ink_color", "1F2B36"))
        under = graph.mix(ink, paper_sample(graph, config), ink_color) if fill else ink_color
        if has_ink:
            color = graph.mix(color_mask, under, color)
    else:
        if layer.get("ether"):
            color = ether_color(graph, color, image, layer["ether"], scene)
        if not layer.get("paper") and config.get("out_start") is not None:
            field_uv = coords.outputs["Window"] if direction == "radial" else uv
            field = reveal_field(graph, field_uv, direction, 2.2, 6.0, 0.5, 4.71,
                                 layer.get("center", (0.5, 0.5)))
            mask = reveal_mask(graph, field, config["out_start"], config["out_end"],
                               0.10, scene, "Static artwork recedes", True)
            alpha = graph.math("MULTIPLY", alpha, mask)
    emission = graph.node("ShaderNodeEmission")
    graph.put(emission.inputs[0], color)
    emission.inputs[1].default_value = 1.0
    if layer.get("glow_pulse"):
        period, amplitude = layer["glow_pulse"]
        for frame in range(1, scene.frame_end + 1):
            time = (frame-1) / scene.render.fps
            emission.inputs[1].default_value = 1 + amplitude * math.sin(2*math.pi*time/period)
            emission.inputs[1].keyframe_insert("default_value", frame=frame)
    transparent = graph.node("ShaderNodeBsdfTransparent")
    mix = graph.node("ShaderNodeMixShader")
    graph.put(mix.inputs[0], alpha)
    graph.put(mix.inputs[1], transparent.outputs[0])
    graph.put(mix.inputs[2], emission.outputs[0])
    output = graph.node("ShaderNodeOutputMaterial")
    graph.put(output.inputs["Surface"], mix.outputs[0])
    for index, node in enumerate(material.node_tree.nodes):
        node.location = ((index // 8) * 220, -(index % 8) * 170)
    return material


def make_plane(name, width, height, z, bottom=None):
    # A bottom-centered local origin makes foreground sway physically coherent.
    y0 = -height / 2 if bottom is None else 0.0
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-width/2, y0, 0), (width/2, y0, 0),
                      (width/2, y0+height, 0), (-width/2, y0+height, 0)],
                     [], [(0, 1, 2, 3)])
    mesh.uv_layers.new(name="UVMap")
    for loop, uv in zip(mesh.uv_layers.active.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = uv
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (0, 0 if bottom is None else bottom, z)
    return obj


def paper_compositor(scene, image, strength, config):
    # Normalize luminance rather than tinting every layer with parchment yellow.
    pixels = np.empty(image.size[0] * image.size[1] * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgb = pixels.reshape(-1, 4)[:, :3]
    mean_luminance = float(np.mean(rgb @ np.array([0.2126, 0.7152, 0.0722])))
    tree = bpy.data.node_groups.new("Paper grain across the painting", "CompositorNodeTree")
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = tree
    graph = Graph(tree)
    source = graph.node("CompositorNodeRLayers")
    paper = graph.node("CompositorNodeImage")
    paper.image = image
    scale = graph.node("CompositorNodeScale")
    scale.inputs["Type"].default_value = "Render Size"
    scale.inputs["Frame Type"].default_value = "Crop"
    graph.put(scale.inputs[0], paper.outputs["Image"])
    # Composite the background after EEVEE: temporal antialiasing must never
    # resample the shared paper differently at two camera positions/frames.
    over = graph.node("CompositorNodeAlphaOver", "Fixed paper behind artwork")
    over.inputs["Factor"].default_value = 1.0
    graph.put(over.inputs["Background"], scale.outputs[0])
    graph.put(over.inputs["Foreground"], source.outputs["Image"])
    bw = graph.node("CompositorNodeRGBToBW")
    graph.put(bw.inputs[0], scale.outputs[0])
    normalize = graph.node("ShaderNodeMath")
    normalize.operation = "DIVIDE"
    graph.put(normalize.inputs[0], bw.outputs[0])
    normalize.inputs[1].default_value = mean_luminance
    multiply = graph.node("ShaderNodeMix", "Normalized grain, 25 percent")
    multiply.data_type = "RGBA"
    multiply.blend_type = "MULTIPLY"
    multiply.inputs[0].default_value = strength
    graph.put(multiply.inputs[6], over.outputs[0])
    graph.put(multiply.inputs[7], normalize.outputs[0])
    output = graph.node("NodeGroupOutput")
    result = multiply.outputs[2]
    if config.get("fade_black_start") is not None:
        fade = graph.node("ShaderNodeValue", "Fade entire frame to black")
        for frame in range(1, scene.frame_end+1):
            time = (frame-1)*config["duration"]/max(1, scene.frame_end-1)
            fade.outputs[0].default_value = 1-ease((time-config["fade_black_start"])/(config["fade_black_end"]-config["fade_black_start"]))
            fade.outputs[0].keyframe_insert("default_value", frame=frame)
        darken = graph.node("ShaderNodeMix")
        darken.data_type = "RGBA"
        darken.blend_type = "MULTIPLY"
        darken.inputs[0].default_value = 1
        graph.put(darken.inputs[6], result)
        graph.put(darken.inputs[7], fade.outputs[0])
        result = darken.outputs[2]
    graph.put(output.inputs[0], result)
    for index, node in enumerate(tree.nodes):
        node.location = (index * 210, 0)


def build_scene(config):
    """Build an arbitrary layered scene from a config dict and return bpy's scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = config["name"]
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = config["resolution"]
    scene.render.resolution_percentage = 100
    scene.render.fps = config["fps"]
    scene.frame_start = 1
    scene.frame_end = round(config["duration"] * config["fps"])
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 25
    # Frame-dependent output dithering otherwise changes pure-paper PNGs by 1 LSB.
    scene.render.dither_intensity = 0.0
    scene.render.film_transparent = True
    scene.render.use_file_extension = True
    scene.render.use_compositing = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.world = bpy.data.worlds.new("Black world | no lights")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    width = config["frame_width"]
    height = width * config["resolution"][1] / config["resolution"][0]
    camera_data = bpy.data.cameras.new("Orthographic camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = width
    camera_data.lens = 50
    camera_data.clip_start, camera_data.clip_end = 0.1, 100
    camera = bpy.data.objects.new("Camera | slow push and pan", camera_data)
    bpy.context.collection.objects.link(camera)
    camera.location = (0, 0, 20)
    camera.rotation_euler = (0, 0, 0)  # Camera local -Z points at the XY artwork.
    scene.camera = camera
    paper_image = bpy.data.images.load(str(config["paper_image"]), check_existing=True)
    layers = [dict(name="L0_paper", paper=True)] + [layer for layer in config["layers"]
                                                     if layer["name"] != "L0_paper"]
    for index, layer in enumerate(layers):
        is_paper = layer.get("paper", False)
        image = None
        if not layer.get("watercolor") and not is_paper:
            image = bpy.data.images.load(str(layer.get("image", Path(config["image_dir"]) / (layer["name"] + ".png"))), check_existing=True)
            image.colorspace_settings.name = "sRGB"
            image.alpha_mode = "STRAIGHT"
        aspect = (image.size[0] / image.size[1]) if image else layer.get("aspect", width/height)
        bottom = None
        if is_paper:
            plane_width, plane_height = width, height
        elif "pos" in layer or layer.get("fit", "cover") != "cover":
            plane_width = width * layer["width"]
            plane_height = plane_width / aspect
            if "pos" not in layer:
                bottom = -height/2 + layer.get("bottom", 0.0)*height
        else:
            plane_width = max(width, height*aspect)*layer.get("overscan", 1.1)
            plane_height = plane_width/aspect
        # Rotation always uses the artwork center; sway retains the bottom pivot.
        pivot_bottom = bottom if bottom is not None and not layer.get("rotate") else None
        obj = make_plane(layer["name"], plane_width, plane_height, index*0.1, pivot_bottom)
        if bottom is not None and pivot_bottom is None:
            obj.location.y = bottom + plane_height/2
        if "pos" in layer:
            obj.location.x = (layer["pos"][0]-0.5)*width
            obj.location.y = (layer["pos"][1]-0.5)*height
        obj.data.materials.append(make_material(image, layer, config, scene))
        if is_paper:
            obj.hide_render = True  # Exact background is supplied by the compositor.
            obj.parent = camera
            obj.location = (0, 0, -20)
            for frame in range(1, scene.frame_end+1):
                progress = ease((frame-1)/max(1, scene.frame_end-1))
                scale = 1-config.get("push_in", 0)*progress
                obj.scale = (scale, scale, 1)
                obj.keyframe_insert("scale", frame=frame)
            continue
        base_x, base_y = obj.location.x, obj.location.y
        for frame in range(1, scene.frame_end + 1):
            time = (frame-1)/config["fps"]
            linear = (frame-1)/max(1, scene.frame_end-1)
            progress = ease(linear)
            pan = width*config.get("pan", 0)*progress
            move = layer.get("move", (0, 0))
            amplitude, period = layer.get("bob", (0, 1))
            obj.location.x = base_x + pan*layer.get("parallax", 0) + width*layer.get("drift", 0)*progress + width*move[0]*linear
            obj.location.y = base_y - height*config.get("pan_y", 0)*progress*layer.get("parallax", 0) + width*move[1]*linear + height*amplitude*math.sin(2*math.pi*time/period)
            obj.keyframe_insert("location", frame=frame)
            scale = 1 + layer.get("extra_scale", 0)*progress
            obj.scale = (scale, scale, 1)
            obj.keyframe_insert("scale", frame=frame)
            rotation_time = math.floor(time/layer["rotate_step"])*layer["rotate_step"] if layer.get("rotate_step") else time
            obj.rotation_euler.z = math.radians(layer.get("rotation", 0) + layer.get("rotate", 0)*rotation_time + layer.get("sway_degrees", 0)*math.sin(2*math.pi*time/layer.get("sway_period", 5)))
            obj.keyframe_insert("rotation_euler", frame=frame)
        print(f"LAYER {layer['name']}: {tuple(image.size) if image else 'procedural'}; plane {plane_width:.3f} x {plane_height:.3f}", flush=True)
    for frame in range(1, scene.frame_end + 1):
        progress = ease((frame-1)/max(1, scene.frame_end-1))
        camera.location.x = width*config.get("pan", 0)*progress
        camera.location.y = -height*config.get("pan_y", 0)*progress
        camera.keyframe_insert("location", frame=frame)
        camera_data.ortho_scale = width*(1-config.get("push_in", 0)*progress)
        camera_data.keyframe_insert("ortho_scale", frame=frame)
    paper_compositor(scene, paper_image, config.get("paper_grain", 0.25), config)
    scene.frame_set(1)
    scene.render.filepath = str(Path(config["output_dir"]) / "frames") + "/"
    scene["prototype_engine"] = "EEVEE; emission-only; no lights"
    scene["prototype_timing"] = f"Frame 1 = 0s; {config['fps']} fps; {scene.frame_end} frames"
    return scene


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="Render at 50 percent")
    parser.add_argument("--frames", help="Inclusive range, e.g. 15-60")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.frames:
        try:
            first, last = map(int, args.frames.split("-"))
            if not 1 <= first <= last:
                raise ValueError
            args.frames = (first, last)
        except ValueError:
            parser.error("--frames must be a positive inclusive range, e.g. 15-60")
    return args


def verify_frames(output_dir, expected=240, checks=(90, 238), resolution=(1920, 1080)):
    """Read each PNG IHDR using Blender's Python, then copy exact check frames."""
    output_dir = Path(output_dir)
    frames_dir = output_dir / "frames"
    for frame in range(1, expected + 1):
        path = frames_dir / f"{frame:04d}.png"
        with path.open("rb") as stream:
            header = stream.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", header[16:24]) != tuple(resolution):
            raise RuntimeError(f"Invalid PNG or wrong resolution: {path}")
    for frame in checks:
        shutil.copyfile(frames_dir / f"{frame:04d}.png", output_dir / f"check_{frame:04d}.png")
    print(f"VERIFIED: {expected}/{expected} PNGs, {resolution[0]}x{resolution[1]}, frames 0001.png..{expected:04d}.png", flush=True)
    print("CHECKS: " + ", ".join(f"check_{f:04d}.png" for f in checks), flush=True)


def render(scene, config, preview=False, frames=None):
    """Render the inclusive PNG range; optionally save a full-resolution blend."""
    output_dir = Path(config["output_dir"])
    frames_dir = output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_percentage = 100
    bpy.context.preferences.filepaths.save_version = 0
    # Establish the blend directory before converting image paths. Converting
    # while the file is still untitled can invalidate compositor image caches.
    if config.get("blend_path"):
        bpy.ops.wm.save_as_mainfile(filepath=str(config["blend_path"]))
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_as_mainfile(filepath=str(config["blend_path"]))
    scene.render.resolution_percentage = 50 if preview else 100
    first, last = frames or (scene.frame_start, scene.frame_end)
    if not scene.frame_start <= first <= last <= scene.frame_end:
        raise ValueError(f"Frame range must be within {scene.frame_start}-{scene.frame_end}")
    scene.frame_start, scene.frame_end = first, last
    scene.render.filepath = str(frames_dir) + "/"
    # One animation render retains the render context between frames.
    bpy.ops.render.render(animation=True)
    print(f"RENDER_COMPLETE {first:04d}-{last:04d} {scene.render.resolution_percentage}%", flush=True)
    if not preview and first == 1 and last == round(config["duration"] * config["fps"]):
        verify_frames(output_dir, last, config.get("checks", (min(90, last), max(1, last-2))), config["resolution"])
