"""Three original fictional knife cosmetics. Blender 4.5, input Viewmodel.blend."""
from pathlib import Path
from math import sin,cos,pi,radians
import sys
import bpy,bmesh
from mathutils import Vector as V, Matrix as M, Euler
ops=bpy.ops
if not bpy.app.background or Path(bpy.data.filepath).name!='Viewmodel.blend':
    raise RuntimeError('Open the FPSHands output in background')
root=Path(__file__).resolve().parents[1]
out=root/'Artifacts'/'Knives'
out.mkdir(exist_ok=True,parents=True)
styles=['Aurora','Vector','Ember']
colors=[(.46,.09,1.),(.04,.77,.93),(1.,.19,.025)]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
index=int(args[0]) if args else 0
name=styles[index]
color=colors[index]
scene=bpy.context.scene
scene.frame_set(1)
scene.frame_end=73
scene.timeline_markers.clear()
arm=scene.objects['Armature']
mesh=scene.objects['SK_Viewmodel']
arm.animation_data_clear()
for pb in arm.pose.bones:
    pb.matrix_basis=M.Identity(4)
bm=bmesh.new()
bm.from_mesh(mesh.data)
layer=bm.verts.layers.deform.active
reject=[v for v in bm.verts if not any(mesh.vertex_groups[i].name in ('Upper_R','Forearm_R') for i in v[layer].keys())]
bmesh.ops.delete(bm,geom=reject,context='VERTS')
elbow=arm.data.bones['Forearm_R'].head_local
wrist=arm.data.bones['Forearm_R'].tail_local
along=wrist-elbow
for v in bm.verts:
    t=(v.co-elbow).dot(along)/along.length_squared
    if t>.60:
        mid=elbow+along*t
        v.co=mid+(v.co-mid)*(1-.21*min(1,(t-.60)/.18))-along*(.052*max(0,(t-.6)/.4))
bm.to_mesh(mesh.data)
bm.free()
mesh.name='Glove_R'
sys.path.insert(0,str(root/'Tools'))
from KnifeGrip import fit
offset=fit(arm,mesh)

def finish(label,rgb,metal=.85,rough=.24,emission=0):
    mat=bpy.data.materials.new(label)
    mat.use_nodes=True
    n=mat.node_tree.nodes
    link=mat.node_tree.links.new
    shader=n['Principled BSDF'].inputs
    shader['Base Color'].default_value=(*rgb,1)
    shader['Metallic'].default_value=metal
    shader['Roughness'].default_value=rough
    if emission:
        shader['Emission Color'].default_value=(*rgb,1)
        shader['Emission Strength'].default_value=emission
    else:
        t=n.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value=560
        t.inputs['Detail'].default_value=3
        link(n.new('ShaderNodeTexCoord').outputs['Object'], t.inputs['Vector'])
        b=n.new('ShaderNodeBump')
        b.inputs['Distance'].default_value=.00007
        b.inputs['Strength'].default_value=.17
        link(t.outputs[0],b.inputs['Height'])
        link(b.outputs[0],shader['Normal'])
    return mat

edge=finish('Honed',(.68,.78,.88),.98,.135)
plate=finish('Tempered',[(.23,.12,.39),(.115,.18,.22),(.37,.155,.052)][index],.9,.22)
dark=finish('DLC',(.028,.036,.049),.68,.31)
rubber=finish('Grip',(.018,.023,.03),.05,.52)
trim=finish('Anodized',color,.59,.22)
arc=finish('Lumen',color,.23,.16,2.4)
items=[]
def assign(o,mat,bevel=0):
    o.data.materials.append(mat)
    if bevel:
        mod=o.modifiers.new('Polished edge','BEVEL')
        mod.width=bevel*.001
        mod.segments=3
        mod.harden_normals=True
        ops.object.modifier_apply(modifier=mod.name)
    items.append(o)
    return o

