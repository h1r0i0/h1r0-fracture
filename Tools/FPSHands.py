"""First-person glove fitting and animation on the editable R01.blend source."""
from pathlib import Path
from math import sin, cos, pi, radians
import bpy
from mathutils import Vector as V, Matrix as M

if not bpy.app.background or Path(bpy.data.filepath).name not in ('R01.blend','R01Detail.blend'):
    raise RuntimeError('Run in background on the generated R01.blend')
ops = bpy.ops
scene = bpy.context.scene
root = Path(__file__).resolve().parents[1]
out = root/'Artifacts'/'Hands'
out.mkdir(exist_ok=True, parents=True)
scene.frame_set(1)
scene.frame_end = 180
scene.timeline_markers.clear()
for frame, label in [(1,'Ready'),(15,'ADS'),(35,'Lower'),(49,'Inspect'),(93,'Reload'),
                     (111,'Grab'),(130,'Clear'),(151,'CommitMagazine'),(180,'Return')]:
    scene.timeline_markers.new(label, frame=frame)
parts = [o for o in scene.objects if o.type == 'MESH']
for o in parts:
    parent = o.parent.name
    matrix = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = matrix
    o.vertex_groups.new(name=parent).add(list(range(len(o.data.vertices))),1,'REPLACE')
for obj in list(scene.objects):
    if obj.type == 'EMPTY':
        bpy.data.objects.remove(obj,do_unlink=True)

def fabric(name, tint, scale, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = n['Principled BSDF'].inputs
    bs['Roughness'].default_value = rough
    bs['Sheen Weight'].default_value = .24
    tex = n.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = 3
    link(n.new('ShaderNodeTexCoord').outputs['Object'],tex.inputs['Vector'])
    bump = n.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .00048
    bump.inputs['Strength'].default_value = .44
    link(tex.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs['Normal'])
    ramp = n.new('ShaderNodeValToRGB')
    for e,f in zip(ramp.color_ramp.elements,(.38,1.45)):
        e.color = (*(x*f for x in tint),1)
    link(tex.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],bs['Base Color'])
    return m

hide = fabric('Graphite suede',(.041,.045,.043),970,.62)
weave = fabric('Olive ripstop',(.126,.137,.092),570,.76)
shell = fabric('Impact rubber',(.018,.021,.022),1300,.39)
thread = fabric('Binding',(.245,.227,.151),870,.7)
orange = bpy.data.materials['Signal']
bones = {}
def bone(name,start,end,parent='Root'):
    bones[name] = V(start),V(end),parent

bone('Root',(0,0,0),(0,.04,0),None)
bone('R01',(0,0,0),(0,.03,0))
bone('Magazine',(0,.116,-.038),(0,.146,-.038),'R01')
for name,p in dict(Grip_R=(0,-.018,-.09),Grip_L=(0,.277,-.045),
                   Sight=(0,-.065,.108),Muzzle=(0,.485,0)).items():
    bone(name,p,V(p)+V((0,.02,0)),'R01')

def loft(label, rings, axis, mat, sides=16, ripple=0):
    """Closed elliptical cross-sections. Ring = center, radii, skin weights."""
    pts, faces, weights = [], [], {}
    for j,(center,a,b,skin) in enumerate(rings):
        forward = (V(rings[min(j+1,len(rings)-1)][0])-V(rings[max(0,j-1)][0])).normalized()
        v = forward.cross(V(axis)).normalized()
        u = v.cross(forward)
        if u.length < .9:
            raise ValueError(label)
        for k in range(sides):
            t = k*2*pi/sides
            w = 1+ripple*sin(5*t+j*.71)*cos(3*t-j*.29)
            for key,value in skin.items():
                weights.setdefault(key,{}).setdefault(value,[]).append(len(pts))
            pts.append(V(center)+(a*cos(t)*u+b*sin(t)*v)*w)
            if j:
                x=(j-1)*sides+k
                y=(j-1)*sides+(k+1)%sides
                faces.append((x,y,y+sides,x+sides))
    faces.extend([tuple(reversed(range(sides))),tuple(range(len(pts)-sides,len(pts)))])
    data = bpy.data.meshes.new(label)
    data.from_pydata(pts,[],faces)
    data.materials.append(mat)
    for poly in data.polygons:
        poly.use_smooth = len(poly.vertices)==4
    o = bpy.data.objects.new(label,data)
    scene.collection.objects.link(o)
    for key,groups in weights.items():
        g=o.vertex_groups.new(name=key)
        for amount,ids in groups.items():
            g.add(ids,amount,'REPLACE')
    parts.append(o)

