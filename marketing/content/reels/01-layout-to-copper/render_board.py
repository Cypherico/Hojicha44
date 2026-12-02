"""Render the board's final camera move with Blender's Cycles renderer."""
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]
ASSETS = ROOT / "marketing/renders/output/assets"


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = set(bpy.data.objects) - before
    correction = Matrix.Rotation(-math.pi/2, 4, "X")
    for obj in imported:
        if obj.parent not in imported:
            obj.matrix_world = correction @ obj.matrix_world
    bpy.context.view_layer.update()
    return imported


def main(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    board = load(ASSETS / "board/Hojicha44-Left.glb")
    meshes = [obj for obj in board if obj.type == "MESH"]
    assert meshes
    bounds = [obj.matrix_world @ Vector(v) for obj in meshes for v in obj.bound_box]
    low = Vector([min(v[i] for v in bounds) for i in range(3)])
    high = Vector([max(v[i] for v in bounds) for i in range(3)])
    width = high.x-low.x
    assert 130 < width < 200, width
    center = (low+high)*.5
    assert 100 < high.y-low.y < 130 and high.z-low.z < 30, (low, high)
    for obj in meshes:
        obj.color = (.095, .24, .145, 1) if max(obj.dimensions) > 120 else (.41, .43, .38, 1)
        if any(part in obj.name.lower() for part in ("nano", "mcu", "controller", "jst")):
            obj.color = (.22, .25, .22, 1)

    switch = load(ASSETS / "parts/choc.glb")
    templates = [(obj.data, obj.matrix_world.copy(), obj.name) for obj in switch if obj.type == "MESH"]
    for obj in switch:
        bpy.data.objects.remove(obj, do_unlink=True)
    placements = json.loads((ASSETS / "placements.json").read_text())["Left"]
    positions = [p for p in placements if re.fullmatch(r"SW_L\d\d", p["ref"])]
    assert len(positions) == 22
    for p in positions:
        rotation = Matrix.Rotation(math.radians(p["rot"]), 4, "Z")
        at = Matrix.Translation((p["x"], p["y"], 1.6))
        for mesh, local, name in templates:
            obj = bpy.data.objects.new(name, mesh)
            scene.collection.objects.link(obj)
            obj.matrix_world = at @ rotation @ local
            obj.color = (.78, .37, .20, 1) if "stem" in name.lower() else (.82, .76, .61, 1)

    lens = bpy.data.cameras.new("PCB orthographic")
    lens.type = "ORTHO"
    camera = bpy.data.objects.new("PCB orbit", lens)
    scene.collection.objects.link(camera)
    scene.camera = camera
    target = bpy.data.objects.new("PCB center", None)
    scene.collection.objects.link(target)
    target.location = center
    aim = camera.constraints.new("TRACK_TO")
    aim.target = target
    aim.track_axis = "TRACK_NEGATIVE_Z"
    aim.up_axis = "UP_Y"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.render.resolution_x = scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Studio ambient")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .71, .69, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .75
    for direction, strength in (((.35, -.55, -1), 2.30), ((-.6, .7, -1), .65)):
        source = bpy.data.lights.new("Studio sun", "SUN")
        source.energy, source.angle = strength, math.radians(14)
        light = bpy.data.objects.new("Studio sun", source)
        scene.collection.objects.link(light)
        light.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    materials = {}
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        color = tuple(round(c, 2) for c in obj.color)
        if color not in materials:
            material = bpy.data.materials.new(str(color))
            material.use_nodes = True
            bsdf = material.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = color
            bsdf.inputs["Roughness"].default_value = .43
            materials[color] = material
        if not obj.data.materials:
            obj.data.materials.append(materials[color])
        for slot in obj.material_slots:
            slot.link = "OBJECT"
            slot.material = materials[color]
    for frame, angle, pitch, scale in ((1, -5, 14, 1.25), (60, 31, 47, 1.22)):
        az, tilt = math.radians(angle), math.radians(pitch)
        camera.location = center + Vector((math.sin(az)*math.sin(tilt),
                                           -math.cos(az)*math.sin(tilt),
                                           math.cos(tilt)))*380
        lens.ortho_scale = width*scale
        camera.keyframe_insert("location", frame=frame)
        lens.keyframe_insert("ortho_scale", frame=frame)
    scene.frame_start, scene.frame_end = 1, 60
    scene.render.filepath = str(output / "board-")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--")+1]))
