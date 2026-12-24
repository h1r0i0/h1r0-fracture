"""Sample actual Cycles poses. Run on each generated knife scene or Viewmodel.blend."""
import bpy
import math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

scene=bpy.context.scene
name=Path(bpy.data.filepath).stem
if not bpy.app.background or name not in ('Aurora','Vector','Ember','Viewmodel'):
    raise RuntimeError('Unexpected input')
root=Path(__file__).resolve().parents[1]
dest=root/'Artifacts'/'Frames'/name
dest.mkdir(parents=True,exist_ok=True)
rifle=name=='Viewmodel'
arm=scene.objects['Armature']
hand=arm.pose.bones['Hand_R']
scene.frame_set(1)
blade=None if rifle else scene.objects['SM_'+name]
bind=hand.matrix.inverted()@blade.matrix_world if blade else None
initial=hand.matrix.copy()
max_delta=max_turn=max_gap=max_bend=0
prev=initial
for frame in range(1,scene.frame_end+1):
    scene.frame_set(frame)
    angle=prev.to_quaternion().rotation_difference(hand.matrix.to_quaternion()).angle
    max_turn=max(max_turn,math.degrees(min(angle,math.tau-angle)))
    prev=hand.matrix.copy()
    if blade:
        fore=arm.pose.bones["Forearm_R"]
        palm=blade.matrix_world @ Vector((.025,.018,-.055)) - hand.head
        max_bend=max(max_bend,math.degrees(palm.angle(fore.tail-fore.head)))
        delta=hand.matrix.inverted()@blade.matrix_world-bind
        max_delta=max(max_delta,max(abs(x) for row in delta for x in row))
    max_gap=max(max_gap,(arm.pose.bones['Forearm_R'].tail-hand.head).length)
loop=(initial.translation-hand.head).length
print('CONTACT',name,'matrix error',max_delta,'wrist',max_gap,'max rotation',max_turn,'loop',loop,flush=True)
print("BEND",name,max_bend,flush=True)
if max_bend>8 or max_gap>.002 or loop>.0001 or max_turn>25 or max_delta>.0001:
    raise ValueError('Motion discontinuity')

scene.render.resolution_x=400
scene.render.resolution_y=224 if rifle else 280
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=91
scene.render.use_persistent_data=True
scene.cycles.samples=2
scene.cycles.max_bounces=1
if blade:
    # Travelling narrow reflection on physically shaded facets.
    bpy.ops.object.light_add(type='AREA')
    rim=bpy.context.object
    rim.data.shape='RECTANGLE'
    rim.data.size=.28
    rim.data.size_y=.016
    rim.data.energy=5
    rim.data.color=(.93,.96,1)
    if name=='Aurora':
        nodes=bpy.data.materials['Lumen'].node_tree.nodes
        strength=nodes['Principled BSDF'].inputs['Emission Strength']
        scene.use_nodes=True
        tree=scene.node_tree
        glow=tree.nodes.new('CompositorNodeGlare')
        glow.glare_type='FOG_GLOW'
        glow.quality='HIGH'
        tree.links.new(tree.nodes.get('Render Layers').outputs[0],glow.inputs[0])
        tree.links.new(glow.outputs[0],tree.nodes.get('Composite').inputs[0])
    tip=max(blade.data.vertices,key=lambda v:v.co.z).co.copy()
    scene.camera.data.lens=30
    for frame in range(1,74):
        scene.frame_set(frame)
        t=(frame-1)/72
        rim.location=(.39*math.sin(t*math.tau),-.24,.26)
        rim.rotation_euler=(-rim.location).to_track_quat('-Z','Y').to_euler()
        rim.keyframe_insert('location',frame=frame)
        rim.keyframe_insert('rotation_euler',frame=frame)
        if name=='Aurora':
            strength.default_value=1.8+12*math.sin(math.pi*t)**8
            strength.keyframe_insert('default_value',frame=frame)
        uv=world_to_camera_view(scene,scene.camera,blade.matrix_world@tip)
        if not (.01<uv.x<.99 and .01<uv.y<.99):
            raise ValueError(('tip cropped',frame,tuple(uv)))
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Inspect.blend'))
for frame in range(1,scene.frame_end,3):
    scene.frame_set(frame)
    scene.render.filepath=str(dest/f'{frame:03}.jpeg')
    bpy.ops.render.render(write_still=True)
