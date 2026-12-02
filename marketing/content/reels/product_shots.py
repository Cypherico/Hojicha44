"""Render shared Hojicha44 assets for the vertical showcase reels."""

import argparse
import math
from pathlib import Path
from types import SimpleNamespace
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "marketing/renders"))
import scene as studio


def save(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def top_assets(parts, scene, output, *, nano_only=False):
    # Undo the studio splay and tent so CAD millimetres and pixels register.
    for side in ("L", "R"):
        pose = bpy.data.objects[f"pose_{side}"]
        pose.rotation_euler = (0, 0, 0)
        pose.location.x += (.005 if side == "L" else -.005)
    bpy.context.view_layer.update()

    lo, hi = studio.bbox_mm(parts["L"]["tub"])
    center = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
    studio.setup_world_and_lights("bright", center.x, center.y)
    camera = studio.add_cam("Section registration", center + Vector((0, 0, .55)), center)
    camera.rotation_euler = (0, 0, 0)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = .191
    scene.camera = camera
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x, scene.render.resolution_y = 1250, 1040
    for side in parts:
        for group in parts[side].values():
            for obj in group:
                obj.hide_render = True
    for name in (("nano",) if nano_only else ("cover", "caps", "nano")):
        for obj in parts["L"][name]:
            obj.hide_render = False
        save(scene, output / f"{name}.png")
        for obj in parts["L"][name]:
            obj.hide_render = True

    if nano_only:
        return

    for group in parts["L"].values():
        for obj in group:
            obj.hide_render = False
    save(scene, output / "left.png")
    for group in parts["R"].values():
        for obj in group:
            obj.hide_render = False
    lo, hi = studio.bbox_mm(parts["L"]["tub"] + parts["R"]["tub"])
    center = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
    camera.location = center + Vector((0, 0, .55))
    camera.data.ortho_scale = .355
    scene.render.resolution_x, scene.render.resolution_y = 1600, 750
    save(scene, output / "pair.png")
    import json
    (output / "projection.json").write_text(json.dumps({
        "left_center": [(lo_l + hi_l) * 500 for lo_l, hi_l in zip(
            *studio.bbox_mm(parts["L"]["tub"]))][:2],
        "pair_center": list(center * 1000)[:2],
    }))


def lamp(parts, scene, args):
    for group in parts["R"].values():
        for obj in group:
            obj.hide_render = True
    lo, hi = map(Vector, studio.bbox_mm(parts["L"]["tub"]))
    center = (lo + hi) / 2

    studio.setup_world_and_lights("dark", center.x, center.y)
    for light in list(bpy.data.objects):
        if light.type == "LIGHT":
            bpy.data.objects.remove(light, do_unlink=True)
    for node in scene.world.node_tree.nodes:
        if node.type == "BACKGROUND":
            if node.inputs[1].default_value == 1:
                node.inputs[0].default_value = (.021, .024, .023, 1)
            else:
                node.inputs[0].default_value = (.68, .73, .72, 1)
                node.inputs[1].default_value = .32
    scene.view_settings.view_transform = "AgX"

    target = Vector((center.x + .015, center.y - .004, .002))
    camera = studio.add_cam("Locked macro", target + Vector((.27, -.30, .23)), target)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = .218
    scene.camera = camera

    bpy.ops.mesh.primitive_plane_add(size=5, location=(center.x, center.y, lo.z - .002))
    studio.assign([bpy.context.object], studio.pbr("Charcoal plinth", (.050, .049, .043), rough=.78))

    strip = bpy.data.lights.new("Moving strip", "AREA")
    strip.shape = "RECTANGLE"
    strip.size, strip.size_y = .172, .035
    strip.energy = 2.65
    strip.color = (1, .89, .75)
    light = bpy.data.objects.new(strip.name, strip)
    scene.collection.objects.link(light)

    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width * 16 // 9
    for index in args.frames or range(49):
        progress = index / 48
        slide = progress * progress * (3 - 2 * progress)
        light.location = (center.x + .119 - .178 * slide,
                          center.y - .024 + .113 * slide, .075 + .018 * math.sin(math.pi * slide))
        grazing = Vector((light.location.x, light.location.y + .025, .001))
        light.rotation_euler = (grazing - light.location).to_track_quat("-Z", "Y").to_euler()
        light.rotation_euler.rotate_axis("Z", math.radians(56))
        save(scene, args.output / f"{index:03}.png")


def main(args):
    studio.init_scene()
    scene = bpy.context.scene
    parts, _ = studio.build_keyboard(
        SimpleNamespace(shots="", palette=False, hide_cover=False, hide_case=False, hide_plate=False)
    )
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = False
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 12
    args.output.mkdir(parents=True, exist_ok=True)
    if args.shot in ("top", "nano"):
        top_assets(parts, scene, args.output, nano_only=args.shot == "nano")
    else:
        lamp(parts, scene, args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shot", choices=("top", "nano", "lamp"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--frames", type=int, nargs="+")
    main(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]))
