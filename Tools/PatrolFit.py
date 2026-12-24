"""M4 head-turn study. Read the generated helmet scene, leave source intact."""
from math import radians
from pathlib import Path
import bpy

if not bpy.app.background or Path(bpy.data.filepath).name != 'Helmet.blend':
    raise RuntimeError('Requires Helmet.blend')
root = Path(__file__).resolve().parents[1]
out = root/'Artifacts'/'PatrolFit'
out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
ops = bpy.ops
head = scene.objects['Headform']
parts = [o for o in bpy.data.collections['Helmet_M4'].objects if o != head]
ops.object.select_all(action='DESELECT')
ops.object.armature_add(enter_editmode=True)
rig = bpy.context.object
rig.name = 'Patrol_Bust'
neck = rig.data.edit_bones[0]
neck.name = 'Neck'
neck.head, neck.tail = (0,.015,-.25), (0,.015,-.10)
skull = rig.data.edit_bones.new('Head')
skull.head, skull.tail = neck.tail, (0,.015,.08)
skull.parent = neck
skull.use_connect = True
ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
for obj in parts:
    initial = obj.matrix_world.copy()
    obj.parent, obj.parent_type, obj.parent_bone = rig, 'BONE', 'Head'
    obj.matrix_world = initial
groups = [head.vertex_groups.new(name=n) for n in ('Neck','Head')]
for v in head.data.vertices:
    t = max(0., min(1., (v.co.z+.222)/.092))
    weight = t*t*(3-2*t)
    for group, w in zip(groups, (1-weight,weight)):
        group.add([v.index], w, 'REPLACE')
    if abs(sum(g.weight for g in v.groups)-1) > .00001:
        raise ValueError(v.index)
mod = head.modifiers.new('Skin','ARMATURE')
mod.object = rig
mod.use_deform_preserve_volume = True
bpy.context.view_layer.objects.active = head
ops.object.modifier_move_to_index(modifier=mod.name, index=0)
scene.frame_start, scene.frame_end, scene.render.fps = 1, 91, 30
bone = rig.pose.bones['Head']
bone.rotation_mode = 'XYZ'
for frame, yaw in [(1,0),(19,-42),(29,-42),(58,42),(68,42),(91,0)]:
    bone.rotation_euler.y = radians(yaw)
    bone.keyframe_insert('rotation_euler', frame=frame)
scene.frame_set(1)
reference = {o.name: bone.matrix.inverted() @ o.matrix_world for o in parts}
worst = 0.
for frame in range(1,92):
    scene.frame_set(frame)
    for o in parts:
        delta = bone.matrix.inverted() @ o.matrix_world - reference[o.name]
        worst = max(worst, max(abs(x) for row in delta for x in row))
    if frame in (19,58) and abs(bone.rotation_euler.y) < .7:
        raise ValueError('Turn missing')
if worst > .00001:
    raise ValueError(worst)
print('PASS', len(parts), 'attachments', len(head.data.vertices), 'vertices', worst)
scene.frame_set(1)
ops.wm.save_as_mainfile(filepath=str(out/'PatrolFit.blend'))
scene.render.resolution_x = scene.render.resolution_y = 448
scene.render.resolution_percentage = 100
scene.cycles.samples = 5
scene.cycles.max_bounces = 2
for frame in (19,58):
    scene.frame_set(frame)
    scene.render.filepath = str(root/'Docs'/f'Fit{frame}.jpeg')
    ops.render.render(write_still=True)
