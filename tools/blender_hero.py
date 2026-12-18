"""Hero scene: Harsh at a desk on the dock, his own ship (grand_voyage_v02) offshore.

blender -b <grand_voyage_v02.blend> --python tools/blender_hero.py -- out.png
The ship file is only read, never saved.
"""
import bpy, math, random, sys
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index("--") + 1]
random.seed(7)
sc = bpy.context.scene

# ---- keep the ship, drop everything else
root = bpy.data.objects["SHIP_Root"]
keep = {root, *root.children_recursive}
for o in list(bpy.data.objects):
    if o not in keep:
        bpy.data.objects.remove(o, do_unlink=True)
root.animation_data_clear()


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def mat(name, col, rough=.75, emit=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    if emit:
        s = n.new("ShaderNodeEmission")
        s.inputs[0].default_value = lin(col)
        s.inputs[1].default_value = emit
    else:
        s = n.new("ShaderNodeBsdfPrincipled")
        s.inputs["Base Color"].default_value = lin(col)
        s.inputs["Roughness"].default_value = rough
    m.node_tree.links.new(s.outputs[0], out.inputs[0])
    return m


M = {k: mat(k + "_h", *v) for k, v in dict(
    hood=("#7c3aed",), hoodin=("#4a1fa0",), hair=("#0d0b14", .42), hairhi=("#2c2740", .38), skin=("#c98a62",), jean=("#28345e",),
    wood=("#8f5a3c",), wood2=("#6b4030",), woodhi=("#b87850",), lap=("#b9b6cc", .4), dark=("#171326",),
    paper=("#efe0c0",), brass=("#d69a4a", .35), mug=("#58b7b5",), shoe=("#e8e2f4",),
    ink=("#2f6a8f",), pad=("#1c1440",), mouse=("#d9d2ff", .5)).items()}
M["screen"] = mat("screen_h", "#1a1440", emit=1)
M["glow"] = mat("glow_h", "#ffc470", emit=9)
M["moon"] = mat("moon_h", "#ffe3b0", emit=1.15)
for i, c in enumerate(("#c0a2fb", "#58d7c5", "#ffd39a", "#e07a8b", "#f5f0ff")):
    M[f"code{i}"] = mat(f"code{i}_h", c, emit=1.6)

grp = bpy.data.objects.new("DOCKSET", None)
sc.collection.objects.link(grp)


def fin(o, m, parent=grp, smooth=True, bevel=0):
    o.data.materials.clear()
    o.data.materials.append(M[m])
    if parent:
        o.parent = parent
    if smooth and o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = True
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
    return o


def box(m, loc, size, rot=(0, 0, 0), bevel=.008, parent=grp):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return fin(o, m, parent, False, bevel)


def ball(m, loc, r, parent=grp, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, rotation=rot, segments=32, ring_count=16)
    o = bpy.context.object
    o.scale = r if isinstance(r, tuple) else (r,) * 3
    return fin(o, m, parent)


def rod(m, a, b, r1, r2=None, parent=grp):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r1 if r2 is None else r2, depth=d.length, location=(a + b) / 2, vertices=24)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return fin(o, m, parent)


def blob(m, name, balls, res=.03):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = mb.render_resolution = res
    mb.threshold = .35
    o = bpy.data.objects.new(name, mb)
    sc.collection.objects.link(o)
    for a, b, ra, rb in balls:
        a, b = Vector(a), Vector(b)
        n = max(2, int((b - a).length / .035))
        for i in range(n + 1):
            t = i / n
            e = mb.elements.new()
            e.co = a.lerp(b, t)
            e.radius = (ra + (rb - ra) * t) * 1.35
    mb.materials.append(M[m])
    o.parent = grp
    return o


# ---- Harsh (local space: sits at the origin, faces +Y)
rod("wood", (0, 0, 0), (0, 0, .24), .19, .235)
rod("wood", (0, 0, .24), (0, 0, .48), .235, .19)
for z in (.1, .38):
    rod("brass", (0, 0, z - .018), (0, 0, z + .018), .226)
for s in (-1, 1):
    rod("jean", (s * .1, .02, .57), (s * .15, .44, .56), .105, .085)
    ball("jean", (s * .15, .44, .56), .087)
    rod("jean", (s * .15, .44, .56), (s * .15, .36, .1), .08, .06)
    ball("shoe", (s * .15, .42, .06), (.06, .13, .055))