def piece(p,size,mat,rot=0,bevel=.6):
    ops.mesh.primitive_cube_add(size=1,location=V(p)*.001)
    o=bpy.context.object
    o.scale=V(size)*.001
    ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler.y=radians(rot)
    return assign(o,mat,bevel)

def disc(p,r,h,mat,n=32):
    ops.mesh.primitive_cylinder_add(vertices=n,radius=r*.001,depth=h*.001,
        location=V(p)*.001,rotation=(pi/2,0,0))
    return assign(bpy.context.object,mat,min(r*.14,h*.28))

def ribbon(a,b,w,mat,y):
    from math import atan2,degrees
    x,z=a
    u,v=b
    piece(((x+u)/2,y,(z+v)/2),(w,.42,((u-x)**2+(v-z)**2)**.5+.25),
          mat,degrees(atan2(u-x,v-z)),min(.16,w*.25))

# Each cross-section describes the spine, fuller and changing grind angle.
sections=[
 [(0,-16,16),(15,-18,19),(39,-17,21),(71,-19,22),(105,-26,19),
  (132,-39,9),(154,-55,-11),(168,-68,-39),(173,-79,-78)],
 [(0,-18,17),(18,-18,17),(23,-15,17),(83,-15,17),(93,-18,17),
  (138,-18,17),(158,-18,-3),(177,-18,-17.6)],
 [(0,-14,14),(23,-17,17),(59,-18,20),(91,-14,23),(124,-1,29),
  (147,17,41),(158,34,56),(163,53,66),(165,70,71)]][index]
verts=[]
faces=[]
slots=[]
for j,(z,x0,x1) in enumerate(sections):
    thick=min(3.4,(x1-x0)*.27)
    for t,d in [(0,0),(.22,-.84),(.49,-1),(.71,-1),(.92,-.65),(1,0),
                (.92,.65),(.71,1),(.49,1),(.22,.84)]:
        verts.append(((x0+(x1-x0)*t)*.001,thick*d*.001,z*.001))
    if j:
        for i in range(10):
            a=(j-1)*10+i
            b=(j-1)*10+(i+1)%10
            faces.append((a,b,b+10,a+10))
            slots.append([0,1,2,1,0,0,1,2,1,0][i])
faces.extend([tuple(reversed(range(10))),tuple(range(len(verts)-10,len(verts)))])
data=bpy.data.meshes.new(name)
data.from_pydata(verts,[],faces)
for mat in (edge,plate,dark):
    data.materials.append(mat)
for poly,s in zip(data.polygons,slots):
    poly.material_index=s
blade=bpy.data.objects.new(name,data)
scene.collection.objects.link(blade)
items.append(blade)
for sign in (-1,1):
    track=[(x+(y-x)*.59,z) for z,x,y in sections[1:-2]]
    for a,b in zip(track,track[1:]):
        ribbon(a,b,2.4,trim,sign*3.49)
        ribbon(a,b,.65,arc,sign*3.75)
    for j in range(5):
        piece((3.7,sign*3.62,6+j*1.65),(3,.36,.67),edge,12,.12)
    for j in range(3):
        z=-11-j*62
        disc((0,sign*16,z),5.1,2.6,edge)
        disc((0,sign*17.6,z),3.4,1.3,dark,6)
        disc((0,sign*18.35,z),1.45,.55,trim,6)
piece((0,0,-72),(31,29,145),dark,bevel=6)
for j in range(13):
    piece((0,0,-26-j*8),(34,31,6.9),rubber,bevel=2.3)
piece((0,0,-4),(64 if index!=2 else 51,32,10),plate,bevel=3)
piece((0,0,-1),(51,29,3),trim,bevel=1)
piece((0,0,-143),(36,34,13),plate,bevel=3)
piece((0,0,-137),(35,33,3),arc,bevel=1)
if index==0:
    for k in (-1,1):
        piece((k*23,0,4),(7,18,23),dark,k*23,2)
        piece((k*24,-9,5),(2,.7,15),arc,k*23,.3)
