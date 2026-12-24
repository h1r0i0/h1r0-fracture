"""Reimport both the static knife and an independent bind mesh for the glove."""
import bpy
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
src=root/'Artifacts/Knives'
if not bpy.app.background or Path(bpy.data.filepath).resolve()!=src/'Aurora.blend':
    raise RuntimeError('Open the generated Aurora scene in background')
ops=bpy.ops
scene=bpy.context.scene
scene.frame_set(1)
ops.object.select_all(action='DESELECT')
arm=scene.objects['Armature']
glove=scene.objects['Glove_R']
bones=set(arm.data.bones.keys())
for obj in (glove,arm):
    obj.select_set(True)
bpy.context.view_layer.objects.active=arm
bind=src/'SK_AuroraGlove.fbx'
ops.export_scene.fbx(filepath=str(bind),use_selection=True,object_types={'MESH','ARMATURE'},
                     add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
report={}
for key,path in [('Glove_R',bind),('SM_Aurora',src/'SM_Aurora.fbx')]:
    data=scene.objects[key].data
    report[key]=[len(data.vertices),len(data.loop_triangles)]
for key,path in [('Glove_R',bind),('SM_Aurora',src/'SM_Aurora.fbx')]:
    ops.wm.read_factory_settings(use_empty=True)
    ops.import_scene.fbx(filepath=str(path),use_anim=False)
    obj,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    data=obj.data
    actual=[len(data.vertices),len(data.loop_triangles)]
    print(key,actual,report[key],flush=True)
    assert actual==report[key] and data.uv_layers
    if key=='Glove_R':
        rig=obj.find_armature()
        assert rig and set(rig.data.bones.keys())==bones
        assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in data.vertices)
report['bones']=len(bones)
(root/'Reports/AuroraFBX.json').write_text(json.dumps(report,indent=2)+'\n')
