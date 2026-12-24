"""Build static FBX + collision + baked texture sets from the two source studies."""
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
out = root / 'Artifacts' / 'Optimized'
out.mkdir(parents=True, exist_ok=True)
name = Path(bpy.data.filepath).stem
collection = {'Relay': 'Relay_A07', 'Helmet': 'Helmet_M4'}[name]
assert bpy.app.background
ops = bpy.ops
scene = bpy.context.scene
scene.cycles.samples = 1
ctx = bpy.context
selected = [o for o in bpy.data.collections[collection].objects if o.name != 'Headform']
for o in list(scene.objects):
    if o not in selected and o.type not in ('CAMERA','LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True)


def choose(obj):
    ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    ctx.view_layer.objects.active = obj


def tris(obj):
    return sum(len(f.vertices)-2 for f in obj.data.polygons)


def collapse(obj, ratio):
    choose(obj)
    mod = obj.modifiers.new('Simplify','DECIMATE')
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    ops.object.modifier_apply(modifier=mod.name)
    obj.data.validate(clean_customdata=False)
    obj.data.update()


choose(selected[0])
for obj in selected:
    obj.select_set(True)
ops.object.convert(target='MESH')
ops.object.join()
obj = ctx.object
obj.name = 'SM_' + name
ops.object.transform_apply(location=True, rotation=True, scale=True)
stats = dict(sourceTriangles=tris(obj))
collapse(obj, .31)
print('REDUCED', tris(obj), stats, flush=True)
mesh = obj.data
while mesh.uv_layers:
    mesh.uv_layers.remove(mesh.uv_layers[0])
mesh.uv_layers.new(name="UV0")
ops.object.mode_set(mode='EDIT')
ops.mesh.select_all(action='SELECT')
ops.uv.smart_project(angle_limit=1.15, island_margin=.0015, margin_method='ADD')
ops.object.mode_set(mode='OBJECT')
print('UV', flush=True)
mats = list(mesh.materials)
images = {}
for channel in ('Normal','BaseColor','ERM'):
    tex = bpy.data.images.new('T_'+name+'_'+channel,1536,1536)
    images[channel] = tex
    if channel != 'BaseColor':
        tex.colorspace_settings.name = 'Non-Color'
    for m in mats:
        n = m.node_tree.nodes
        link = m.node_tree.links.new
        shader = n['Principled BSDF'].inputs
        if channel != 'Normal':
            emission = n.new('ShaderNodeEmission')
            link(emission.outputs[0],n['Material Output'].inputs[0])
            if channel == 'BaseColor':
                base = shader['Base Color']
                if base.is_linked:
                    link(base.links[0].from_socket, emission.inputs[0])
                else:
                    emission.inputs[0].default_value = base.default_value
            else:
                pack = n.new('ShaderNodeCombineXYZ')
                pack.inputs[0].default_value = shader['Emission Strength'].default_value / 5
                for i, key in enumerate(('Roughness','Metallic'), 1):
                    src = shader[key]
                    if src.is_linked:
                        link(src.links[0].from_socket,pack.inputs[i])
                    else:
                        pack.inputs[i].default_value = src.default_value
                link(pack.outputs[0], emission.inputs[0])
        target = n.new('ShaderNodeTexImage')
        target.image = tex
        n.active = target
    ops.object.bake(type='NORMAL' if channel=='Normal' else 'EMIT', margin=3,
                    margin_type='EXTEND',use_clear=True)
    tex.file_format = 'PNG'
    tex.filepath_raw = str(out/(tex.name+'.png'))
    tex.save()
    tex.filepath_raw = "//" + tex.name + ".png"
    print('BAKED', channel, flush=True)

material = bpy.data.materials.new('M_'+name)
material.use_nodes = True
n = material.node_tree.nodes
link = material.node_tree.links.new
shader = n['Principled BSDF'].inputs
nodes = {}
for channel, tex in images.items():
    node = n.new('ShaderNodeTexImage')
    node.image = tex
    nodes[channel] = node.outputs[0]
link(nodes['BaseColor'],shader['Base Color'])
link(nodes['BaseColor'],shader['Emission Color'])
normal = n.new('ShaderNodeNormalMap')
link(nodes['Normal'], normal.inputs['Color'])
link(normal.outputs[0],shader['Normal'])
split = n.new('ShaderNodeSeparateXYZ')
link(nodes['ERM'],split.inputs[0])
gain = n.new('ShaderNodeMath')
gain.operation = 'MULTIPLY'
gain.inputs[1].default_value = 5
link(split.outputs[0],gain.inputs[0])
link(gain.outputs[0],shader['Emission Strength'])
link(split.outputs[1],shader['Roughness'])
link(split.outputs[2],shader['Metallic'])
mesh.materials.clear()
mesh.materials.append(material)
ops.object.select_all(action='DESELECT')
if name == 'Relay':
    ops.mesh.primitive_cube_add(size=1, location=(0,-.08,0))
    hull = ctx.object
    hull.dimensions = (.34,.16,.41)
    ops.object.transform_apply(location=False,rotation=False,scale=True)
else:
    ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(0,-.016,.016))
    hull = ctx.object
    hull.dimensions = (.27,.28,.25)
    ops.object.transform_apply(location=False,rotation=False,scale=True)
hull.name = 'UCX_'+obj.name+'_00'
hull.hide_render = True
lod = obj.copy()
lod.data = mesh.copy()
scene.collection.objects.link(lod)
lod.name = obj.name+'_LOD1'
collapse(lod,.44)
for model in (obj,lod):
    choose(model)
    if model == obj:
        hull.select_set(True)
    stats[model.name] = tris(model)
    ops.export_scene.fbx(filepath=str(out/(model.name+'.fbx')), use_selection=True,
                         object_types={'MESH'},bake_anim=False,path_mode='STRIP')
assert stats[lod.name] < stats[obj.name] < stats['sourceTriangles']
lod.hide_render = True
lod.hide_set(True)
hull.hide_set(True)
choose(obj)
ops.wm.save_as_mainfile(relative_remap=False,filepath=str(out/(name+'.blend')))
for model in (obj,lod):
    print(model.name,stats[model.name],flush=True)
