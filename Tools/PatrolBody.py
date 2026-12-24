"""Generate the patrol uniform, bind an M4 and verify the skeletal export."""
from pathlib import Path
from math import sin, cos, pi, radians
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Fresh background Blender required")
root = Path(__file__).resolve().parents[1]
out = root/'Artifacts'/'Patrol'
out.mkdir(exist_ok=True, parents=True)
ops = bpy.ops
ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.fps = 30
s.frame_end = 61
s.unit_settings.system = 'METRIC'
source = root/'Artifacts'/'Helmet'/'Helmet.blend'
if not source.is_file():
    source = root.parent.parent/'Artifacts'/'Helmet'/'Helmet.blend'
with bpy.data.libraries.load(str(source), link=False) as (_, dest):
    dest.collections = ['Helmet_M4']
s.collection.children.link(dest.collections[0])
parts = {}
for o in dest.collections[0].objects:
    o.location.z += 1.69
    parts[o] = 'head'


def cloth(name, color, rough=.68, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    bs = nodes.get('Principled BSDF').inputs
    bs['Roughness'].default_value = rough
    bs['Metallic'].default_value = metal
    coord = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    def grain(scale):
        t = nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = scale
        t.inputs["Detail"].default_value = 4
        link(coord,t.inputs["Vector"])
        return t.outputs[0]
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .0007
    bump.inputs['Strength'].default_value = .32
    link(grain(740),bump.inputs['Height'])
    link(bump.outputs[0],bs['Normal'])
    ramp = nodes.new("ShaderNodeValToRGB")
    link(grain(28),ramp.inputs[0])
    for e, factor, pos in zip(ramp.color_ramp.elements,(.38,1.1),(.34,.68)):
        e.color = (*(v*factor for v in color),1)
        e.position = pos
    link(ramp.outputs[0],bs['Base Color'])
    return m


shell = cloth("Ripstop", (.12,.145,.144))
vest = cloth("Cordura", (.19,.184,.124))
web = cloth("Webbing", (.077,.084,.061))
black = cloth("Rubber", (.021,.024,.027),.55)
steel = cloth("Buckle",(.105,.12,.125),.34,.78)
signal = cloth("Mark",(.87,.144,.015))
grey = cloth("Patch",(.54,.53,.42))
floor = cloth("Studio",(.23,.24,.25))
bones = {}


def mm(v):
    return Vector(v)*.001


def bone(name,parent,a,b):
    bones[name]=(parent,mm(a),mm(b))
    return name


def finish(o,name,mat,bind):
    o.name = name
    o.data.materials.append(mat)
    parts[o] = bind
    return o


def panel(name,bind,m,pos,dims,r=5,tilt=0):
    ops.mesh.primitive_cube_add(size=1,location=mm(pos))
    o = bpy.context.object
    o.scale = mm(dims)
    ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler.y = radians(tilt)
    b = o.modifiers.new("Welt","BEVEL")
    b.width, b.segments = r*.001, 3
    b.harden_normals = True
    o.modifiers.new("Normals","WEIGHTED_NORMAL")
    return finish(o,name,m,bind)


def loft(name,bind,m,rings,fold=0,expo=1,n=32):
    points,faces = [],[]
    for j,(z,x,y,a,b) in enumerate(rings):
        for i in range(n):
            t = 2*pi*i/n
            def signed(v):
                return (-1 if v<0 else 1)*abs(v)**expo
            wave = fold*sin(4*t+.6*j)*sin(j*pi/(len(rings)-1))
            points.append(mm((x+(a+wave)*signed(sin(t)),y-(b+wave)*signed(cos(t)),
                              z+fold*1.3*sin(2*t+j)*sin(j*pi/(len(rings)-1)))))
            if j:
                k,l=(j-1)*n+i,(j-1)*n+(i+1)%n
                faces.append((k,l,l+n,k+n))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],faces)
    for p in mesh.polygons[:-2]:
        p.use_smooth=True
    o = bpy.data.objects.new(name,mesh)
    s.collection.objects.link(o)
    return finish(o,name,m,bind)


bone('root',None,(0,0,0),(0,0,100))
hips=bone('pelvis','root',(0,0,920),(0,0,1040))
spine=bone('spine',hips,(0,0,1040),(0,0,1220))
chest=bone('chest',spine,(0,0,1220),(0,0,1480))
bone('neck',chest,(0,0,1480),(0,0,1590))
bone('head','neck',(0,0,1590),(0,0,1770))
loft("Jacket",spine,shell,[(875,0,5,114,72),(930,0,5,157,102),
 (1030,0,0,157,104),(1060,0,0,152,96),(1095,0,0,163,109),
 (1120,0,0,146,93),(1210,0,0,166,107),(1320,0,0,194,119),
 (1410,0,0,201,105),(1465,0,0,173,80),(1500,0,0,82,72)],6)