def pad(label,p,direction,axis,length,width,depth,mat,key):
    profile=[(-1,.32),(-.87,.8),(-.6,.97),(0,1),(.6,.97),(.87,.8),(1,.32)]
    loft(label,[(V(p)+V(direction).normalized()*length*t,width*w,depth*w,{key:1})
                for t,w in profile],axis,mat,12)

def finger(side, digit, coords, radius, axis):
    chain = [V(p)*.001 for p in coords]
    parent='Hand_'+side
    profile=[]
    for i in range(3):
        name=f'{digit}_{i+1}_{side}'
        a,b=chain[i:i+2]
        bone(name,a,b,parent)
        for t,scale in [(0,1.02),(.18,1),(.51,.96),(.77,.98),(.92,1)]:
            blend = {name:1}
            if t==0:
                blend={parent:.5,name:.5}
            if t==.92 and i<2:
                blend={name:.78,f'{digit}_{i+2}_{side}':.22}
            r=radius*scale*(1-.075*i)
            profile.append((a.lerp(b,t),r*.94,r,blend))
        normal=(b-a).normalized().cross(V(axis)).normalized()
        if side=='R':
            normal=-normal
        if digit!='Thumb':
            pad('Articulated cap',a.lerp(b,.47)+normal*radius*.78,b-a,axis,
                (b-a).length*.35,radius*.81,radius*.3,shell if i==0 else weave,name)
        parent=name
    for t,r in [(1,.65),(1.09,.38),(1.12,.1)]:
        profile.append((a.lerp(b,t),r*radius,r*radius,{parent:1}))
    loft(digit,profile,axis,hide)

for side,sign in [('L',-1),('R',1)]:
    wrist=V((-.062,.196,-.069) if sign<0 else (.043,-.094,-.097))
    shoulder=V((sign*.176,-.337,-.091))
    elbow=V((sign*.205,-.104,-.288) if sign<0 else (.265,-.253,-.295))
    upper,fore,hand='Upper_'+side,'Forearm_'+side,'Hand_'+side
    bone(upper,shoulder,elbow)
    bone(fore,elbow,wrist,upper)
    bone(hand,wrist,wrist+V((0,.075,0)))
    axis=(1,0,0)
    for key,a,b in [(upper,shoulder,elbow),(fore,elbow,wrist)]:
        path=[]
        for i in range(41):
            t=i/40
            radius=(.053-.019*t+.009*sin(t*pi)) if key==fore else .058-.005*t
            radius*=1+.047*sin(48*t+.6*sin(t*7))+.021*cos(72*t)
            if key==fore and t>=.775:
                radius=min(radius,.031)
            path.append((a.lerp(b,t),radius,radius*.94,{key:1}))
        loft('Field sleeve',path,axis,weave,24,.042)
    for start,end,r,material in [(.78,1.032,.038,hide),(.81,.93,.041,shell),
                                   (.82,.832,.0414,thread),(.915,.924,.0414,thread)]:
        loft('Cuff',[(elbow.lerp(wrist,start+(end-start)*t),r*w,r*w*.94,{fore:1})
            for t,w in [(0,.94),(.05,1),(.95,1),(1,.94)]],axis,material,28)
    if side=='R':
        palm=[(43,-103,-97,22,28),(42,-81,-94,24,34),(41,-59,-92,23,40),
              (41,-35,-90,20,42),(40,-18,-89,17,41),(39,-6,-89,12,36)]
        finger('R','Index',[(39,-9,-54),(37,27,-49),(34,50,-47),(32,68,-46)],.010,(0,0,1))
        for i,digit in enumerate(['Middle','Ring','Little']):
            z=-85-19*i
            y=-3-7*i
            finger('R',digit,[(39,y-14,z),(28,y+20,z),(1,y+24,z),(-19+i*4,y+19,z)],
                   .0102-i*.00065,(0,0,1))
        finger('R','Thumb',[(27,-69,-74),(3,-62,-60),(-26,-51,-55),(-33,-28,-53)],.013,(0,0,1))
    else:
        palm=[(-62,183,-69,24,25),(-59,203,-61,25,32),(-54,227,-49,22,36),
              (-50,250,-43,19,33),(-48,276,-38,16,30),(-47,298,-36,12,21)]
        for i,digit in enumerate(['Index','Middle','Ring','Little']):
            y=288-i*21
            finger('L',digit,[(-44,y,-43),(-17,y,-57),(14-i*2,y,-56),(36-i*3,y,-42)],
                   .0106-i*.0006,(0,1,0))
        finger('L','Thumb',[(-58,218,-32),(-51,232,-4),(-48,254,12),(-46,278,17)],.013,(1,0,0))
    loft('Palm',[(V((x,y,z))*.001,a*.001,b*.001,{hand:1}) for x,y,z,a,b in palm],
         axis,hide,28)
    mid=V((.058,-.041,-.09) if sign>0 else (-.066,.248,-.045))
    pad('Dorsal',mid,(0,1,0),(0,0,1),.045,.032,.008,weave,hand)
    for i in range(4):
        pad('Knuckle',mid+V((sign*.006,.019,(i-1.5)*.014)),(0,1,0),(0,0,1),
            .018,.0066,.006,shell,hand)
    pad('Rescue tab',mid+V((sign*.008,-.021,0)),(0,1,0),(0,0,1),.004,.014,.0016,orange,hand)
    for edge in (-1,1):
        for i in range(9):
            pad('Stitch',mid+V((sign*.006,-.023+i*.005,edge*.024)),(0,1,0),(0,0,1),
                .0016,.00052,.00056,thread,hand)
    # Layered elastic webbing, contrast piping and injection-moulded ribs.
    for j in range(4):
        for k in range(3):
            pad('Chevron',mid+V((sign*.0115,.012+.006*k,(j-1.5)*.014)),
                (0,.25,1),(0,1,-.25),.0048,.0009,.0008,hide,hand)
    for k in range(16):
        p=elbow.lerp(wrist,.861)
        d=(wrist-elbow).normalized()
        u=d.cross(V((0,0,1))).normalized()
        v=d.cross(u)
        radial=cos(k*pi/8)*u+sin(k*pi/8)*v
        pad('Cuff rib',p+radial*.040,d,radial,.010,.00155,.0027,shell,fore)

