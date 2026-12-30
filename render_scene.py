import bpy, os, math, random, subprocess

os.makedirs("/tmp/frames", exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in sc.render.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = 720, 1280, 24
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = "/tmp/frames/frame_"
if hasattr(sc, "eevee"):
    sc.eevee.taa_render_samples = 2
    if hasattr(sc.eevee, "use_raytracing"): sc.eevee.use_raytracing = False

w = bpy.data.worlds.new("Night"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
if bg: bg.inputs[0].default_value = (0.02, 0.05, 0.18, 1.0)

def mat(n, c, ec=None, es=0.0, a=1.0):
    m = bpy.data.materials.new(n); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = c
    if ec and "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = ec
        b.inputs["Emission Strength"].default_value = es
    if a < 1.0:
        b.inputs["Alpha"].default_value = a
        if hasattr(m, "blend_method"): m.blend_method = 'BLEND'
    return m

def box(n, l, s, m, bev=0.05, r=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=l, rotation=r)
    o = bpy.context.active_object; o.name = n; o.scale = s; o.data.materials.append(m)
    if bev > 0:
        bv = o.modifiers.new("B", 'BEVEL'); bv.width = bev; bv.segments = 2
    return o

m_st = mat("S", (0.15, 0.17, 0.25, 1)); m_wl = mat("W", (0.78, 0.80, 0.88, 1))
m_tm = mat("T", (0.10, 0.12, 0.22, 1)); m_wg = mat("G", (1, 0.82, 0.25, 1), (1, 0.82, 0.25, 1), 5.0)
m_cb = mat("CB", (0.2, 0.7, 1, 1), (0.2, 0.75, 1, 1), 8.0); m_cg = mat("CG", (1, 0.75, 0.15, 1), (1, 0.75, 0.15, 1), 8.0)
box("Street", (0, 0, -0.1), (12, 60, 0.2), m_st, 0.02)
for i in range(12):
    ang = i * math.pi / 6
    box(f"BB{i}", (-1.1+math.cos(ang)*1.3, math.sin(ang)*1.3, 0.02), (1.7, 0.05, 0.02), m_cb, 0, (0,0,ang+0.3))
    box(f"BG{i}", (1.1+math.cos(ang)*1.3, math.sin(ang)*1.3, 0.02), (1.7, 0.05, 0.02), m_cg, 0, (0,0,ang-0.3))

for y in range(-10, 24, 9):
    for s in (-1, 1):
        hx = s * 6.8
        box(f"H{s}_{y}", (hx, y, 3.2), (4.8, 6.2, 6.4), m_wl, 0.03)
        box(f"R{s}_{y}", (hx, y, 7.2), (5.2, 6.6, 2.2), m_tm, 0.05, (0, s*0.25, 0))
        for zf in (1.8, 3.8):
            box(f"Bm{s}_{y}_{zf}", (hx-s*2.42, y, zf), (0.12, 6.25, 0.18), m_tm, 0)
            box(f"Wn{s}_{y}_{zf}", (hx-s*2.44, y, zf-0.7), (0.1, 1.4, 1.0), m_wg, 0)

def char(p, x, y, cc, tc, hc, ec, ac, wh=False):
    rt = bpy.data.objects.new(p, None); bpy.context.collection.objects.link(rt); rt.location = (x, y, 0)
    ms, mc, mt = mat(p+"s", (0.98,0.86,0.78,1)), mat(p+"c", cc), mat(p+"t", tc, tc, 1.5)
    mh, me, md = mat(p+"h", hc), mat(p+"e", ec, ec, 2.5), mat(p+"d", (0.04,0.04,0.06,1))
    mw = mat(p+"w", (1,1,1,1), (1,1,1,1), 1.5)
    ma = mat(p+"a", ac, ac, 5.5, 0.24); mr = mat(p+"r", ac, ac, 7.0, 0.7)
    def ap(n, l, s, m, b=0.06, r=(0,0,0)):
        o = box(p+n, l, s, m, b, r); o.parent = rt; return o
    lL = ap("lL", (-0.42,0,0.78), (0.76,0.82,1.55), mc, 0.09); lR = ap("lR", (0.42,0,0.78), (0.76,0.82,1.55), mc, 0.09)
    ap("bL", (-0.42,-0.06,0.25), (0.84,0.96,0.5), md, 0.1); ap("bR", (0.42,-0.06,0.25), (0.84,0.96,0.5), md, 0.1)
    ap("To", (0,0,2.25), (1.68,0.92,1.56), mc, 0.1); ap("Co", (0,0.04,3.05), (1.55,1.15,0.42), mt, 0.06)
    aL = ap("aL", (-1.22,0,2.22), (0.72,0.78,1.52), mc, 0.09); aR = ap("aR", (1.22,0,2.22), (0.72,0.78,1.52), mc, 0.09)
    ap("Hd", (0,0,3.58), (1.18,1.18,1.12), ms, 0.14)
    ap("eL", (-0.26,-0.59,3.62), (0.24,0.05,0.16), mw, 0.01); ap("eR", (0.26,-0.59,3.62), (0.24,0.05,0.16), mw, 0.01)
    ap("iL", (-0.26,-0.60,3.62), (0.13,0.05,0.15), me, 0.01); ap("iR", (0.26,-0.60,3.62), (0.13,0.05,0.15), me, 0.01)
    ap("Mo", (0,-0.60,3.34), (0.26,0.05,0.05), md, 0.01)
    ap("HB", (0,0.06,4.02), (1.34,1.34,0.55), mh, 0.1)
    for i, sx in enumerate([-0.42,-0.14,0.14,0.42]):
        ap(f"SF{i}", (sx,-0.56,3.96), (0.26,0.24,0.48), mh, 0.06, (0.35,0,sx*0.3))
        ap(f"ST{i}", (sx,0.05,4.32), (0.30,0.34,0.52), mh, 0.07, (-0.25,sx*0.4,0))
    if wh: ap("Wh", (-0.35,-0.82,3.36), (0.06,0.95,0.06), m_wg, 0.01, (0.15,0,0.55))
    au = ap("Au", (0,0,2.25), (2.25,1.45,4.55), ma, 0.35); rg = ap("Rg", (0,0,0.04), (2.8,2.8,0.03), mr, 0.01)
    return rt, au, rg, aR, lR

c1, au1, rg1, a1, _ = char("B", -1.05, 0, (0.06,0.08,0.16,1), (0.18,0.58,1,1), (0.05,0.05,0.08,1), (0.25,0.72,1,1), (0.15,0.55,1,1))
c1.rotation_euler = (0,0,-0.28)
c2, au2, rg2, _, l2 = char("G", 1.15, 0.3, (0.10,0.42,0.18,1), (0.82,0.14,0.14,1), (0.32,0.18,0.10,1), (0.45,0.65,1,1), (1.0,0.68,0.12,1), True)
c2.rotation_euler = (0,0,0.32)

mrn = mat("Rn", (0.75,0.85,1,1), (0.75,0.85,1,1), 2.5, 0.6)
random.seed(42)
drops = [(box(f"R{i}", (random.uniform(-4.5,4.5), random.uniform(-4,8), random.uniform(0.5,9)), (0.025,0.025,0.65), mrn, 0), random.uniform(-4.5,4.5), random.uniform(-4,8), random.uniform(0.5,9)) for i in range(30)]

dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1","voice.mp3"]).decode().strip()) + 0.4 if os.path.exists("voice.mp3") else 18.0
tf = max(144, int(dur * 16)); sc.frame_start, sc.frame_end = 1, tf

for f in range(1, tf + 1, 3):
    t = f / 16.0; p = 1.0 + math.sin(t * 10.0) * 0.05
    au1.scale = au2.scale = (2.25*p, 1.45*p, 4.55*p)
    rg1.rotation_euler.z = t * 2.5; rg2.rotation_euler.z = -t * 2.5
    a1.rotation_euler.x = -0.35 + math.sin(t * 6.0) * 0.25; l2.rotation_euler.x = math.sin(t * 5.0) * 0.35
    for o in (au1, au2, rg1, rg2, a1, l2):
        o.keyframe_insert("scale", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    for ro, rx, ry, rz in drops:
        ro.location = (rx, ry, ((rz - t*14.0) % 9.0) + 0.3); ro.keyframe_insert("location", frame=f)

cd = bpy.data.cameras.new("C"); cd.lens = 32; cam = bpy.data.objects.new("C", cd); bpy.context.collection.objects.link(cam); sc.camera = cam
def cut(fr, l, tg):
    cam.location = l; dx, dy, dz = tg[0]-l[0], tg[1]-l[1], tg[2]-l[2]
    cam.rotation_euler = (math.atan2(dz, math.hypot(dx, dy)) + math.pi/2, 0.0, math.atan2(-dx, dy))
    cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_euler", frame=fr)

cuts = [(0.0,(-1.6,-7.8,2.5),(-0.4,0,2.3)), (0.16,(1.4,-3.4,0.55),(1.15,0.3,0.45)), (0.28,(2.2,-6.5,2.6),(0.8,0.2,2.4)), (0.42,(0,-7.5,2.7),(0.05,0.15,2.4)), (0.56,(-1.1,-3.2,3.65),(-1.05,0,3.6)), (0.70,(1.2,-3.2,3.65),(1.15,0.3,3.6)), (0.84,(-0.3,-9.2,6.2),(0.05,0.2,1.8))]
for i, (pc, cl, ct) in enumerate(cuts):
    sf = max(1, int(tf*pc)); ef = (int(tf*cuts[i+1][0])-1) if i+1 < len(cuts) else tf
    cut(sf, cl, ct); cut(max(sf+1, ef), (cl[0]*0.92, cl[1]*0.92, cl[2]), ct)

bpy.ops.render.render(animation=True)
