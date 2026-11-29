"""Render actual CadQuery STL exports with matching orthographic cameras."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.47
    return mat


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_light(name, location, power, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size = power, "DISK", size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    point_at(obj, (0, 0, 0))


def render(mesh_dir, parts, dest, vector, scale, *, accessory_scene=False, target=(0, 0, 0)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for part in parts:
        name = f"{part}.stl" if accessory_scene else f"Hojicha44-Left-{part}.stl"
        bpy.ops.wm.stl_import(filepath=str(mesh_dir / name), global_scale=0.001)
        obj = bpy.context.object
        obj.location = (-0.060, -0.004, 0)
        colors = {
            "tub": (0.31, 0.25, 0.20),
            "cover": (0.55, 0.48, 0.40),
            "rest": (0.26, 0.081, 0.038),
        }
        color = colors[part]
        obj.data.materials.append(material(part, color))

    data = bpy.data.cameras.new("Orthographic")
    data.type = "ORTHO"
    data.ortho_scale = scale
    camera = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(camera)
    camera.location = vector
    point_at(camera, target)
    scene.camera = camera

    add_light("Key", (-0.16, -0.15, 0.23), 3.2, 0.24)
    add_light("Fill", (0.15, 0.13, 0.15), 1.7, 0.21)
    add_light("Front", (0.10, -0.21, 0.045), 0.65, 0.16)
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.23, 0.21, 1)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 2000
    scene.render.resolution_y = 1250
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.render.filepath = str(dest)
    bpy.ops.render.render(write_still=True)


def main():
    meshes, assets = map(Path, sys.argv[sys.argv.index("--") + 1:])
    for name, folder, parts in (
        ("flat", "flat", ("tub", "cover")),
        ("tent", "tent", ("tub", "cover")),
    ):
        render(meshes / folder, parts, assets / f"cad-{name}.png",
               (-0.035, -0.29, 0.085), 0.193,
               accessory_scene=True, target=(0, 0, 0.012))
    render(meshes / "flat", ("tub",), assets / "cad-interior.png",
           (-0.115, -0.21, 0.29), 0.224,
           accessory_scene=True, target=(0, 0, 0.005))
    render(meshes / "wrist", ("tub", "cover", "rest"), assets / "cad-wrist.png",
           (0.085, -0.25, 0.39), 0.320,
           accessory_scene=True, target=(0, -0.031, 0.005))


if __name__ == "__main__":
    main()
