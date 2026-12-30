import bpy
import os
import math
import subprocess

os.makedirs("/tmp/frames", exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.fps = 24
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.compression = 15
scene.render.filepath = "/tmp/frames/frame_"

scene.display.shading.color_type = 'OBJECT'
scene.display.shading.light = 'STUDIO'
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True

world = bpy.data.worlds.new("NightSky")
scene.world = world
world.color = (0.08, 0.14, 0.28)

def box(name, loc, scale, color):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.color = color
    return obj

# Road, stripes, grass
box("Road", (0, 0, -0.05), (8, 80, 0.1), (0.12, 0.13, 0.15, 1.0))
box("GrassL", (-14, 0, -0.02), (20, 80, 0.12), (0.14, 0.52, 0.18, 1.0))
box("GrassR", (14, 0, -0.02), (20, 80, 0.12), (0.14, 0.52, 0.18, 1.0))
for y in range(-30, 35, 5):
    box(f"Stripe_{y}", (0, y, 0.01), (0.25, 2.2, 0.02), (0.98, 0.82, 0.1, 1.0))

# Colorful blocky houses + glowing windows + streetlamps
house_colors = [(0.82, 0.24, 0.22, 1.0), (0.22, 0.45, 0.82, 1.0), (0.88, 0.72, 0.42, 1.0), (0.35, 0.68, 0.55, 1.0)]
for idx, y in enumerate(range(-20, 28, 12)):
    for side in (-1, 1):
        hx = side * 8.5
        c = house_colors[(idx + (0 if side < 0 else 1)) % len(house_colors)]
        box(f"House_{side}_{y}", (hx, y, 3.0), (6.0, 7.0, 6.0), c)
        box(f"Roof_{side}_{y}", (hx, y, 6.5), (6.6, 7.6, 1.2), (0.18, 0.14, 0.14, 1.0))
        wx = hx - side * 3.05
        box(f"Win1_{side}_{y}", (wx, y - 1.5, 3.6), (0.15, 1.4, 1.4), (1.0, 0.9, 0.3, 1.0))
        box(f"Win2_{side}_{y}", (wx, y + 1.5, 3.6), (0.15, 1.4, 1.4), (1.0, 0.9, 0.3, 1.0))
    box(f"Pole_{y}", (-4.2, y + 5, 2.5), (0.2, 0.2, 5.0), (0.25, 0.27, 0.3, 1.0))
    box(f"Bulb_{y}", (-3.6, y + 5, 4.9), (1.2, 0.4, 0.3), (1.0, 0.95, 0.5, 1.0))

def make_roblox_char(prefix, x, y, shirt_color, pants_color):
    root = bpy.data.objects.new(prefix, None)
    bpy.context.collection.objects.link(root)
    root.location = (x, y, 0)
    yellow = (0.98, 0.82, 0.18, 1.0)
    dark = (0.08, 0.08, 0.08, 1.0)
    parts = [
        ("LegL", (-0.42, 0, 0.75), (0.75, 0.75, 1.5), pants_color),
        ("LegR", (0.42, 0, 0.75), (0.75, 0.75, 1.5), pants_color),
        ("Torso", (0, 0, 2.25), (1.6, 0.8, 1.5), shirt_color),
        ("ArmL", (-1.18, 0, 2.25), (0.7, 0.75, 1.5), yellow),
        ("ArmR", (1.18, 0, 2.25), (0.7, 0.75, 1.5), yellow),
        ("Head", (0, 0, 3.55), (1.15, 1.15, 1.1), yellow),
        ("EyeL", (-0.25, -0.58, 3.68), (0.16, 0.08, 0.22), dark),
        ("EyeR", (0.25, -0.58, 3.68), (0.16, 0.08, 0.22), dark),
        ("Mouth", (0, -0.58, 3.32), (0.42, 0.08, 0.14), dark),
    ]
    objs = {}
    for pname, ploc, pscale, pcol in parts:
        o = box(f"{prefix}_{pname}", ploc, pscale, pcol)
        o.parent = root
        objs[pname] = o
    return root, objs

c1, p1 = make_roblox_char("Hero", -0.9, 0.0, (0.12, 0.45, 0.92, 1.0), (0.18, 0.62, 0.24, 1.0))
c2, p2 = make_roblox_char("Friend", 1.1, 1.2, (0.88, 0.22, 0.22, 1.0), (0.18, 0.22, 0.35, 1.0))
c2.rotation_euler = (0, 0, 0.45)

# Audio duration check
dur = 18.0
if os.path.exists("voice.mp3"):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"]).decode().strip()
    dur = float(out) + 0.5

total_frames = max(120, int(dur * 24))
scene.frame_start = 1
scene.frame_end = total_frames

# Animate walking & talking
for f in range(1, total_frames + 1, 4):
    t = f / 24.0
    swing = math.sin(t * 7.0) * 0.45
    c1.location.y = -4.0 + min(t * 0.6, 5.0)
    p1["LegL"].rotation_euler.x = swing
    p1["LegR"].rotation_euler.x = -swing
    p1["ArmL"].rotation_euler.x = -swing * 0.7
    p1["ArmR"].rotation_euler.x = swing * 0.7
    p2["ArmR"].rotation_euler.x = math.sin(t * 5.0) * 0.4
    p2["Head"].rotation_euler.z = math.sin(t * 3.0) * 0.18
    for o in [c1, p1["LegL"], p1["LegR"], p1["ArmL"], p1["ArmR"], p2["ArmR"], p2["Head"]]:
        o.keyframe_insert(data_path="location", frame=f)
        o.keyframe_insert(data_path="rotation_euler", frame=f)

# Camera framed so characters sit cleanly in upper-middle above subtitles
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam

cuts = [
    (1, (-3.2, -9.5, 3.2), (1.42, 0.0, -0.35)),
    (int(total_frames * 0.35), (3.5, -6.5, 3.4), (1.45, 0.0, 0.48)),
    (int(total_frames * 0.70), (0.2, -4.8, 3.1), (1.48, 0.0, 0.02)),
]
for cf, cloc, crot in cuts:
    cam.location = cloc
    cam.rotation_euler = crot
    cam.keyframe_insert(data_path="location", frame=cf)
    cam.keyframe_insert(data_path="rotation_euler", frame=cf)

bpy.ops.render.render(animation=True)