ops.object.select_all(action='DESELECT')
for obj in parts:
    obj.select_set(True)
bpy.context.view_layer.objects.active=scene.objects['Chassis']
ops.object.join()
mesh=bpy.context.object
mesh.name='SK_Viewmodel'
ops.object.transform_apply(location=True,rotation=True,scale=True)
ops.object.mode_set(mode='EDIT')
ops.mesh.select_all(action='SELECT')
ops.uv.smart_project(island_margin=.001)
ops.object.mode_set(mode='OBJECT')
ops.object.armature_add(enter_editmode=True)
arm=bpy.context.object
arm.name='Armature'
ed=arm.data.edit_bones
ed.remove(ed[0])
for name,(a,b,parent) in bones.items():
    item=ed.new(name)
    item.head,item.tail=a,b
    if parent:
        item.parent=ed[parent]
        item.use_connect=(a-ed[parent].tail).length<.00001 and not name.startswith('R01')
ops.object.mode_set(mode='OBJECT')
pose=arm.pose.bones
mesh.parent=arm
mesh.modifiers.new('Skin','ARMATURE').object=arm
for side in 'LR':
    ik=pose['Forearm_'+side].constraints.new('IK')
    ik.target=arm
    ik.subtarget='Hand_'+side
    ik.chain_count=2
    ik.use_stretch=False
    ik.iterations=120

def curve(f,keys):
    if f<=keys[0][0]:
        return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if f<=b:
            t=(f-a)/(b-a)
            return x+(y-x)*t*t*(3-2*t)
    return keys[-1][1]

def drive(name,transform):
    pb=pose[name]
    rest=arm.data.bones[name].matrix_local
    pb.matrix_basis=rest.inverted()@transform@rest
    pb.keyframe_insert('location',frame=f)
    pb.keyframe_insert('rotation_quaternion',frame=f)

