"""Line drawing of the ship (grand_voyage_v02), read only.

blender -b <grand_voyage_v02.blend> --python tools/blender_plan.py -- out.png yaw elevation width [thickness]
Output: flat colours by part (hull red, sail green, light blue) with black lines on transparency.
"""
import bpy, math, sys
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
OUT, YAW, EL, W = a[0], math.radians(float(a[1])), math.radians(float(a[2])), int(a[3])
TH = float(a[4]) if len(a) > 4 else W / 480
sc = bpy.context.scene
root = bpy.data.objects["SHIP_Root"]
keep = {root, *root.children_recursive}
for o in list(bpy.data.objects):
    if o not in keep:
        bpy.data.objects.remove(o, do_unlink=True)
root.animation_data_clear()
root.location, root.rotation_euler = (0, 0, 0), (0, 0, 0)

used = {s.material.name for o in keep if hasattr(o.data, "materials") for s in o.material_slots if s.material}
print("USED", sorted(used))
for m in bpy.data.materials:
    n = m.name.lower()
    col = (0, 0, 1, 1) if any(k in n for k in ("glow", "window", "flame", "lantern", "lamp")) else (0, 1, 0, 1) if any(k in n for k in ("sail", "flag")) else (1, 0, 0, 1)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value = col
    nt.links.new(e.outputs[0], out.inputs[0])

d = Vector((math.cos(YAW) * math.cos(EL), math.sin(YAW) * math.cos(EL), math.sin(EL)))  # from ship to camera
cam = bpy.data.cameras.new("P")
cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", 36, 500
co = bpy.data.objects.new("P", cam)
sc.collection.objects.link(co)
co.location = Vector((0, 2.5, 10.2)) + d * 120
co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
sc.camera = co
sc.world = None
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.use_raytracing = False
sc.eevee.taa_render_samples = 8
sc.view_settings.view_transform, sc.view_settings.look = "Raw", "None"
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, int(W * .8), 100
sc.render.use_freestyle = True
sc.render.line_thickness_mode = "ABSOLUTE"
fs = bpy.context.view_layer.freestyle_settings
bpy.context.view_layer.use_freestyle = True
while fs.linesets:
    fs.linesets.remove(fs.linesets[0])
fs.crease_angle = math.radians(120)
ls = fs.linesets.new("plan")
ls.select_silhouette = ls.select_border = ls.select_crease = True
ls.linestyle.color, ls.linestyle.thickness = (0, 0, 0), TH
sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
# where the labelled parts land, in 0..1 image space
from bpy_extras.object_utils import world_to_camera_view as wv
for n, p in dict(nest=(0, 0, 14.6), bow=(0, 18.7, 9), stern=(0, -13, 6), lantern=(0, -13.5, 9.5), hold=(4.5, 0, 1)).items():
    v = wv(sc, co, Vector(p))
    print("PT", n, round(v.x, 3), round(1 - v.y, 3))