elif index==1:
    for j in range(7):
        piece((17,0,30+j*6),(4,4,3.6),dark,26)
    piece((24,0,7),(12,13,25),dark,17,2)
    disc((25,0,8),3,14,trim,6)
else:
    ops.mesh.primitive_torus_add(major_radius=.022,minor_radius=.0045,
        location=(.014,0,-.165),rotation=(pi/2,0,0))
    assign(bpy.context.object,plate)
    for j in range(9):
        piece((-16,0,12+j*5),(5,4,1.9),trim,-18)
ops.object.select_all(action='DESELECT')
for o in items:
    o.select_set(True)
bpy.context.view_layer.objects.active=blade
ops.object.join()
blade.name='SM_'+name
ops.object.mode_set(mode='EDIT')
ops.mesh.select_all(action='SELECT')
ops.uv.smart_project(island_margin=.002)
ops.object.mode_set(mode='OBJECT')
ops.export_scene.fbx(filepath=str(out/(blade.name+'.fbx')), use_selection=True,
                     object_types={'MESH'}, bake_anim=False,path_mode='STRIP')
print('KNIFE',name,len(blade.data.vertices),len(blade.data.loop_triangles),flush=True)
# Handle follows the metacarpals without a release or a teleport.
def motion(t):
    wave=.5-.5*cos(t*2*pi)
    turn=sin(t*2*pi)*wave
    pitch=[6,3,1][index]+[8,12,12][index]*wave
    swing=[-41,-45,-46][index]+[23,50,27][index]*wave
    twist=[26,28,29][index]+[35,-39,32][index]*turn
    q=M.Translation(V((.042-.073*wave,.042+.035*wave,-.012+.013*wave)))
    return q@Euler(tuple(map(radians,(pitch,swing,twist))),'ZXY').to_matrix().to_4x4()

rest=arm.data.bones['Hand_R'].matrix_local
hand=arm.pose.bones['Hand_R']
blade.rotation_mode='QUATERNION'
for f in range(1,74):
    scene.frame_set(f)
    tr=motion((f-1)/72)
    hand.matrix_basis=rest.inverted()@tr@rest
    blade.matrix_world=tr@M.Translation(offset)
    for obj in (hand,blade):
        obj.keyframe_insert('location',frame=f)
        obj.keyframe_insert('rotation_quaternion',frame=f)
scene.frame_set(1)
scene.camera.location=(0,-.405,.035)
scene.camera.rotation_euler=(radians(84),0,0)
scene.camera.data.lens=32
scene.world.color=(.036,.052,.088)
for obj in list(scene.objects):
    if obj.type=='LIGHT':
        bpy.data.objects.remove(obj,do_unlink=True)
for pos,energy,tint,size in [((-.35,-.3,.34),8,(1,.93,.8),.36),
                              ((.32,.17,.16),12,color,.22),
                              ((-.23,.24,-.08),7,(.26,.56,1),.34),
                              ((.28,-.42,.12),6,(.75,.89,1),.22)]:
    ops.object.light_add(type='AREA',location=pos)
    light=bpy.context.object
    light.data.shape='RECTANGLE'
    light.data.size=size
    light.data.size_y=.047
    light.data.color=tint
    light.data.energy=energy*.56
    light.rotation_euler=(-V(pos)).to_track_quat('-Z','Y').to_euler()
# Painted studio cyclorama with a soft cyan horizon.
ops.mesh.primitive_plane_add(size=4,location=(0,.62,0),rotation=(pi/2,0,0))
back=finish('Backdrop',(.009,.014,.024),0,.85)
bpy.context.object.data.materials.append(back)
scene.cycles.samples=4
scene.cycles.max_bounces=2
scene.render.resolution_x=640
scene.render.resolution_y=448
scene.render.image_settings.quality=92
scene.render.filepath='//Frames/'
ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
for frame in (1,37):
    scene.frame_set(frame)
    scene.render.filepath=str(root/'Docs'/f'{name}{frame}.jpeg')
    ops.render.render(write_still=True)