loft("Collar",chest,shell,[(1435,0,8,127,101),(1490,0,8,92,83),
 (1528,0,8,85,77),(1543,0,8,88,75)],3)
loft("Belt",hips,black,[(984,0,0,173,116),(1040,0,0,173,115)],0,.82)
panel("Clasp",hips,steel,(0,-120,1012),(82,16,50))
panel("Clasp face",hips,black,(0,-130,1012),(53,6,33))
loft("Carrier",chest,web,[(1110,0,0,173,121),(1160,0,0,180,132),
 (1340,0,0,190,137),(1410,0,0,151,123)],1,.73)
panel("Plate",chest,vest,(0,-119,1272),(304,69,304),30)
panel("Backpack",chest,web,(0,157,1250),(298,161,395),48)
panel("Flap",chest,vest,(0,231,1330),(266,52,162),23)
panel("Lower pocket",chest,vest,(0,226,1140),(258,61,138),19)
for k in range(4):
    panel("Seam",chest,web,(0,259,1282+k*29),(226,6,13),2)
for k in range(5):
    panel("Loop",chest,web,(0,-155,1238+k*24),(264,6,16),2)
panel("Callsign",chest,black,(0,-157,1380),(142,9,47))
ops.object.text_add(location=(0,-.163,1.38),rotation=(pi/2,0,0))
txt=bpy.context.object
txt.data.body='A / 07'
txt.data.size=.04
txt.data.align_x=txt.data.align_y='CENTER'
finish(txt,"Stencil",grey,chest)
for x in (-94,0,94):
    panel("Utility",chest,vest,(x,-177,1174),(88,78,157),12)
    panel("Fold",chest,web,(x,-218,1216),(85,11,54))
    panel("Pull",chest,black,(x,-225,1188),(19,6,46),2)
    panel("Tab",chest,steel,(x,-230,1182),(26,7,14),2)