samples={}
for f in range(1,181):
    scene.frame_set(f)
    ads=curve(f,[(1,0),(15,1),(34,1),(46,0)])
    inspect=curve(f,[(48,0),(64,1),(72,1),(91,0)])
    roll=curve(f,[(48,0),(64,-39),(73,-31),(83,8),(92,0)])
    reload=curve(f,[(94,0),(109,1),(153,1),(177,0)])
    grip=curve(f,[(94,0),(111,1),(154,1),(178,0)])
    release=curve(f,[(94,0),(101,1),(111,0),(154,0),(164,1),(178,0)])
    drop=curve(f,[(111,0),(130,1),(135,1),(151,0)])
    pos=V((.094,-.015,-.087))*(1-ads)+V((-.117,.103,.119))*inspect+V((-.204,.121,.137))*reload
    tr=M.Translation(pos)@M.Rotation(radians(-38*reload),4,'Z')@M.Rotation(
        radians(roll-57*reload),4,'Y')@M.Rotation(radians(9*(1-ads)+30*inspect),4,'Z')
    drive('R01',tr)
    pull=V((-.03*drop,.012*drop,-.207*drop))
    # Withdraw straight until clear of the collar.
    pull.x=-.045*max(0,drop-.72)
    pull.y=0
    magazine=pose['Magazine']
    magazine.location=pull
    magazine.keyframe_insert('location',frame=f)
    drive('Hand_R',tr)
    shift=V((-.085*release,-.148*grip,-.158*grip-.05*release))+pull
    drive('Hand_L',tr@M.Translation(shift))
    for digit in ('Index','Middle','Ring','Little'):
        for i in (1,2,3):
            pb=pose[f'{digit}_{i}_L']
            pb.rotation_mode='XYZ'
            pb.rotation_euler.y=0
            pb.rotation_euler.x=radians(12*release)
            pb.keyframe_insert('rotation_euler',frame=f)
    samples[f]=[tr@bones['Hand_R'][0],tr@(bones['Hand_L'][0]+shift),tr@(bones['Magazine'][0]+pull)]

arm.animation_data.action.name='Ready_ADS_Inspect_Reload'
scene.world.color=(.08,.105,.125)
cam=scene.camera
cam.location=(0,-.405,.108)
cam.rotation_euler=(pi/2,0,0)
cam.data.lens=18
cam.data.clip_start=.015
scene.render.resolution_x=800
scene.render.resolution_y=450
scene.render.image_settings.file_format='JPEG'
scene.cycles.samples=5
scene.cycles.max_bounces=2
for lamp in [o for o in scene.objects if o.type=='LIGHT']:
    lamp.data.energy*=.67

def validate(rig,model):
    for v in model.data.vertices:
        if abs(sum(g.weight for g in v.groups)-1)>.0001 or len(v.groups)>4:
            raise ValueError(v.index)
    worst=0
    ikerr=0
    for frame,expected in samples.items():
        scene.frame_set(frame)
        pb=rig.pose.bones
        for name,pt in zip(('Hand_R','Hand_L','Magazine'),expected):
            worst=max(worst,(rig.matrix_world@pb[name].head-pt).length)
        for side in 'RL':
            # FBX does not preserve Blender leaf-bone display lengths.
            # Transform the actual forearm skin endpoint from the bind pose.
            b=pb['Forearm_'+side]
            rest=rig.matrix_world.inverted()@bones['Hand_'+side][0]
            endpoint=b.matrix @ b.bone.matrix_local.inverted() @ rest
            ikerr=max(ikerr,(rig.matrix_world.to_3x3()@(endpoint-pb['Hand_'+side].head)).length)
        if frame==22:
            sight=rig.matrix_world@pb['Sight'].head
            if abs(sight.x)+abs(sight.z-.108)>.0001:
                raise ValueError(sight)
    print('RIG',len(model.data.vertices),len(rig.data.bones),'anchor',worst,'ik',ikerr,flush=True)
    if worst>.0003 or ikerr>.003:
        raise ValueError('Check IK')
    scene.frame_set(1)

validate(arm,mesh)
ops.object.select_all(action='DESELECT')
arm.select_set(True)
mesh.select_set(True)
scene.render.filepath='//preview.jpeg'
ops.wm.save_as_mainfile(filepath=str(out/'Viewmodel.blend'))
ops.export_scene.fbx(filepath=str(out/'SK_Viewmodel.fbx'),use_selection=True,
    object_types={'MESH','ARMATURE'},add_leaf_bones=False,bake_anim_use_all_actions=False,
    bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0, path_mode='STRIP')
import sys
for frame in (1,22,65,130):
    scene.frame_set(frame)
    scene.render.filepath=str(root/'Docs'/f'FPS{frame}.jpeg')
    ops.render.render(write_still=True)
scene.frame_set(1)
cam.location=(.72,.72,-.34)
cam.rotation_euler=(V((0,.04,-.09))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=32
scene.render.filepath=str(root/'Docs'/'FPSReverse.jpeg')
ops.render.render(write_still=True)
ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=30
ops.import_scene.fbx(filepath=str(out/'SK_Viewmodel.fbx'),anim_offset=0)
validate(next(o for o in scene.objects if o.type=='ARMATURE'),next(o for o in scene.objects if o.type=='MESH'))
