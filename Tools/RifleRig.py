"""Bake the Blender R-01 motion into a single skinned mesh and verify FBX."""
from pathlib import Path
import bpy
from mathutils import Vector

ops = bpy.ops
scene = bpy.context.scene
root = Path(__file__).resolve().parents[1]
out = root / "Artifacts" / "RifleRig"
out.mkdir(parents=True, exist_ok=True)
if not bpy.app.background or Path(bpy.data.filepath).name != "R01.blend":
    raise RuntimeError("Open generated R01.blend in background mode")
if scene.render.fps != 30 or scene.frame_end != 126:
    raise ValueError("Unexpected source timing")

frames = range(1, 127)
names = ("R01", "Magazine", "Grip_R", "Grip_L", "Sight", "Muzzle")
source = {}
for frame in frames:
    scene.frame_set(frame)
    source[frame] = {n: scene.objects[n].matrix_world.copy() for n in names}
scene.frame_set(1)
parts = [o for o in scene.objects if o.type == "MESH"]
for o in parts:
    group = o.parent.name
    assert group in names[:2]
    original = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = original
    o.vertex_groups.new(name=group).add(list(range(len(o.data.vertices))), 1, "REPLACE")
ops.object.select_all(action="DESELECT")
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = scene.objects["Chassis"]
ops.object.join()
mesh = bpy.context.object
mesh.name = "SK_R01"
ops.object.transform_apply(location=True, rotation=True, scale=True)
for name in reversed(names):
    bpy.data.objects.remove(scene.objects[name], do_unlink=True)

ops.object.armature_add(enter_editmode=True)
rig = bpy.context.object
rig.name = "Armature"
bones = rig.data.edit_bones
base = bones[0]
base.name = "Root"
base.tail = (0,.03,0)
for name in names:
    b = bones.new(name)
    b.head = source[1][name].translation
    b.tail = b.head + Vector((0,.02,0))
    b.parent = base if name == "R01" else bones["R01"]
ops.object.mode_set(mode="OBJECT")
mesh.parent = rig
mesh.modifiers.new("Skin", "ARMATURE").object = rig
for frame in frames:
    pose = source[frame]
    body = rig.pose.bones["R01"]
    body.rotation_quaternion = pose["R01"].to_quaternion()
    body.keyframe_insert("rotation_quaternion", frame=frame)
    mag = rig.pose.bones["Magazine"]
    mag.location = (pose["R01"].inverted() @ pose["Magazine"]).translation - source[1]["Magazine"].translation
    mag.keyframe_insert("location", frame=frame)
rig.animation_data.action.name = "R01_Inspect_Reload"
scene.frame_set(1)


def verify(arm, model):
    counts = {"R01": 0, "Magazine": 0}
    for v in model.data.vertices:
        groups = [g for g in v.groups if g.weight > 1e-6]
        if len(groups) != 1 or abs(groups[0].weight - 1) > .00001:
            raise ValueError("Invalid rigid assignment")
        counts[model.vertex_groups[groups[0].group].name] += 1
    if min(counts.values()) == 0 or model.find_armature() != arm:
        raise ValueError("Incomplete skin")
    worst = 0
    for frame in frames:
        scene.frame_set(frame)
        for name in names:
            pos = (arm.matrix_world @ arm.pose.bones[name].matrix).translation
            error = (pos - source[frame][name].translation).length
            if error > .0001:
                raise ValueError((name, frame, pos, error))
            worst = max(worst, error)
    scene.frame_set(1)
    print("PASS positions 126 x 6", counts, "max error (m)", worst)
    return counts


counts = verify(rig, mesh)
ops.object.select_all(action="DESELECT")
rig.select_set(True)
mesh.select_set(True)
ops.export_scene.fbx(filepath=str(out/"SK_R01.fbx"), use_selection=True,
                     object_types={"MESH", "ARMATURE"}, add_leaf_bones=False,
                     bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
                     bake_anim_simplify_factor=0, bake_anim_step=1)
ops.wm.save_as_mainfile(filepath=str(out/"SK_R01.blend"))

# Compare against the original empties, not merely the baked pose.
ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
ops.import_scene.fbx(filepath=str(out/"SK_R01.fbx"), anim_offset=0)
rig, = [o for o in scene.objects if o.type == "ARMATURE"]
mesh, = [o for o in scene.objects if o.type == "MESH"]
if verify(rig, mesh) != counts:
    raise ValueError("Vertex counts changed in FBX")

# Render four evaluated FBX poses in an orthographic studio. No image compositing.
scene.world = bpy.data.worlds.new("Slate")
scene.world.color = (.022, .036, .048)
ops.object.camera_add(location=(0, 0, 3))
scene.camera = camera = bpy.context.object
camera.data.type = "ORTHO"
camera.data.ortho_scale = 2.12
direction = Vector((1,-.33,.22))
view = (-direction).to_track_quat("-Z", "Y").inverted().to_matrix().to_4x4()
ink = bpy.data.materials.new("Caption")
ink.use_nodes = True
tree = ink.node_tree
emit = tree.nodes.new('ShaderNodeEmission')
emit.inputs[0].default_value = (.98,.46,.125,1)
tree.links.new(emit.outputs[0], tree.nodes["Material Output"].inputs[0])
for i, (frame, caption) in enumerate([(1,"READY"),(29,"INSPECT"),(90,"REMOVE"),(116,"LOCK")]):
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    geom = bpy.data.meshes.new_from_object(mesh.evaluated_get(graph))
    geom.transform(view @ mesh.matrix_world)
    low = Vector(min(v.co[j] for v in geom.vertices) for j in range(3))
    high = Vector(max(v.co[j] for v in geom.vertices) for j in range(3))
    anchor = Vector((-.52 + (i % 2)*1.04, .315 - (i // 2)*.70, 0))
    shot = bpy.data.objects.new(caption, geom)
    scene.collection.objects.link(shot)
    shot.location = anchor - (low+high)*.5
    ops.object.text_add(location=anchor + Vector((-.45,.293,.4)))
    text = bpy.context.object.data
    text.body = f"R-01    /    {frame:03d}     +     {caption}"
    text.size = .034
    text.space_character = 1.1
    text.materials.append(ink)
mesh.hide_render = True
for loc, power, color in [((0,1.5,1.2),110,(1,.88,.74)), ((-.5,.5,-.9),100,(.56,.8,1)),
                         ((.3,-1.5,1),58,(.7,.85,1))]:
    ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.object
    lamp.rotation_euler = (-lamp.location).to_track_quat("-Z","Y").to_euler()
    lamp.data.energy, lamp.data.size, lamp.data.color = power, 2, color
scene.render.engine = "CYCLES"
scene.cycles.samples = 5
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1320, 880
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 91
scene.render.use_file_extension = False
scene.render.filepath = str(root / "Docs" / "RifleRig.jpeg")
ops.render.render(write_still=True)
