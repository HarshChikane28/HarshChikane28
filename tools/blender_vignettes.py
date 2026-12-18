"""Model and render the four README vignettes (transparent background).

blender -b --factory-startup --python tools/blender_vignettes.py -- <render_dir>
Writes <name>.png plus meta.json (screen positions that build_vignettes.py draws on).
"""
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]
W, H = 200, 112  # final pixel grid; renders are 5x
META = {}


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1,)


def mat(color, emit=0.0, rough=0.65, metal=0.0):
    key = f"{color}-{emit}-{rough}-{metal}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin("#000000" if emit else color)
    b.inputs["Roughness"].default_value = 1.0 if emit else rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = 0.0 if emit else 0.3
    if emit:
        b.inputs["Emission Color"].default_value = lin(color)
        b.inputs["Emission Strength"].default_value = emit
    return m


def finish(o, m, bevel=0.0, smooth=True):
    o.data.materials.append(m)
    if bevel:
        md = o.modifiers.new("b", "BEVEL")
        md.width, md.segments = bevel, 3
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def box(loc, size, m, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, m, bevel)


def cyl(loc, r, depth, m, r2=None, rot=(0, 0, 0), bevel=0.0, verts=48):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    return finish(bpy.context.object, m, bevel)


def sphere(loc, r, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=r, location=loc)
    o = bpy.context.object
    o.scale = scale
    return finish(o, m)


def torus(loc, R, r, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=64, minor_segments=16)
    return finish(bpy.context.object, m)


