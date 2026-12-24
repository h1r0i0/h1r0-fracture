"""Generate lower detail weighted geometry for the existing skeletons, without clips."""
import sys
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
from AuditMeshes import audit

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Use factory startup")
rows = []
for asset,ratio in [('Patrol/SK_Patrol',.31), ('Hands/SK_Viewmodel',.61)]:
    path = root/'Artifacts'/asset
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path)+'.fbx',use_anim=False)
    obj, = [o for o in bpy.context.scene.objects if o.type=='MESH']
    bpy.context.view_layer.objects.active = obj
    obj.modifiers.new('Distance','DECIMATE').ratio = ratio
    bpy.ops.object.modifier_move_to_index(modifier='Distance',index=0)
    bpy.ops.object.modifier_apply(modifier='Distance')
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    out = Path(str(path)+'_LOD1.fbx')
    bpy.ops.export_scene.fbx(filepath=str(out),add_leaf_bones=False,bake_anim=False,object_types={'MESH','ARMATURE'})
    row = audit(out)
    print('LOD',asset,row,flush=True)
    rows.append('| '+ ' | '.join(map(str,[asset,*row]))+' |')
header = (root/'Docs/MeshAudit.md').read_text(encoding='utf8').splitlines()[4:6]
(root/'Docs/SkeletalLOD.md').write_text('\n'.join(['# LOD1 · экспериментальные сетки без клипов','',*header,*rows,'','Повторить через blender -b --factory-startup --python-exit-code 1 -P Tools/SkeletalLOD.py. Использовать с исходным скелетом только после проверки деформаций и силуэтов в UE. Материалы пока не объединены.','']), encoding='utf8')