for side in (-1,1):
    suffix = '.L' if side>0 else '.R'
    def q(x,y,z):
        return (side*x,y,z)
    def limb(name,bind,m,rows,f=0,exp=1):
        return loft(name+suffix,bind,m,[(z,x*side,y,a,b) for z,x,y,a,b in rows],f,exp)
    def pad(name,bind,m,pos,dims,r=5,angle=0):
        return panel(name+suffix,bind,m,q(*pos),dims,r,angle*side)
    thigh=bone('thigh'+suffix,hips,q(90,0,938),q(136,-15,514))
    shin=bone('shin'+suffix,thigh,q(136,-15,514),q(166,0,104))
    foot=bone('foot'+suffix,shin,q(166,0,104),q(166,-164,39))
    collar=bone('clavicle'+suffix,chest,q(42,0,1450),q(194,0,1415))
    upper=bone('upperarm'+suffix,collar,q(194,0,1415),q(280,4,1110))
    fore=bone('forearm'+suffix,upper,q(280,4,1110),q(310,-75,856))
    hand=bone('hand'+suffix,fore,q(310,-75,856),q(307,-105,765))
    pad("Harness",chest,vest,(112,0,1440),(67,249,83),28)
    pad("Harness pad",chest,web,(112,-121,1408),(67,40,123),13)
    pad("Harness lock",chest,steel,(112,-147,1435),(57,15,29))
    pad("Carry strap",chest,black,(91,260,1233),(25,10,316))
    pad("Reflector",chest,signal,(91,267,1347),(23,4,48))
    pad("Belt pouch",hips,web,(153,-59,1003),(80,73,114),11)
    pad("Belt flap",hips,vest,(157,-91,1032),(82,18,43))
    limb("Trouser",thigh,shell,[(465,140,-10,65,67),(493,137,-13,74,75),
      (535,132,-14,81,83),(566,130,-8,73,81),(587,126,-7,88,95),
      (618,122,-7,82,89),(695,116,-5,96,96),(794,104,0,98,105),
      (886,94,0,90,108),(922,89,0,85,101),(966,82,0,78,92)],7)
    limb("Calf",shin,shell,[(151,165,0,65,63),(189,163,0,77,74),
      (211,161,3,63,69),(231,160,5,77,81),(266,158,8,65,71),
      (346,152,13,77,83),(405,145,8,73,74),(435,142,6,81,76),
      (463,140,2,68,69),(491,136,-9,76,74),(523,132,-12,62,60)],6)
    pad("Cargo",thigh,web,(206,0,720),(63,149,176),18,-6)
    pad("Pocket flap",thigh,vest,(235,0,770),(21,147,60),8,-6)
    pad("Pocket strap",thigh,black,(242,-21,731),(12,23,91),4,-6)
    for z in (462,557):
        limb("Knee band",shin,web,[(z-12,136,-9,83,84),(z+12,136,-9,83,84)])
    for i in range(3):
        pad("Strap keeper",hips,steel,(59+i*23,-112+i*7,1010),(9,14,43),2)
    pad("Knee guard",shin,black,(136,-88,510),(131,55,164),26)
    pad("Knee plate",shin,vest,(136,-114,510),(107,30,126),14)
    for z in (482,510,538):
        pad("Rib",shin,web,(136,-129,z),(78,8,10),3)
    limb("Boot",foot,black,[(22,166,-65,66,141),(67,166,-65,65,140),
      (94,166,-26,61,105),(131,166,0,61,72),(194,166,0,65,70)],0,.72)
    limb("Tread",foot,web,[(0,166,-65,66,144),(30,166,-65,69,146),
      (39,166,-65,67,144)],0,.66)
    for k in range(6):
        pad("Lace",foot,web,(166,-112+min(k,3)*13,100+k*13),(68,13,6),2)
    limb("Sleeve",upper,shell,[(1060,285,1,59,63),(1104,281,4,72,75),
      (1140,273,4,62,61),(1160,271,6,75,73),(1202,261,4,71,69),
      (1300,237,0,79,82),(1380,218,0,85,89),(1430,204,0,78,78),
      (1464,193,0,52,55),(1472,192,0,32,41)],5)
    pad("Insignia",upper,web,(305,1,1326),(19,104,125),9,-13)
    pad("ID",upper,signal,(317,1,1339),(5,86,18),2,-13)
    limb("Forearm",fore,shell,[(845,311,-75,43,45),(875,308,-61,55,56),
      (895,306,-55,48,50),(930,303,-49,61,62),(1010,296,-29,65,71),
      (1056,287,-11,69,66),(1097,281,1,54,56),(1118,276,2,48,49)],4)
    limb("Cuff",fore,web,[(833,311,-78,47,51),(872,308,-66,52,55)])
    limb("Glove",hand,black,[(737,305,-105,24,38),(759,310,-102,34,54),
      (798,314,-91,37,54),(857,311,-72,32,41)],0,.8)
    pad("Knuckles",hand,web,(345,-101,770),(16,85,39),7)
    for j in range(4):
        start=q(312,-142+j*24,761)
        end=q(290,-149+j*24,681+abs(j-1)*11)
        digit=bone('digit'+str(j)+suffix,hand,start,end)
        limb("Finger",digit,black,[(end[2],289,end[1],8,8),
             (end[2]+14,293,end[1],13,11),(724,311,start[1],14,12),
             (764,313,start[1],13,11)])
    thumb=bone('thumb'+suffix,hand,q(305,-117,809),q(277,-153,756))
    limb("Thumb",thumb,black,[(742,274,-154,11,13),(771,283,-149,17,17),
         (800,299,-130,20,22),(817,305,-119,15,15)])

# Evaluate all authored modifiers, then bind vertices in world space.
ops.object.select_all(action='DESELECT')
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active=next(iter(parts))
lookup = {o.name:v for o,v in parts.items()}
ops.object.convert(target='MESH')
# Conversion may replace curve object references. Use names to map them.

parts={o:lookup[o.name] for o in bpy.context.selected_objects}
ops.object.transform_apply(location=True, rotation=True, scale=True)
for o,key in parts.items():
    g=o.vertex_groups.new(name=key)
    if o.name in ('Headform','Jacket'):
        lower,upper,low,high = (('neck','head',1.536,1.567) if key=='head'
                                else ('spine','chest',1.14,1.27))
        a=o.vertex_groups.get(lower) or o.vertex_groups.new(name=lower)
        b=o.vertex_groups.get(upper) or o.vertex_groups.new(name=upper)
        for v in o.data.vertices:
            t=max(0,min(1,(v.co.z-low)/(high-low)))
            a.add([v.index],1-t,'REPLACE')
            b.add([v.index],t,'REPLACE')
    else:
        g.add(list(range(len(o.data.vertices))),1,'REPLACE')
