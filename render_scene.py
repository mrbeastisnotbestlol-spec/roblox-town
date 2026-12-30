"""Headless Blender render script for a blocky Roblox-style "In this town" scene.

Builds a low-poly town street, houses, streetlamps and two blocky characters
with walking/talking keyframes, then renders 720x1280 @ 24fps PNG frames to
/tmp/frames/frame_####.png using the fast Workbench engine (flat lighting,
zero raytracing). Camera cuts are timed to subtitles.srt so the edit is synced
to the narration. Progress is printed every 100 frames.
"""

import math
import os
import re

import bpy
from mathutils import Vector

FRAME_DIR = "/tmp/frames"
FRAME_PATTERN = "frame_####.png"
FPS = 24
SECONDS = 60
TOTAL_FRAMES = SECONDS * FPS
WIDTH, HEIGHT = 720, 1280
SRT_FILE = "subtitles.srt"
TARGET = (0.0, 0.0, 3.0)  # point all cameras at the center of the street

CAM_POSITIONS = [
    (26, -20, 16),
    (-24, -16, 15),
    (8, -30, 13),
    (-8, -32, 12),
    (0, -36, 18),
    (22, -10, 14),
]


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for mesh in bpy.data.meshes:
        bpy.data.meshes.remove(mesh)
    for mat in bpy.data.materials:
        bpy.data.materials.remove(mat)


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.75
    return mat


def cube(name, size, location, rotation=(0.0, 0.0, 0.0), color=(0.5, 0.5, 0.5)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.rotation_euler = rotation
    obj.data.materials.append(material(name, color))
    return obj


def look_at(location, target=TARGET):
    direction = Vector(target) - Vector(location)
    return direction.to_track_quat("-Z", "Y").to_euler()


def add_sun():
    bpy.ops.object.light_add(type="SUN", location=(15, -15, 40))
    bpy.context.active_object.data.energy = 4.0


def build_town():
    # ground
    cube("ground", (110, 110, 2), (0, 0, -1), color=(0.28, 0.32, 0.30))
    # road
    cube("road", (16, 220, 0.8), (0, 0, -0.9), color=(0.22, 0.22, 0.24))
    # sidewalks
    cube("sidewalk_l", (5, 220, 0.8), (-11, 0, -0.9), color=(0.68, 0.68, 0.70))
    cube("sidewalk_r", (5, 220, 0.8), (11, 0, -0.9), color=(0.68, 0.68, 0.70))

    # houses along the back of the street
    for i, x in enumerate((-28, -12, 4, 20)):
        cube(f"house_{i}", (10, 10, 10), (x, 17, 4), color=(0.92, 0.86, 0.62))
        cube(f"roof_{i}", (11.5, 11.5, 4), (x, 17, 11), color=(0.78, 0.22, 0.18))
        cube(f"window_{i}a", (1.4, 0.22, 2), (x + 4.4, 21.7, 5.2), color=(0.05, 0.05, 0.08))
        cube(f"window_{i}b", (1.4, 0.22, 2), (x - 4.4, 21.7, 5.2), color=(0.05, 0.05, 0.08))
        cube(f"door_{i}", (1.8, 0.22, 3), (x, 21.7, 1.4), color=(0.25, 0.15, 0.1))

    # streetlamps along the front of the street
    for i, x in enumerate((-32, -16, 0, 16, 32)):
        cube(f"lamp_pole_{i}", (0.7, 0.7, 9), (x, -11, 3.5), color=(0.42, 0.42, 0.46))
        cube(f"lamp_glow_{i}", (1.4, 1.4, 1.0), (x, -11, 8.4), color=(1.0, 0.94, 0.55))


def character(name, body_color, head_color, start):
    """Build a blocky Roblox-style character. Returns (parts, start, end)."""
    sx, sy = start
    parts = {}
    parts["body"] = cube(f"{name}_body", (1.5, 1.5, 2.4), (sx, sy, 1.2), color=body_color)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.15, location=(sx, sy, 3.7))
    head = bpy.context.active_object
    head.name = f"{name}_head"
    head.data.materials.append(material(f"{name}_head_mat", head_color))
    parts["head"] = head

    parts["jaw"] = cube(f"{name}_jaw", (1.0, 0.45, 0.6), (sx, sy + 1.05, 3.15), color=(1.0, 0.86, 0.72))

    for side in (-1, 1):
        arm = cube(f"{name}_arm_{side}", (0.5, 0.5, 1.6), (sx + side * 1.7, sy, 2.5), color=body_color)
        parts[f"arm_{side}"] = arm
        leg = cube(f"{name}_leg_{side}", (0.7, 0.7, 2.2), (sx + side * 0.6, sy, -1.1), color=(0.15, 0.15, 0.18))
        parts[f"leg_{side}"] = leg

    return parts


