"""Animate the left Hojicha44 assembly using the studio scene's design assets."""

import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "marketing/renders"))
import scene as studio

FPS = 24
DURATION = 12
@dataclass
class Flight:
    objects: list
    start: float
    duration: float
    altitude: float
    entry: tuple
    bend: tuple
    angles: tuple

    def bind(self):
        bpy.context.view_layer.update()
        lo, hi = map(Vector, studio.bbox_mm(self.objects))
        self.lift = Vector((0, 0, self.altitude * studio.SCALE))
        self.pivot = (lo + hi) / 2 + self.lift
        self.rest = [(obj, Matrix.Translation(self.lift) @ obj.matrix_world)
                     for obj in self.objects if obj.parent not in self.objects]

    def pose(self, time):
        progress = (time - self.start) / self.duration
        for obj in self.objects:
            obj.hide_render = progress < 0
        if progress < 0:
            return

        # One eased quadratic path, with zero velocity at both ends.
        approach = ease(progress)
        arc = .8 * approach * (1 - approach)
        displacement = (1 - approach) * Vector(self.entry) + arc * Vector(self.bend)
        tilt = .36 * (1 - approach)
        rotation = Euler(tuple(math.radians(a * tilt) for a in self.angles)).to_matrix()
        # Small pads can begin inside the composition. Ease them into
        # view so a hard visibility switch cannot flash a full-size pad.
        reveal = ease(progress / .19) if len(self.objects) == 1 and abs(self.altitude) in (32, 35) else 1
        transform = (Matrix.Translation(self.pivot + displacement)
                     @ rotation.to_4x4() @ Matrix.Scale(reveal, 4)
                     @ Matrix.Translation(-self.pivot))
        for obj, matrix in self.rest:
            obj.matrix_world = transform @ matrix


def ease(value):
    value = min(1.0, max(0.0, value))
    return value**3 * (10 + value * (-15 + value * 6))


def key_groups(objects):
    groups = {}
    for obj in objects:
        ref = re.search(r"SW_L\d{2}", obj.name)
        if ref is None:
            ref = next((re.search(r"SW_L\d{2}", group.name)
                        for group in obj.users_collection
                        if re.search(r"SW_L\d{2}", group.name)), None)
        if ref is None:
            raise ValueError(f"Missing switch reference for {obj.name}")
        groups.setdefault(ref[0], []).append(obj)
    return groups