ops.object.join()
body=bpy.context.object
body.name='SK_Patrol'
assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in body.data.vertices)
ops.object.armature_add(enter_editmode=True)
rig=bpy.context.object
rig.name='Armature'
eb=rig.data.edit_bones
eb.remove(eb[0])
for name,(parent,h,t) in bones.items():
    b=eb.new(name)
    b.head,b.tail=h,t
    if parent:
        b.parent=eb[parent]
ops.object.mode_set(mode='OBJECT')
body.parent=rig
mod=body.modifiers.new("Skin","ARMATURE")
mod.object=rig
for frame,yaw in [(1,0),(16,-32),(46,32),(61,0)]:
    head=rig.pose.bones['head']
    head.rotation_mode='XYZ'
    head.rotation_euler.y=radians(yaw)
    head.keyframe_insert('rotation_euler',frame=frame)
indices={}
for v in body.data.vertices:
    key=body.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name
    indices.setdefault(key,set()).add(v.index)
faces={key:[p.vertices[:] for p in body.data.polygons if all(i in indices[key] for i in p.vertices)]
       for key in ('head','chest','hand.L','hand.R','thigh.L','thigh.R')}
for frame in (1,8,16,30,46,54,61):
    s.frame_set(frame)
    pts=[v.co.copy() for v in body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    trees={k:BVHTree.FromPolygons(pts,f) for k,f in faces.items()}
    pairs=[('head','chest'),('hand.L','thigh.L'),('hand.R','thigh.R'),('thigh.L','thigh.R')]
    hits=[(a,b,len(trees[a].overlap(trees[b]))) for a,b in pairs]
    print('FIT',frame,hits,flush=True)
    assert not any(count for _,_,count in hits)
    for suffix in ('.L','.R'):
        assert abs(min(pts[i].z for i in indices['foot'+suffix]))<.0001
    assert 1.8<max(v.z for v in pts)<1.83
s.frame_set(1)
body.select_set(True)
rig.select_set(True)
ops.export_scene.fbx(filepath=str(out/'SK_Patrol.fbx'),use_selection=True,
                     object_types={'MESH','ARMATURE'},add_leaf_bones=False,
                     bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False)
s.world=bpy.data.worlds.new('Ambient')
s.world.color=(.22,.24,.26)
ops.mesh.primitive_plane_add(size=200)
bpy.context.object.data.materials.append(floor)
for pos,power,color,width in [((-2,-2,3),160,(1,.81,.63),1.4),
                               ((1,1,2.3),220,(.55,.79,1),1),
                               ((1,-2,2),78,(.89,.9,1),1.1)]:
    ops.object.light_add(type='AREA',location=pos)
    lamp=bpy.context.object
    lamp.rotation_euler=(Vector((0,0,1))-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.color,lamp.data.energy,lamp.data.size=color,power,width
ops.object.camera_add()
s.camera=cam=bpy.context.object
cam.data.lens=65
s.render.engine='CYCLES'
s.cycles.samples=5
s.cycles.max_bounces=2
s.cycles.use_denoising=True
s.render.resolution_x,s.render.resolution_y=620,960
s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=92
s.render.use_file_extension=False
for name,pos in [('Front',(1.06,-3.65,1.25)),('Back',(-2.2,3.08,1.29))]:
    cam.location=pos
    cam.rotation_euler=(Vector((0,0,.91))-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(root/'Docs'/('Patrol'+name+'.jpeg'))
    if name=='Front':
        ops.wm.save_as_mainfile(filepath=str(out/'Patrol.blend'))
    ops.render.render(write_still=True)
ops.wm.read_factory_settings(use_empty=True)
ops.import_scene.fbx(filepath=str(out/'SK_Patrol.fbx'),anim_offset=0)
sk,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert set(bones)==set(sk.data.bones.keys())
for name,(parent,_,_) in bones.items():
    b=sk.data.bones[name]
    assert (b.parent.name if b.parent else None)==parent
for f,angle in ((1,0),(16,32),(46,32),(61,0)):
    bpy.context.scene.frame_set(f)
    turn=sk.pose.bones['head'].matrix_basis.to_quaternion().angle
    print('Turn',f,turn)
    assert abs(turn-radians(angle))<.002
assert all(abs(sum(g.weight for g in v.groups)-1)<.0001 for v in mesh.data.vertices)
print('PASS',len(sk.data.bones),len(mesh.data.vertices),mesh.dimensions)