def animate_walk(parts, start, end, f0=1, f1=75):
    sx, sy = start
    ex, ey = end
    yaw = math.atan2(ey - sy, ex - sx)
    body = parts["body"]
    for frame in range(f0, f1 + 1):
        t = (frame - f0) / (f1 - f0)
        t = 1 - (1 - t) ** 3  # ease out
        x = sx + (ex - sx) * t
        y = sy + (ey - sy) * t
        z = 1.2 + 0.12 * math.sin(frame * 0.5)
        body.location = (x, y, z)
        body.rotation_euler = (0.0, 0.0, yaw)
        body.keyframe_insert(data_path="location", frame=frame)
        body.keyframe_insert(data_path="rotation_euler", frame=frame)

        swing = 0.7 * math.sin(frame * 1.2)
        for side in (-1, 1):
            arm = parts[f"arm_{side}"]
            arm.rotation_euler = (swing * side, 0.0, 0.0)
            arm.keyframe_insert(data_path="rotation_euler", frame=frame)
            leg = parts[f"leg_{side}"]
            leg.rotation_euler = (-swing * side, 0.0, 0.0)
            leg.keyframe_insert(data_path="rotation_euler", frame=frame)


def animate_talk(parts, f0=76, f1=TOTAL_FRAMES):
    body = parts["body"]
    x, y, z = body.location
    for frame in range(f0, f1 + 1):
        body.location = (x, y, z + 0.05 * math.sin(frame * 0.25))
        body.keyframe_insert(data_path="location", frame=frame)

        jaw_open = 1.0 + 0.5 * abs(math.sin(frame * 0.55))
        parts["jaw"].scale = (1.0, jaw_open, 1.0)
        parts["jaw"].keyframe_insert(data_path="scale", frame=frame)

        parts["head"].rotation_euler = (0.12 * math.sin(frame * 0.4), 0.0, 0.0)
        parts["head"].keyframe_insert(data_path="rotation_euler", frame=frame)


def parse_subtitles(path):
    subs = []
    if not os.path.exists(path):
        return subs
    with open(path) as f:
        raw = f.read().strip()
    for block in raw.split("\n\n"):
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue
        m = re.match(
            r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", lines[1]
        )
        if not m:
            continue
        g = m.groups()

        def to_sec(h, mn, s, ms):
            return int(h) * 3600 + int(mn) * 60 + int(s) + int(ms) / 1000

        subs.append((to_sec(*g[:4]), to_sec(*g[4:]), " ".join(lines[2:])))
    return subs


def cut_times(subs, total_seconds):
    times = [0.0]
    last = 0.0
    for _, end, _ in subs:
        if end - last >= 6.0:
            times.append(min(end, total_seconds - 1.0))
            last = end
    if times[-1] < total_seconds - 2.0:
        times.append(total_seconds - 1.0)
    return sorted(set(times))


def make_camera(name, location):
    bpy.ops.object.camera_add(location=location)
    cam = bpy.context.active_object
    cam.name = name
    cam.rotation_euler = look_at(location)
    cam.data.lens = 35
    cam.data.sensor_width = 32
    return cam


def main() -> None:
    clear_scene()
    add_sun()
    build_town()

    char_a = character("actor_a", (0.2, 0.5, 0.95), (1.0, 0.82, 0.7), (-12, 2))
    char_b = character("actor_b", (0.95, 0.2, 0.25), (1.0, 0.82, 0.7), (12, -1))

    animate_walk(char_a, (-12, 2), (-2, 1))
    animate_walk(char_b, (12, -1), (2, 0))
    animate_talk(char_a)
    animate_talk(char_b)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.image_settings.file_format = "PNG"
    if hasattr(scene.render.image_settings, "compression"):
        scene.render.image_settings.compression = 15
    scene.render.filepath = os.path.join(FRAME_DIR, FRAME_PATTERN)

    subs = parse_subtitles(SRT_FILE)
    cuts = cut_times(subs, SECONDS) if subs else [0.0, SECONDS - 1.0]

    cams = [make_camera(f"cam_{i}", p) for i, p in enumerate(CAM_POSITIONS)]

    # bind cameras to timeline markers so cuts land on subtitle boundaries
    scene.camera = cams[0]
    for idx, cut in enumerate(cuts[1:], start=1):
        frame = max(1, min(TOTAL_FRAMES, round(cut * FPS)))
        marker = scene.timeline_markers.new(f"cut_{idx}", frame=frame)
        marker.camera = cams[idx % len(cams)]

    os.makedirs(FRAME_DIR, exist_ok=True)
    for fname in os.listdir(FRAME_DIR):
        if fname.startswith("frame_") and fname.endswith(".png"):
            os.remove(os.path.join(FRAME_DIR, fname))

    print(f"rendering {TOTAL_FRAMES} frames to {FRAME_DIR} ...")

    def on_render_write(_scene):
        frame = bpy.context.scene.frame_current
        if frame % 100 == 0:
            print(f"frame {frame}", flush=True)

    bpy.app.handlers.render_write.append(on_render_write)
    try:
        bpy.ops.render.render(animation=True)
    finally:
        bpy.app.handlers.render_write.remove(on_render_write)

    print("render complete", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    main()
