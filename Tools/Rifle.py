"""Fictional R-01 viewmodel study. Run in Blender 4.5 with factory startup."""
from pathlib import Path
from math import radians
import bpy
from mathutils import Vector

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Run in a fresh background process")
root = Path(__file__).resolve().parents[1]
out = root / "Artifacts" / "Rifle"
out.mkdir(parents=True, exist_ok=True)
ops = bpy.ops
ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
scene.frame_end = 126
scene.unit_settings.system = 'METRIC'
palette = {}
for name, color, metal in [
    ("Shell", (.09,.115,.13), .62), ("Inset", (.014,.019,.024), .32),
    ("Alloy", (.21,.24,.25), .8), ("Signal", (.94,.24,.035), .25),
    ("Ceramic", (.47,.48,.42), .18)]:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value = (*color, 1)
    p["Metallic"].default_value = metal
    p["Roughness"].default_value = .38
    palette[name] = m


def anchor(name, xyz, parent=None):
    item = bpy.data.objects.new(name, None)
    scene.collection.objects.link(item)
    item.parent = parent
    item.location = xyz
    item.empty_display_size = .015
    return item


body = anchor("R01", (0,0,0))
mag = anchor("Magazine", (0,.116,-.038), body)
for key, pos in {"Grip_R":(0,-.018,-.09), "Grip_L":(0,.277,-.045),
                 "Sight":(0,-.065,.108), "Muzzle":(0,.485,0)}.items():
    anchor(key, pos, body)


def part(name, xyz, size, mat="Shell", angle=0, parent=body, tube=False):
    if tube:
        ops.mesh.primitive_cylinder_add(vertices=24, radius=.5, depth=1)
    else:
        ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.scale = size
    ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.parent = parent
    o.location = xyz
    o.rotation_euler.x = radians(angle)
    o.data.materials.append(palette[mat])
    mod = o.modifiers.new("Chamfer", "BEVEL")
    mod.width = min(.008, min(size)*.19)
    mod.segments = 3
    mod.harden_normals = True
    ops.object.modifier_apply(modifier=mod.name)
    return o


part("Chassis", (0,.035,.009), (.072,.284,.094))
part("Spine", (0,.122,.055), (.048,.45,.019), "Inset")
part("Shoulder", (0,-.20,.012), (.058,.20,.056), "Inset")
part("Cheek", (0,-.236,.026), (.069,.15,.052))
part("Pad", (0,-.318,-.014), (.076,.03,.145), "Inset", -7)
part("Brace", (0,-.226,-.052), (.036,.164,.027), "Shell", 19)
part("Handle", (0,-.018,-.088), (.046,.052,.127), "Inset", -19)
part("Guard", (0,.044,-.071), (.014,.076,.008))
part("GuardFront", (0,.078,-.05), (.014,.01,.047))
part("Lever", (0,.034,-.047), (.009,.009,.032), "Alloy", 15)
part("Collar", (0,.116,-.034), (.066,.083,.028), "Inset")
part("Cassette", (0,0,-.078), (.048,.068,.156), "Shell", parent=mag)
part("Heel", (0,0,-.155), (.056,.078,.018), "Inset", parent=mag)
part("Band", (0,0,-.13), (.05,.07,.01), "Signal", parent=mag)
part("Fore", (0,.270,.006), (.065,.193,.081), "Ceramic")
part("Palm", (0,.269,-.036), (.057,.155,.018), "Inset")
part("Shroud", (0,.406,0), (.038,.038,.122), "Inset", 90, tube=True)
part("Tip", (0,.451,0), (.048,.048,.068), "Shell", 90, tube=True)
part("Face", (0,.486,0), (.032,.032,.003), "Inset", 90, tube=True)
for i in range(26):
    part("Rail", (0,-.086+i*.016,.066), (.042,.009,.007))
for side in (-1,1):
    part("Panel", (side*.036,.021,.01), (.006,.201,.057), "Inset")
    part("Cover", (side*.04,.016,.009), (.005,.157,.044))
    part("ID", (side*.043,-.035,.009), (.002,.026,.025), "Signal")
    for i in range(7):
        part("Vent", (side*.032,.202+i*.022,.013), (.004,.012,.039), "Inset", -25)
    for i in range(3):
        part("Flute", (side*.024,-.018+i*.018,-.068),
             (.003,.008,.091), "Inset", parent=mag)
    part("SightWall", (side*.026,.025,.102), (.009,.043,.061), "Inset")
part("SightBridge", (0,.025,.134), (.058,.043,.009), "Inset")
part("Mount", (0,.025,.076), (.063,.079,.014))

for frame, roll, yaw in [(1,0,0),(19,-38,24),(39,-38,24),(60,0,0)]:
    body.rotation_euler = (0,radians(roll),radians(yaw))
    body.keyframe_insert("rotation_euler", frame=frame)
for frame, drop in [(66,0),(83,.23),(98,.23),(116,0),(126,0)]:
    mag.location.z = -.038-drop
    mag.keyframe_insert("location", frame=frame)
for f, label in [(1,"Inspect"),(66,"Reload"),(116,"CommitMagazine"),(126,"Ready")]:
    scene.timeline_markers.new(label, frame=f)
for f in range(1,127):
    scene.frame_set(f)
    if mag.location.z > -.03799 or mag.location.z < -.26801:
        raise ValueError("Magazine curve overshoot")
    if f in (1,60,126) and (abs(body.rotation_euler.y) > .0001 or
                             abs(body.rotation_euler.z) > .0001):
        raise ValueError("Pose did not reset")
scene.frame_set(1)
ops.export_scene.fbx(filepath=str(out/"R01.fbx"), object_types={'MESH','EMPTY'},
                     bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
                     bake_anim_simplify_factor=0)
ops.object.camera_add(location=(1.12,-.55,.35))
scene.camera = cam = bpy.context.object
cam.rotation_euler = (Vector((0,.053,-.017))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 51
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (.12,.15,.19)
for pos, power, color in [((.6,.3,1),32,(1,.88,.73)), ((-.6,.5,.5),55,(.56,.8,1)),
                          ((.5,-.8,.1),13,(.7,.85,1))]:
    ops.object.light_add(type='AREA', location=pos)
    lamp = bpy.context.object
    lamp.rotation_euler = (-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.energy, lamp.data.size, lamp.data.color = power, .75, color
scene.render.engine = "CYCLES"
scene.cycles.samples = 6
scene.cycles.max_bounces = 2
scene.render.resolution_x, scene.render.resolution_y = 1100, 580
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.render.filepath = str(root/"Docs"/"Rifle.jpg")
ops.wm.save_as_mainfile(filepath=str(out/"R01.blend"))
ops.render.render(write_still=True)

ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
ops.import_scene.fbx(filepath=str(out/"R01.fbx"), anim_offset=0)
items = scene.objects
for name in ("Grip_R","Grip_L","Muzzle","Sight","Magazine"):
    if items[name].parent != items["R01"]:
        raise ValueError(name)
for f in range(1,127):
    scene.frame_set(f)
    position = items["Magazine"].matrix_world.translation
    angle = items["R01"].matrix_world.to_quaternion().angle
    if f in (1,60,66,116,126) and (angle > .001 or
            (position-Vector((0,.116,-.038))).length > .0001):
        raise ValueError((f,position,angle))
    if f in (83,98) and abs(position.z+.268) > .0001:
        raise ValueError((f,position))
    if f in (19,39) and angle < .6:
        raise ValueError("Missing inspect motion")
print("PASS FBX attachments and animation keys")