blob("hood", "Hoodie", [
    ((0, -.01, .62), (0, .02, .82), .20, .20),
    ((0, .02, .82), (0, .07, 1.08), .20, .20),
    ((-.17, .08, 1.13), (.17, .08, 1.13), .125, .125),
    ((-.21, .09, 1.12), (-.31, .23, .90), .095, .08),
    ((.21, .09, 1.12), (.33, .24, .90), .095, .08),
    ((-.31, .23, .90), (-.10, .47, .845), .078, .058),
    ((.33, .24, .90), (.15, .47, .845), .078, .058),
])
blob("hood", "Hood", [((-.10, .02, 1.24), (.10, .02, 1.24), .085, .085), ((-.07, -.05, 1.19), (.07, -.05, 1.19), .085, .085),
                      ((-.11, .09, 1.26), (-.10, .02, 1.25), .06, .07), ((.11, .09, 1.26), (.10, .02, 1.25), .06, .07)])
for s, x in ((-1, -.08), (1, .13)):
    ball("skin", (x, .52, .835), (.042, .06, .026))
rod("skin", (0, .08, 1.2), (0, .1, 1.36), .062)
ball("skin", (0, .12, 1.45), (.115, .13, .145))
for s in (-1, 1):
    ball("skin", (s * .118, .11, 1.43), (.014, .026, .034))
# hair: thick, black, wavy and full; long fringe, covers the tops of the ears