def flights(parts):
    caps = key_groups(parts["caps"])
    switches = key_groups(parts["swbodies"])
    if len(caps) != 22 or caps.keys() != switches.keys():
        raise ValueError("Expected 22 matching cap and switch groups")

    def point(objects):
        low, high = map(Vector, studio.bbox_mm(objects))
        return (low + high) / 2

    tracks = [
        Flight(parts["tub"], -.48, 2.08, -54, (-.104, -.089, -.105),
               (0, 0, 0), (0, 0, 0)),
        Flight(parts["board"], .48, 1.86, -9, (.238, .092, -.016),
               (.007, -.058, .038), (-10, 16, 15)),
        Flight(parts["nano"], 1.13, 1.08, -5, (.15, .15, .075),
               (-.043, .027, .036), (25, 28, -38)),
        Flight(parts["encoder"], 1.31, .96, -4, (.17, -.107, .091),
               (.021, .066, .025), (-23, 19, 42)),
        Flight(parts["jack"], 1.43, .92, -7, (.203, .081, -.025),
               (-.011, .039, .012), (13, 12, -25)),
        Flight(parts["plate"], 1.55, 2.08, 20, (-.228, .141, .035),
               (.025, -.036, .04), (17, -16, -21)),
        Flight(parts["cover"], 3.53, 2.12, 72, (.218, -.116, .076),
               (.015, .066, .034), (-18, 18, 16)),
        Flight(parts["knob"], 6.00, 1.85, 96, (.179, -.109, .162),
               (.022, .032, .057), (22, -29, 95)),
    ]
    center = point(parts["tub"])
    for face, base_time, height in (("gaskets_b", .89, -32), ("gaskets", 1.88, 35)):
        pads = sorted(parts[face], key=lambda obj: point([obj]).x)
        for index, pad in enumerate(pads):
            radial = point([pad]) - center
            radial.z = 0
            radial.normalize()
            normal = Vector((-radial.y, radial.x, 0))
            entry = radial * .184 + Vector((0, 0, .079 if face == "gaskets" else .017))
            bend = normal * (.044 if index % 2 else -.044) + Vector((0, 0, .031))
            tracks.append(Flight([pad], base_time + .17 * (index // 2), 1.40, height,
                                 tuple(entry), tuple(bend), (18, 26, 55 * (-1)**index)))

    # Stagger the caps across the board by alternating between sides.
    ordered = sorted(caps, key=lambda ref: point(caps[ref]).x)
    wave = [ref for pair in zip(ordered, reversed(ordered)) for ref in pair][:22]
    for index, ref in enumerate(wave):
        side = -1 if index % 2 == 0 else 1
        depth = (point(caps[ref]).y - center.y) * 1.3
        tracks.extend((
            Flight(switches[ref], 2.50 + (index // 4) * .32 + (index % 4) * .016, 1.64, 51,
                   (side*.165, depth, .118), (-side*.043, -.035, .053),
                   (side*19, -side*27, side*32)),
            Flight(caps[ref], 4.16 + (index // 4) * .40 + (index % 4) * .018, 2.05, 96,
                   (side*.178, depth*.85, .189), (side*.014, .047*side, .062),
                   (-side*23, side*29, side*52)),
        ))
    for track in tracks:
        track.bind()
    return tracks


def main(args):
    studio.init_scene()
    scene = bpy.context.scene
    parts, _ = studio.build_keyboard(
        argparse.Namespace(shots="exploded", palette=False, hide_case=False,
                           hide_plate=False, hide_cover=False)
    )
    left = parts["L"]
    for group in parts["R"].values():
        if isinstance(group, list):
            for obj in group:
                obj.hide_render = True

    graphite = studio.pbr("Graphite enclosure", (.105, .095, .082), rough=.46)
    foam = studio.porous_foam("PORON", (.42, .31, .19))
    plate = studio.pbr("Plate illustration finish", (.35, .43, .43),
                       rough=.36, metal=.35)
    studio.assign(left["tub"] + left["cover"], graphite)
    studio.assign(left["gaskets"] + left["gaskets_b"], foam)
    studio.assign(left["plate"], plate)
    pcb_mask, pcb_material = left["pcb_art"]
    studio.assign([pcb_mask], pcb_material)

    # Keep the fine printed artwork readable through the orbit. Specular
    # highlights on thin copper and silk can turn entire lines light or dark.
    def matte_ink(material, colour=None):
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        bsdf = nodes["Principled BSDF"]
        base = bsdf.inputs["Base Color"]
        source = base.links[0].from_socket if base.is_linked else None
        ink = nodes.new("ShaderNodeEmission")
        if source:
            links.new(source, ink.inputs["Color"])
        else:
            ink.inputs["Color"].default_value = (*colour, 1)
        diffuse = nodes.new("ShaderNodeBsdfDiffuse")
        if source:
            links.new(source, diffuse.inputs["Color"])
        else:
            diffuse.inputs["Color"].default_value = (*colour, 1)
        blend = nodes.new("ShaderNodeMixShader")
        blend.inputs[0].default_value = .82
        links.new(diffuse.outputs[0], blend.inputs[1])
        links.new(ink.outputs[0], blend.inputs[2])
        output = next(node for node in nodes if node.type == "OUTPUT_MATERIAL")
        links.new(blend.outputs[0], output.inputs["Surface"])

    matte_ink(pcb_material)
    inks = {"pcb_silk": (.63, .65, .56), "pcb_copper": (.54, .39, .16)}
    for material in {obj.data.materials[0] for obj in left["board"]}:
        if material.name in inks:
            matte_ink(material, inks[material.name])

    tracks = flights(left)
    for track in tracks:
        track.pose(DURATION)
    objects = [obj for track in tracks for obj in track.objects]
    lo, hi = map(Vector, studio.bbox_mm(objects))
    center = (lo + hi) / 2

    studio.setup_world_and_lights("bright", center.x, center.y)
    for node in scene.world.node_tree.nodes:
        if node.type == "BACKGROUND" and node.inputs[1].default_value == 1.0:
            node.inputs[0].default_value = (.064, .052, .043, 1)
    for light in bpy.data.lights:
        light.energy *= 1.7
    camera = studio.add_cam("Assembly sweep", center + Vector((0, -.6, .28)), center)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = .405
    scene.camera = camera

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    if args.metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        gpu = [device for device in prefs.devices if device.type == "METAL"]
        if not gpu:
            raise RuntimeError("No Metal render device found")
        for device in prefs.devices:
            device.use = device.type == "METAL"
        scene.cycles.device = "GPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    # Cycles' persistent cache can lose material assignments as groups
    # enter the render. Rebuild the render scene for each frame.
    scene.render.use_persistent_data = False
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width * 16 // 9
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.fps = FPS
    scene.render.image_settings.compression = 12

    args.output.mkdir(parents=True, exist_ok=True)
    frames = args.frames or range(1, DURATION * FPS + 1)
    for frame in frames:
        filepath = args.output / f"{frame:04d}.png"
        if filepath.exists():
            continue
        t = (frame - 1) / FPS
        scene.frame_set(frame)
        for track in tracks:
            track.pose(t)
        drift = ease(t / 8)
        sweep = ease((t - 7.88) / 3.79)
        azimuth = math.radians(-17 + 6 * drift + 19 * sweep)
        pitch = math.radians(27 - 2 * drift + 7 * sweep)
        direction = Vector((math.sin(azimuth) * math.cos(pitch),
                            -math.cos(azimuth) * math.cos(pitch), math.sin(pitch)))
        camera.location = center + .65 * direction
        camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        scene.render.filepath = str(filepath)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--frames", type=int, nargs="+")
    main(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]))