def bar(a, b, r, m, r2=None):
    """Round limb from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    o = cyl((a + b) / 2, r, d.length, m, r2=r2)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def mesh(name, verts, faces, m, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return finish(o, m, smooth=smooth)


def sun(direction, energy, color):
    """direction = where the light comes from."""
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.color, l.angle = energy, lin(color)[:3], math.radians(8)
    o = bpy.data.objects.new("sun", l)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()


def point(loc, energy, color, radius=0.15):
    l = bpy.data.lights.new("pt", "POINT")
    l.energy, l.color, l.shadow_soft_size = energy, lin(color)[:3], radius
    o = bpy.data.objects.new("pt", l)
    o.location = loc
    bpy.context.collection.objects.link(o)


def new_scene(target, elev, ambient="#544a75", strength=0.7):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x, s.render.resolution_y = W * 5, H * 5
    s.render.film_transparent = True
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = lin(ambient)
    bg.inputs["Strength"].default_value = strength
    cam = bpy.data.cameras.new("cam")
    cam.type, cam.ortho_scale = "ORTHO", 10
    o = bpy.data.objects.new("cam", cam)
    e = math.radians(elev)
    o.location = Vector(target) + 30 * Vector((0, -math.cos(e), math.sin(e)))
    o.rotation_euler = (math.radians(90) - e, 0, 0)
    s.collection.objects.link(o)
    s.camera = o


def px(p):
    """World point -> pixel position on the 200x112 grid."""
    bpy.context.view_layer.update()
    c = world_to_camera_view(bpy.context.scene, bpy.context.scene.camera, Vector(p))
    return [c.x * W, (1 - c.y) * H]


def render(name):
    bpy.context.scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- ledger
def ledger():
    new_scene((0, 0.2, 0.7), 40)
    bpy.context.scene.camera.data.ortho_scale = 9.7
    # desk planks
    for i, c in enumerate(["#4a2633", "#5a2f37", "#4a2633", "#5a2f37", "#4a2633", "#5a2f37", "#4a2633"]):
        box((0, -2.6 + i * 0.85, -0.2), (14, 0.82, 0.4), mat(c), 0.04)

    # open book: cover, then two curved page blocks
    bx, by, half, depth = -0.05, -0.25, 2.75, 3.3
    box((bx, by, 0.09), (half * 2 + 0.3, depth + 0.3, 0.18), mat("#6536b0"), 0.08)

    def top(u):  # page height, u = 0 at the spine .. 1 at the fore edge
        return 0.3 + 0.34 * math.sin(math.pi * min(u * 1.5 + 0.08, 1) * 0.62) - 0.12 * u

    n = 32
    for side in (-1, 1):
        verts, faces = [], []
        for i in range(n + 1):
            u = i / n
            x = bx + side * (0.02 + u * (half - 0.02))
            for y in (by - depth / 2, by + depth / 2):
                verts += [(x, y, 0.18), (x, y, top(u))]
        for i in range(n):
            a, b = i * 4, (i + 1) * 4
            faces += [(a + 1, b + 1, b + 3, a + 3), (a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2)]
        faces += [(n * 4, n * 4 + 2, n * 4 + 3, n * 4 + 1)]
        mesh("page", verts, faces, mat("#f3dcc0", rough=0.9), smooth=False)

        def ribbon(u0, u1, y, w, color, lift=0.012):
            steps = 10
            v, f = [], []
            for i in range(steps + 1):
                u = u0 + (u1 - u0) * i / steps
                x = bx + side * (0.02 + u * (half - 0.02))
                v += [(x, y - w / 2, top(u) + lift), (x, y + w / 2, top(u) + lift)]
            for i in range(steps):
                a = i * 2
                f.append((a, a + 2, a + 3, a + 1))
            mesh("line", v, f, mat(color), smooth=False)

        # header band, ruled lines, entries, columns
        ribbon(0.08, 0.92, by + 1.28, 0.2, "#7c3aed")
        rnd = random.Random(side + 5)
        for k in range(7):
            y = by + 0.85 - k * 0.34
            ribbon(0.07, 0.93, y, 0.045, "#9b6bf5")
            if side < 0 or k > 4:
                ribbon(0.44, 0.44 + rnd.uniform(0.2, 0.44), y + 0.15, 0.1, "#372463", 0.016)
                ribbon(0.09, 0.09 + rnd.uniform(0.14, 0.22), y + 0.15, 0.1, "#372463", 0.016)
        for u in (0.36, 0.66):
            x = bx + side * (0.02 + u * (half - 0.02))
            box((x, by - 0.2, top(u) + 0.014), (0.055, 2.7, 0.01), mat("#b8558a"))
    box((bx, by, 0.33), (0.07, depth, 0.1), mat("#5b2d6e"))
    # big teal tick on the right page
    z = top(0.3) + 0.08
    for a, b in [((0.55, -0.45), (1.05, -0.95)), ((1.05, -0.95), (2.15, 0.45))]:
        p, q = Vector((bx + a[0], by + a[1], z)), Vector((bx + b[0], by + b[1], z))
        d = q - p
        box((p + q) / 2, (d.length + 0.2, 0.3, 0.09), mat("#2fd0b0", emit=0.9), 0.04,
            (0, 0, math.atan2(d.y, d.x)))

    # coin stacks: banded sides, bright faces
    rnd = random.Random(3)
    for cx, cy, count in [(3.55, -0.15, 7), (4.25, -0.9, 4), (3.45, -1.4, 2)]:
        for i in range(count):
            p = (cx + rnd.uniform(-.04, .04), cy + rnd.uniform(-.04, .04), 0.1 + i * 0.22)
            cyl(p, 0.49, 0.15, mat("#ffbe55", emit=0.75), bevel=0.02)
            cyl((p[0], p[1], p[2] - 0.09), 0.47, 0.07, mat("#744040"))
        cyl((p[0], p[1], p[2] + 0.08), 0.47, 0.03, mat("#ffd39a", emit=1.0))
        torus((p[0], p[1], p[2] + 0.1), 0.27, 0.045, mat("#cf8f63", emit=1.0))
    # rubber stamp
    sx, sy = -3.95, -1.5
    box((sx, sy, 0.1), (1.3, 0.85, 0.2), mat("#e07a8b", emit=0.7), 0.03)
    box((sx, sy, 0.42), (1.4, 0.95, 0.44), mat("#f6a98a", rough=0.4), 0.14)
    cyl((sx, sy, 0.9), 0.2, 0.55, mat("#372463"), r2=0.15)
    sphere((sx, sy, 1.45), 0.4, mat("#e07a8b", emit=0.85), (1, 1, 0.85))
    sphere((sx - 0.14, sy - 0.35, 1.56), 0.09, mat("#fff1cf", emit=1.0))
    # brass lamp with a lit shade, back left
    brass = mat("#cf8f63", rough=0.35, metal=0.4)
    lx, ly = -3.8, 1.25
    cyl((lx, ly, 0.1), 0.6, 0.2, brass, bevel=0.06)
    bar((lx, ly, 0.2), (lx, ly, 1.9), 0.11, brass)
    cyl((lx, ly, 2.3), 0.92, 0.95, mat("#ffd39a", emit=0.95), r2=0.46)
    torus((lx, ly, 1.83), 0.92, 0.07, brass)
    torus((lx, ly, 2.77), 0.46, 0.06, brass)
    sphere((lx, ly, 2.9), 0.14, brass)
    point((lx + 0.7, ly - 1.0, 1.9), 150, "#ffc070", 0.3)
    sun((-0.5, -0.5, 0.8), 1.5, "#ffe2c0")
    sun((0.8, 0.5, 0.5), 0.9, "#7c3aed")
    META["ledger"] = {"lamp": px((lx, ly, 2.1))}
    render("ledger")


# ---------------------------------------------------------------- lighthouse
def lighthouse():
    new_scene((0, 0, 2.55), 5, "#4c2f86", 0.8)
    X = -1.2
    rnd = random.Random(11)

    def rock(x, y, z, sx, sy, sz, color):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x, y, z))
        o = bpy.context.object
        for v in o.data.vertices:
            v.co *= 1 + rnd.uniform(-0.2, 0.2)
        o.scale = (sx, sy, sz)
        finish(o, mat(color, rough=0.85), smooth=False)

    rock(X, 0, 0.2, 1.9, 1.3, 0.95, "#544a75")
    rock(X - 1.6, -0.3, 0.05, 1.0, 0.8, 0.6, "#4a3a66")
    rock(X + 1.7, -0.4, 0.0, 1.15, 0.8, 0.55, "#544a75")
    rock(X + 2.8, -0.3, -0.05, 0.55, 0.5, 0.35, "#4a3a66")
    rock(X - 2.6, -0.5, -0.1, 0.45, 0.4, 0.35, "#544a75")
    # striped tapered tower
    z0, hh, r0, r1 = 0.85, 2.1, 0.78, 0.5
    for i in range(5):
        a, b = i / 5, (i + 1) / 5
        cyl((X, 0, z0 + hh * (a + b) / 2), r0 + (r1 - r0) * a, hh / 5,
            mat("#b8558a" if i % 2 else "#f5f0ff"), r2=r0 + (r1 - r0) * b)
    box((X, -0.72, 1.13), (0.34, 0.18, 0.55), mat("#2a1622"), 0.08)
    box((X, -0.64, 1.95), (0.2, 0.12, 0.28), mat("#ffd39a", emit=1.0), 0.03)
    top = z0 + hh
    dark = mat("#372463")
    cyl((X, 0, top + 0.08), 0.76, 0.18, dark, bevel=0.03)
    cyl((X, 0, top + 0.48), 0.44, 0.62, mat("#ffd39a", emit=1.0))
    cyl((X, 0, top + 0.48), 0.2, 0.5, mat("#fff1cf", emit=1.3))
    for dx in (-0.43, 0, 0.43):
        box((X + dx, -math.sqrt(max(0.44 ** 2 - dx * dx, 0)) - 0.02, top + 0.48), (0.07, 0.05, 0.64), dark)
    cyl((X, 0, top + 0.84), 0.62, 0.12, dark)
    cyl((X, 0, top + 1.12), 0.58, 0.46, mat("#7c3aed", rough=0.35), r2=0.05)
    sphere((X, 0, top + 1.4), 0.11, mat("#ffd39a", emit=0.8))
    point((X, -1.1, top + 0.45), 70, "#ffc070", 0.3)
    point((X + 0.6, -1.4, 0.9), 25, "#ffc070", 0.3)
    sun((-0.8, -0.5, 0.5), 2.0, "#e8d8ff")
    sun((0.9, -0.1, 0.3), 2.2, "#f6a98a")
    META["lighthouse"] = {"lamp": px((X, 0, top + 0.48)), "sea": px((0, 0, 0.9))[1],
                          "water": px((0, -1.0, 0.0))[1],
                          "rocks": [px((X - 3.05, 0, 0))[0], px((X + 3.35, 0, 0))[0]]}
    render("lighthouse")


# ---------------------------------------------------------------- robot
def robot():
    new_scene((0, 0, 2.5), 10)
    # plank wall and porthole
    for i in range(12):
        box((-5.5 + i, 1.9, 3), (0.96, 0.3, 8), mat("#372463" if i % 2 else "#2e1d55"), 0.03)
    wx, wz = 2.55, 3.55
    cyl((wx, 1.68, wz), 1.25, 0.1, mat("#223a6b", emit=1.0), rot=(math.pi / 2, 0, 0))
    cyl((wx, 1.60, wz - 0.72), 0.01, 0.01, mat("#223a6b"))
    box((wx, 1.60, wz - 0.62), (1.95, 0.04, 0.34), mat("#2f6a8f", emit=1.0))
    box((wx, 1.59, wz - 0.9), (1.5, 0.04, 0.26), mat("#271a4a", emit=1.0))
    sphere((wx + 0.38, 1.62, wz + 0.4), 0.3, mat("#fff1cf", emit=1.0), (1, 0.1, 1))
    for sx, sz in [(-0.65, 0.55), (-0.25, 0.1), (-0.75, -0.1), (0.7, -0.15)]:
        box((wx + sx, 1.6, wz + sz), (0.08, 0.03, 0.08), mat("#f5f0ff", emit=1.0))
    brass = mat("#cf8f63", rough=0.35, metal=0.5)
    torus((wx, 1.6, wz), 1.3, 0.2, brass, (math.pi / 2, 0, 0))
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        sphere((wx + 1.3 * math.cos(a), 1.4, wz + 1.3 * math.sin(a)), 0.08, mat("#ffd39a"))
    # workbench
    box((0, 0.1, 0.72), (11, 2.6, 0.36), mat("#a3624d"), 0.06)
    box((0, -0.9, 0.42), (11, 0.5, 0.3), mat("#744040"), 0.04)
    box((0, 0.6, 0.0), (11, 0.4, 1.3), mat("#2a1622"))
    for x in (-4.2, 4.2):
        box((x, -0.8, 0.0), (0.45, 0.45, 1.0), mat("#4a2633"), 0.05)

    shell, joint, dark = mat("#c0a2fb", rough=0.35), mat("#ffbe55", rough=0.4), mat("#4c2f86")
    f = -0.2

    def knuckle(x, z, r):
        cyl((x, f, z), r, 0.72, joint, rot=(math.pi / 2, 0, 0), bevel=0.08)
        cyl((x, f - 0.38, z), r * 0.45, 0.08, dark, rot=(math.pi / 2, 0, 0), bevel=0.02)

    base = (-1.7, f, 1.35)
    cyl((-1.7, f, 1.04), 0.9, 0.3, dark, bevel=0.08)
    cyl((-1.7, f, 1.36), 0.64, 0.4, shell, bevel=0.1)
    shoulder, elbow, wrist = (-1.7, f, 1.8), (-1.15, f, 3.85), (0.75, f, 3.5)
    bar(base, shoulder, 0.34, dark)
    bar(shoulder, elbow, 0.34, shell)
    bar(elbow, wrist, 0.29, shell)
    knuckle(shoulder[0], shoulder[2], 0.5)
    knuckle(elbow[0], elbow[2], 0.48)
    # head-like wrist with a friendly eye
    sphere(wrist, 0.54, shell)
    cyl((wrist[0] + 0.02, f - 0.5, wrist[2] + 0.06), 0.3, 0.12, mat("#1a1233"), rot=(math.pi / 2, 0, 0), bevel=0.03)
    sphere((wrist[0] + 0.04, f - 0.58, wrist[2] + 0.06), 0.17, mat("#8ff5ee", emit=1.0), (1, 0.3, 1))
    sphere((wrist[0] + 0.1, f - 0.66, wrist[2] + 0.13), 0.06, mat("#ffffff", emit=1.2))
    # gripper + cube
    gx, gz = 1.05, 2.82
    bar(wrist, (gx, f, gz + 0.2), 0.18, dark)
    box((gx, f, gz + 0.12), (1.35, 0.5, 0.26), joint, 0.08)
    for s in (-1, 1):
        bar((gx + s * 0.56, f, gz + 0.12), (gx + s * 0.6, f, gz - 0.65), 0.14, joint)
        box((gx + s * 0.52, f, gz - 0.65), (0.24, 0.4, 0.34), joint, 0.08)
    cz = gz - 0.62
    box((gx, f, cz), (0.82, 0.7, 0.82), mat("#58e0d8", emit=0.85), 0.1)
    box((gx, f - 0.37, cz), (0.44, 0.05, 0.44), mat("#e8fffb", emit=1.0), 0.03)
    point((gx, f - 0.9, cz - 0.1), 35, "#58e0d8", 0.3)
    # warm lamp on the right of the bench
    lx = 3.6
    cyl((lx, 0, 0.99), 0.46, 0.18, brass, bevel=0.05)
    bar((lx, 0, 1.0), (lx, 0, 1.75), 0.1, brass)
    cyl((lx, 0, 1.98), 0.68, 0.62, mat("#ffd39a", emit=0.95), r2=0.36)
    torus((lx, 0, 1.68), 0.67, 0.06, brass)
    torus((lx, 0, 2.29), 0.36, 0.05, brass)
    point((lx - 0.3, -0.9, 2.0), 140, "#ffc070", 0.3)
    # a few parts on the bench
    torus((-3.7, -0.35, 0.99), 0.3, 0.11, joint)
    box((-4.3, 0.1, 1.1), (0.45, 0.45, 0.4), mat("#7c3aed"), 0.07)
    sun((-0.6, -0.8, 0.6), 2.0, "#fff1e0")
    sun((0.8, -0.2, 0.5), 0.8, "#9b6bf5")
    META["robot"] = {"cube": px((gx, f, cz)), "lamp": px((lx, 0, 1.95))}
    render("robot")


# ---------------------------------------------------------------- moon
def moon():
    new_scene((0, 0, 0.75), 29, "#372463", 0.8)
    craters = [(2.0, -0.55, 1.55, 0.62), (-4.1, 1.3, 0.75, 0.28), (-0.4, 1.9, 0.5, 0.18),
               (4.3, 1.6, 0.6, 0.22), (-3.3, -2.2, 0.6, 0.22), (0.1, -2.5, 0.35, 0.12)]
    rnd = random.Random(4)

    def height(x, y):
        z = -x * x / 45 - max(y - 1.2, 0) ** 2 * 0.16
        for cx, cy, r, d in craters:
            q = math.hypot(x - cx, y - cy) / r
            if q < 1:
                z += -d + (d + d * 0.55) * q ** 3
            elif q < 1.7:
                z += d * 0.55 * (1 - (q - 1) / 0.7) ** 2
        return z

    nx, ny = 360, 240
    verts, faces = [], []
    for j in range(ny + 1):
        y = -5 + 9.5 * j / ny
        for i in range(nx + 1):
            x = -7 + 14 * i / nx
            verts.append((x, y, height(x, y) + rnd.uniform(-0.006, 0.006)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    ground = mesh("moon", verts, faces, mat("#8a7fa8", rough=0.95))
    ground.data.materials.append(mat("#c0a2fb", rough=0.95))
    ground.data.materials.append(mat("#4c3a78", rough=0.95))
    for p in ground.data.polygons:
        for cx, cy, r, _ in craters:
            q = math.hypot(p.center.x - cx, p.center.y - cy) / r
            if q < 0.72:
                p.material_index = 2
            elif 0.9 < q < 1.18:
                p.material_index = 1
    for _ in range(38):
        x, y = rnd.uniform(-5, 5), rnd.uniform(-2.8, 1.8)
        if all(math.hypot(x - c[0], y - c[1]) > c[2] * 1.3 for c in craters):
            r = rnd.uniform(0.05, 0.13)
            sphere((x, y, height(x, y)), r, mat("#8a7fa8", rough=0.95), (1.3, 1, 0.7))

    # rover, facing the boxed crater
    X, Y = -2.0, -0.6
    g = height(X, Y)
    gold, white, dark = mat("#ffbe55", emit=0.8), mat("#f5f0ff", rough=0.4), mat("#1a1233")
    for dx in (-0.85, 0, 0.85):
        for dy in (-0.55, 0.55):
            p = (X + dx, Y + dy, g + 0.36)
            cyl(p, 0.37, 0.28, dark, rot=(math.pi / 2, 0, 0), bevel=0.07)
            cyl((p[0], p[1] + math.copysign(0.15, dy), p[2]), 0.17, 0.05, mat("#c0a2fb"), rot=(math.pi / 2, 0, 0))
    box((X, Y, g + 0.82), (2.1, 0.95, 0.52), white, 0.12)
    box((X, Y - 0.49, g + 0.78), (1.9, 0.04, 0.16), gold)
    # solar panel
    box((X - 0.55, Y, g + 1.3), (1.45, 1.05, 0.09), mat("#2f6a8f", rough=0.3), 0.02, (math.radians(14), math.radians(-10), 0))
    for k in (-0.35, 0.0, 0.35):
        box((X - 0.55 + k, Y, g + 1.36 + k * 0.18), (0.05, 1.05, 0.04), white, 0, (math.radians(14), math.radians(-10), 0))
    # mast + head
    bar((X + 0.65, Y, g + 1.0), (X + 0.65, Y, g + 2.05), 0.09, mat("#c0a2fb"))
    box((X + 0.72, Y, g + 2.25), (0.78, 0.55, 0.52), gold, 0.12)
    cyl((X + 1.12, Y - 0.05, g + 2.25), 0.19, 0.16, dark, rot=(0, math.pi / 2, 0), bevel=0.03)
    sphere((X + 0.9, Y - 0.29, g + 2.27), 0.13, mat("#8ff5ee", emit=1.0), (1, 0.4, 1))
    bar((X - 0.95, Y + 0.3, g + 1.0), (X - 1.3, Y + 0.3, g + 2.0), 0.04, white)
    sphere((X - 1.3, Y + 0.3, g + 2.05), 0.1, mat("#ff8fa0", emit=1.0))

    sun((-0.9, -0.25, 0.42), 3.6, "#fff1e0")
    sun((0.9, 0.3, 0.35), 0.9, "#7c3aed")
    point((X + 1.4, Y - 1.0, g + 1.4), 25, "#ffc070")
    cx, cy, r, _ = craters[0]
    pts = [px((cx + r * 1.12 * math.cos(a), cy + r * 1.12 * math.sin(a),
               height(cx + r * math.cos(a), cy + r * math.sin(a)))) for a in [i * math.pi / 24 for i in range(48)]]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    META["moon"] = {"box": [min(xs), min(ys), max(xs), max(ys)]}
    render("moon")


os.makedirs(OUT, exist_ok=True)
for scene in (ledger, lighthouse, robot, moon):
    scene()
with open(os.path.join(OUT, "meta.json"), "w") as fh:
    json.dump(META, fh)