def hair_mat(name, stops):
    """Flat-shaded black hair: lamp light must not turn it brown."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    g, d = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    d.operation = "DOT_PRODUCT"
    d.inputs[1].default_value = Vector((-.30, -.62, .66)).normalized()
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    e = cr.color_ramp.elements
    e[0].position, e[0].color = 0, lin(stops[0][1])
    e[1].position, e[1].color = stops[1][0], lin(stops[1][1])
    for p_, c_ in stops[2:]:
        e.new(p_).color = lin(c_)
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    for a_, b_ in ((g.outputs["Normal"], d.inputs[0]), (d.outputs["Value"], cr.inputs[0]), (cr.outputs[0], em.inputs[0]), (em.outputs[0], out.inputs[0])):
        nt.links.new(a_, b_)
    return m


M["hairA"] = hair_mat("hairA", [(0, "#0b0716"), (.62, "#1a1233"), (.93, "#372463")])
M["hairB"] = hair_mat("hairB", [(0, "#0f0a1e"), (.45, "#1a1233"), (.76, "#372463"), (.88, "#544a75"), (.97, "#8a7fa8")])

ball("hairA", (0, .085, 1.50), (.142, .148, .138))
ball("hairA", (0, .03, 1.42), (.122, .098, .125))


def lock(az, end, wave, lift, r, m, flick=0):
    """One wavy strand from the crown down to polar angle `end` (az 0 = face)."""
    cu = bpy.data.curves.new("lock", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 3
    sp = cu.splines.new("NURBS")
    n = 9
    sp.points.add(n - 1)
    sp.use_endpoint_u, sp.order_u = True, 4
    ph = random.uniform(0, 6.28)
    for i in range(n):
        t = i / (n - 1)
        pol = .12 + (end - .12) * t
        a2 = az + wave * math.sin(ph + t * 7.5) * (.35 + t)
        k = 1 + lift * math.sin(t * math.pi * .9) + .05 * math.sin(ph + t * 9) + flick * t ** 3
        sp.points[i].co = (.146 * k * math.sin(pol) * math.sin(a2), .085 + .15 * k * math.sin(pol) * math.cos(a2),
                           1.485 + .148 * k * math.cos(pol), 1)
        sp.points[i].radius = (.75 + .5 * math.sin(t * math.pi)) * (1 if t < .8 else 1 - (t - .8) * 3.6)
    o = bpy.data.objects.new("lock", cu)
    sc.collection.objects.link(o)
    cu.materials.append(M[m])
    o.parent = grp


for ring, (cnt, lift) in enumerate(((26, .10), (22, .17), (15, .22))):
    for i in range(cnt):
        az_ = (i + random.uniform(-.3, .3)) / cnt * 2 * math.pi
        front = math.cos(az_)
        end = 1.32 if front > .5 else (1.72 if front > -.35 else 2.12)
        end *= (1, .82, .6)[ring] * random.uniform(.93, 1.07)
        lock(az_, end, random.uniform(.12, .24), lift, random.uniform(.021, .031), "hairB" if random.random() < .45 else "hairA")
for i in range(30):  # loose ends that break up the outline
    az_ = i / 30 * 2 * math.pi + random.uniform(-.1, .1)
    lock(az_, random.choice((.75, 1.15, 1.6)) * random.uniform(.9, 1.1), .3, .24, .021, "hairA", random.uniform(.12, .36))

# ---- desk, laptop, mouse, the things on it
DZ = .76
box("wood", (.12, .76, DZ - .025), (1.55, .74, .05), bevel=.012)
for y in (.52, .76, 1.0):
    box("wood2", (.12, y + .12, DZ + .0005), (1.53, .008, .002), bevel=0)
for x in (-.6, .84):
    for y in (.45, 1.07):
        box("wood2", (x, y, .36), (.06, .06, .72))
box("wood2", (.12, 1.07, .62), (1.4, .03, .12))
LX, LY = .05, .60
box("lap", (LX, LY, DZ + .012), (.40, .27, .018), bevel=.006)
box("dark", (LX, LY + .035, DZ + .0225), (.35, .14, .003), bevel=0)
tilt = math.radians(-14)
S = Matrix.Translation((LX, LY + .135, DZ + .02)) @ Matrix.Rotation(tilt, 4, "X")


def on_screen(m, x, z, w, h, d):
    o = box(m, (0, 0, 0), (w, .004 if d else .012, h), bevel=0)
    o.matrix_local = S @ Matrix.Translation((x, -d, z))
    return o


on_screen("lap", 0, .14, .41, .275, 0)
on_screen("screen", 0, .14, .385, .25, .007)
for r in range(8):
    ind = [0, 1, 2, 2, 1, 2, 1, 0][r] * .03
    x = -.17 + ind
    for k in range(random.choice((2, 3, 3))):
        w = random.uniform(.035, .10)
        if x + w > .175:
            break
        on_screen(f"code{random.randrange(5)}", x + w / 2, .24 - r * .028, w, .014, .011)
        x += w + .016
box("pad", (.60, .535, DZ + .004), (.34, .27, .006), bevel=.002)
ball("mouse", (.60, .53, DZ + .03), (.05, .078, .034))
box("dark", (.60, .575, DZ + .062), (.008, .035, .006), bevel=0)
rod("mug", (-.36, .60, DZ), (-.36, .60, DZ + .11), .045)
rod("dark", (-.36, .60, DZ + .105), (-.36, .60, DZ + .112), .036)
# ship plan spread at the back of the desk
box("paper", (.48, .92, DZ + .004), (.44, .27, .004), (0, 0, .12), bevel=0)
rod("paper", (.25, .80, DZ + .025), (.22, 1.05, DZ + .025), .022)
for a, b in (((.36, .88), (.60, .91)), ((.36, .88), (.40, .83)), ((.60, .91), (.58, .85)), ((.40, .83), (.58, .85)), ((.45, .89), (.44, 1.0)), ((.53, .90), (.52, .99))):
    rod("ink", (*a, DZ + .008), (*b, DZ + .008), .006)
# lantern
LN = (.80, .98)
rod("brass", (*LN, DZ), (*LN, DZ + .03), .075)
rod("glow", (*LN, DZ + .03), (*LN, DZ + .19), .05, .045)
for k in range(4):
    a = k * math.pi / 2 + .5
    rod("brass", (LN[0] + .066 * math.cos(a), LN[1] + .066 * math.sin(a), DZ), (LN[0] + .06 * math.cos(a), LN[1] + .06 * math.sin(a), DZ + .2), .007)
rod("brass", (*LN, DZ + .19), (*LN, DZ + .26), .08, .02)

FIG = Vector((-1.02, 3.05, 0))
YAW = math.radians(-46)
grp.location = FIG
grp.rotation_euler = (0, 0, YAW)

# ---- dock
for i in range(14):
    y = 1.2 + i * .30
    box("wood" if i % 3 else "wood2", (-2.2, y, -.04), (5.6 + random.uniform(-.12, .12), .285, .07), parent=None)
for x, y in ((.45, 5.1), (-3.2, 5.1), (.45, 2.6)):
    rod("wood2", (x, y, -2), (x, y, .42), .11, parent=None)
    rod("woodhi", (x, y, .42), (x, y, .47), .13, parent=None)
bpy.ops.mesh.primitive_torus_add(location=(.45, 5.1, .2), major_radius=.13, minor_radius=.035)
fin(bpy.context.object, "paper", None)

# ---- ship
WATER = -1.3
root.location = (15, 88, WATER)
root.rotation_euler = (0, 0, math.radians(62))

# ---- moon
az = 13
D = 600
bpy.ops.mesh.primitive_circle_add(vertices=96, radius=72, fill_type="NGON", location=(D * math.tan(math.radians(az)), D, 88), rotation=(math.pi / 2, 0, 0))
fin(bpy.context.object, "moon", None)

# ---- sea
bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 1400, WATER))
sea = bpy.context.object
m = bpy.data.materials.new("sea")
m.use_nodes = True
nt = m.node_tree
b = nt.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = lin("#2a1c5c")
b.inputs["Roughness"].default_value = .22
geo = nt.nodes.new("ShaderNodeNewGeometry")
mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (.35, 1.1, 1)
nz = nt.nodes.new("ShaderNodeTexNoise")
nz.inputs["Scale"].default_value = .55
nz.inputs["Detail"].default_value = 3
bp = nt.nodes.new("ShaderNodeBump")
bp.inputs["Strength"].default_value = .55
bp.inputs["Distance"].default_value = .5
nt.links.new(geo.outputs["Position"], mp.inputs[0])
nt.links.new(mp.outputs[0], nz.inputs["Vector"])
nt.links.new(nz.outputs[0], bp.inputs["Height"])
nt.links.new(bp.outputs[0], b.inputs["Normal"])
sea.data.materials.append(m)

# ---- sky gradient
w = bpy.data.worlds.new("dusk")
sc.world = w
w.use_nodes = True
nt = w.node_tree
nt.nodes.clear()
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
cr = nt.nodes.new("ShaderNodeValToRGB")
bg = nt.nodes.new("ShaderNodeBackground")
ow = nt.nodes.new("ShaderNodeOutputWorld")
stops = [(0, "#e8899a"), (.05, "#c4608f"), (.12, "#86407f"), (.21, "#4c2f86"), (.32, "#2b1c58"), (.5, "#1a1233")]
el = cr.color_ramp.elements
el[0].position, el[0].color = stops[0][0], lin(stops[0][1])
el[1].position, el[1].color = stops[-1][0], lin(stops[-1][1])
for p, c in stops[1:-1]:
    el.new(p).color = lin(c)
nt.links.new(tc.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], cr.inputs[0])
nt.links.new(cr.outputs[0], bg.inputs[0])
nt.links.new(bg.outputs[0], ow.inputs[0])


# ---- light
def light(kind, loc, energy, col, target=None, size=1):
    d = bpy.data.lights.new("L", kind)
    d.energy, d.color = energy, lin(col)[:3]
    if kind == "AREA":
        d.size = size
    elif kind == "POINT":
        d.shadow_soft_size = size
    o = bpy.data.objects.new("L", d)
    o.location = loc
    if target:
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)


world = Matrix.Translation(FIG) @ Matrix.Rotation(YAW, 4, "Z")
light("AREA", (-3.6, .2, 3.2), 95, "#b79bff", FIG + Vector((0, 0, .9)), 2.2)       # violet key on the hoodie
light("AREA", (2.4, 6.2, 2.4), 170, "#ffb98f", FIG + Vector((0, 0, 1.1)), 1.5)      # dusk rim
light("POINT", world @ Vector((LN[0], LN[1], DZ + .34)), 26, "#ffb35c", size=.06)
light("POINT", world @ Vector((LX, LY + .02, DZ + .2)), 5, "#a98bff", size=.08)
light("SUN", (D * math.tan(math.radians(az)), D, 88), 1.3, "#ffc9a0", (0, 0, 0))  # moonlight, lines up with the disc
light("AREA", (-25, 40, 22), 26000, "#a183ff", (18, 88, 8), 20)

# ---- camera + render
cam = bpy.data.cameras.new("C")
cam.lens = 25
cam.clip_end = 3000
cam.shift_y = -.045
co = bpy.data.objects.new("C", cam)
co.location = (0, 0, 1.62)
co.rotation_euler = (math.pi / 2, 0, 0)
sc.collection.objects.link(co)
sc.camera = co
sc.render.engine = "BLENDER_EEVEE"
sc.render.use_freestyle = False
sc.eevee.use_raytracing = True
sc.eevee.taa_render_samples = 24
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0
sc.view_settings.gamma = 1
sc.use_nodes = False if hasattr(sc, "use_nodes") else None
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 480, 100
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
