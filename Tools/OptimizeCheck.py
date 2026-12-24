"""Render the actual baked surfaces, then independently reimport both FBXs."""
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
out = root / 'Artifacts' / 'Optimized'
name = Path(bpy.data.filepath).stem
assert bpy.app.background and name in ('Helmet', 'Relay')
scene = bpy.context.scene
ops = bpy.ops
scene.cycles.samples = 5
scene.render.resolution_x = scene.render.resolution_y = 650
scene.render.use_file_extension = False
scene.render.image_settings.quality = 90
scene.world.color = (.054,.069,.085)
cam = scene.camera
model = scene.objects['SM_'+name]
counts = {}
for suffix in ('','_LOD1'):
    m = scene.objects[model.name+suffix].data
    counts[suffix] = sum(len(f.vertices)-2 for f in m.polygons)
for channel in ('BaseColor','ERM','Normal'):
    im = bpy.data.images['T_'+name+'_'+channel]
    assert im.has_data or im.size[0] > 0
    img = np.empty(1536*1536*4, dtype=np.float32)
    im.pixels.foreach_get(img)
    pix = img.reshape(-1,4)[:,:3]
    assert np.isfinite(pix).all() and pix.std(axis=0).max() > .005
    print(channel, pix.std(axis=0), flush=True)
cam.data.type = 'ORTHO'
cam.data.ortho_scale = .98 if name == 'Relay' else .37
target = Vector((0,-.10,-.18) if name=='Relay' else (0,-.012,.01))
for side, x in [('Front',.18),('Side',-1.12)]:
    cam.location = target + Vector((x,-1,.23))
    cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath = str(root/'Docs'/('Optimized'+name+side+'.jpeg'))
    ops.render.render(write_still=True)

for suffix in ('','_LOD1'):
    ops.wm.read_factory_settings(use_empty=True)
    key = 'SM_'+name+suffix
    ops.import_scene.fbx(filepath=str(out/(key+'.fbx')))
    objects = bpy.context.scene.objects
    if not suffix:
        hull = objects['UCX_'+key+'_00']
        assert len(hull.data.vertices) in (8,42)
    mesh = objects[key].data
    assert len(mesh.materials) == 1 and mesh.uv_layers.active
    count = sum(len(f.vertices)-2 for f in mesh.polygons)
    assert count == counts[suffix], (key,count,counts[suffix])
    uvs = [x for entry in mesh.uv_layers.active.data for x in entry.uv]
    print('FBX', key,count, min(uvs),max(uvs),tuple(objects[key].dimensions), flush=True)
    assert all(-.0001 <= u <= 1.0001 for u in uvs)
    assert all(v.normal.length > .99 for v in mesh.vertices)
