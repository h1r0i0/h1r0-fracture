"""Relay A-07. Design coordinates in millimeters, Y positive into wall."""
from pathlib import Path
from math import pi, radians, sin, cos
import random
import bpy
from mathutils import Vector

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Expected a clean Blender background session")
ops = bpy.ops
ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.unit_settings.system = 'METRIC'
root = Path(__file__).resolve().parents[1]
out = root / "Artifacts" / "Relay"
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(71)


def material(name, rgb, metal=0, rough=.5, grain=.2, glow=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    shader = n.get('Principled BSDF').inputs
    shader['Base Color'].default_value = (*rgb, 1)
    shader['Metallic'].default_value = metal
    shader['Roughness'].default_value = rough
    if glow:
        shader["Emission Color"].default_value = (*rgb, 1)
        shader["Emission Strength"].default_value = glow
    if not grain:
        return m
    coord = n.new('ShaderNodeTexCoord')
    def noise(scale):
        t = n.new('ShaderNodeTexNoise')
        link(coord.outputs['Object'], t.inputs['Vector'])
        t.inputs['Scale'].default_value = scale
        t.inputs['Detail'].default_value = 5
        t.inputs['Roughness'].default_value = .72
        return t.outputs[0]
    bump = n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = grain
    bump.inputs['Distance'].default_value = .001 if grain < .4 else .004
    link(noise(650 if grain < .4 else 160), bump.inputs['Height'])
    link(bump.outputs[0], shader['Normal'])
    def ramp(inp, lo, hi, a, b):
        r = n.new('ShaderNodeValToRGB')
        link(inp, r.inputs[0])
        for e, pos, c in zip(r.color_ramp.elements, (a,b), (lo,hi)):
            e.position = pos
            e.color = (*c,1)
        return r.outputs[0]
    wear = noise(58 if grain < .4 else 14)
    link(ramp(wear, tuple(v*.36 for v in rgb), rgb, .29,.55), shader['Base Color'])
    link(ramp(wear, (rough*.62,)*3, (min(.98,rough*1.55),)*3, .3,.68), shader['Roughness'])
    return m


paint = material("Ivory enamel", (.43,.42,.34), .22,.41)
steel = material("Zinc", (.4,.44,.47), .91,.32,.07)
dark = material("Blued steel", (.05,.068,.074), .64,.43)
black = material("Rubber", (.012,.016,.019), .06,.67,.11)
orange = material("Rescue orange", (.86,.132,.014), .18,.37)
ink = material("Transfer", (.82,.82,.72), grain=0)
void = material("Ink", (.006,.009,.011), grain=0)
led = material("Amber", (1,.18,.017),grain=0,glow=5)
cyan = material("Link", (.03,.61,.84),grain=0,glow=3)
wall = material("Shuttered concrete", (.26,.26,.245),0,.81,.68)
asset = bpy.data.collections.new("Relay_A07")
s.collection.children.link(asset)
mount = True


def mm(v):
    return Vector(v)*.001


def finish(o, m, name, bevel=0):
    o.name = name
    o.data.materials.append(m)
    if mount:
        for collection in list(o.users_collection):
            collection.objects.unlink(o)
        asset.objects.link(o)
    if bevel:
        b = o.modifiers.new("Fillet", "BEVEL")
        b.width, b.segments, b.harden_normals = bevel*.001, 3, True
        b.limit_method = 'ANGLE'
        o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return o


def box(x,y,z,w,d,h,m,b=0,name="Plate",ang=0):
    ops.mesh.primitive_cube_add(size=1, location=mm((x,y,z)))
    o = bpy.context.object
    o.scale = mm((w,d,h))
    ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler.y = radians(ang)
    return finish(o,m,name,b)


def drum(x,y,z,r,d,m,b=.45,n=32,axis='y',name="Ring"):
    rot = {'x':(0,pi/2,0),'y':(pi/2,0,0),'z':(0,0,0)}[axis]
    ops.mesh.primitive_cylinder_add(vertices=n, radius=r*.001,depth=d*.001,
                                    location=mm((x,y,z)), rotation=rot)
    return finish(bpy.context.object,m,name,b)


def caption(x,y,z,label,size,m=ink):
    ops.object.text_add(location=mm((x,y,z)), rotation=(pi/2,0,0))
    t = bpy.context.object
    t.data.body = label
    t.data.align_x = 'CENTER'
    t.data.align_y = 'CENTER'
    t.data.size = size*.001
    t.data.space_character = 1.12
    t.data.extrude = .00008
    t.data.resolution_u = 4
    finish(t,m,"Print")


def screw(x,y,z):
    drum(x,y,z,5.8,1.8,dark)
    drum(x,y-1.3,z,4.4,2.5,steel)
    drum(x,y-2.7,z,2,.45,void,.08,6)


def cable(points,r,m):
    c = bpy.data.curves.new("Conduit",'CURVE')
    c.dimensions = '3D'
    c.bevel_depth = r*.001
    c.bevel_resolution = 3
    c.resolution_u = 12
    line = c.splines.new('BEZIER')
    line.bezier_points.add(len(points)-1)
    for p, pt in zip(line.bezier_points,points):
        p.co = mm(pt)
        p.handle_left_type = p.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new('Cable',c)
    s.collection.objects.link(obj)
    finish(obj,m,"Conduit")


# Cast enclosure, flange, captive fittings, EPDM seal and service lid.
for z in (-199,199):
    box(0,-7,z,310,14,45,dark,4)
    for x in (-134,134):
        drum(x,-17,z,11,6,steel)
        drum(x,-23,z,8,9,dark,1,6)
box(0,-65,0,343,106,408,paint,13,"Cast enclosure")
box(0,-118,0,338,13,402,black,6)
box(0,-132,0,350,22,416,paint,9,"Door")
box(0,-145,0,306,6,370,dark,3)
for x in (-162,162):
    for z in (-184,0,184):
        screw(x,-143.5,z)
for x in (-175,175):
    for z in (-116,116):
        box(x,-116,z,13,36,51,dark,4)
        drum(x,-122,z,8,62,steel,1,24,'z')
        for k in (-19,19):
            drum(x,-122,z+k,9,17,dark,1,24,'z')
# Header and stencil.
box(0,-149,148,299,3,62,orange,1)
caption(-58,-151,155,"RELAY",40,void)
caption(-60,-151,129,"DISTRICT   /   NETWORK",9,void)
box(84,-151,148,111,2,48,void,1)
caption(84,-152.5,148,"A-07",43)
# Instrument window, illuminated fault legend and signal meter.
box(0,-151,61,270,9,78,black,4)
box(0,-156,61,259,3,67,void,1)
caption(-59,-158,69,"NO LINK",27,led)
caption(-64,-158,42,"SYNC    /    RETRY   03",8,ink)
for j in range(14):
    box(26+j*6.7,-158,52,4.4,.8,18+j*1.25,cyan if j < 3 else dark)
caption(68,-158,81,"RX     -  96  dB",9)
for x in (-141,141):
    for z in (104,-169):
        screw(x,-148.5,z)
# Louver stack and switch assembly.
for i in range(9):
    z = -6-i*10.5
    box(-75,-149,z,103,3,7,void,1)
    box(-75,-154,z+2,104,12,3,dark,1,name="Louver").rotation_euler.x = radians(19)
drum(64,-154,-51,57,10,black,2)
drum(64,-161,-51,48,7,steel,1.2)
drum(64,-166,-51,42,7,dark,2)
for j in range(-5,6):
    a = j*pi/12
    box(64+35*sin(a),-170,-51+35*cos(a),2,1,6,ink,.15,ang=j*15)
drum(64,-178,-51,27,24,black,2)
box(64,-197,-51,23,27,69,orange,5,"Selector",-36)
box(54,-211,-37,3,1,15,ink,.25,ang=-36)
caption(64,-149,12,"POWER   /   RESET",10)
for side in (-1,1):
    x = 64+side*62
    cable([(x,-149,-12),(x,-197,-12),(x,-215,-32),(x,-215,-76),
           (x,-197,-94),(x,-149,-94)],4,steel)
    for z in (-12,-94):
        drum(x,-153,z,7,10,dark,.5,6)
# Serialized data plate.
box(0,-150,-140,246,4,43,paint,1)
caption(-62,-152.5,-133,"H1R0  /  RS-74",13,void)
caption(-61,-152.5,-149,"FIELD NODE     24 V DC",7,void)
for i in range(42):
    box(8+i*2.5,-152.25,-135,rng.uniform(.45,2),.35,19,void)
caption(60,-152.5,-151,"A07-0926-441",6,void)
# Plug assemblies and hanging leads.
for i,x in enumerate((-106,-46,82)):
    for z,r,d,m,n in [(-211,22,16,dark,6),(-224,17,14,steel,12),
                      (-237,20,17,dark,8),(-255,13,21,black,24)]:
        drum(x,-67,z,r,d,m,1,n,'z')
    for z in range(-247,-266,-5):
        drum(x,-67,z,14,2,steel if i==2 else dark,.4,24,'z')
    cable([(x,-67,-260),(x,-67,-315),(x+25,-48,-397),(x+28,-18,-600)],
          10,orange if i==2 else black)
# Studio wall excluded from the prop.
mount = False
for i in range(-2,3):
    box(i*605+276,63,0,602,125,2000,wall,3,"Backdrop")
    for z in (-255,255):
        drum(i*605+276,.3,z,10,2,dark,.5)
        drum(i*605+276,-1,z,8,2,wall,.5)
s.world = bpy.data.worlds.new("Ambient")
s.world.color = (.095,.113,.14)
for pos,power,color,width in [((-.65,-.6,.62),19,(1,.79,.61),.55),
                               ((.7,-.33,.23),13,(.52,.77,1),.44),
                               ((.12,-.78,-.2),4,(.73,.83,1),.65)]:
    ops.object.light_add(type='AREA', location=pos)
    light = bpy.context.object
    light.rotation_euler = (-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.color,light.data.size,light.data.energy = color,width,power
ops.object.camera_add(location=(.40,-1.26,.20))
s.camera = cam = bpy.context.object
cam.rotation_euler = (Vector((0,-.09,-.035))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 57
s.render.engine = 'CYCLES'
s.cycles.samples = 7
s.cycles.max_bounces = 3
s.cycles.use_denoising = True
s.render.resolution_x,s.render.resolution_y = 1080,1080
s.render.resolution_percentage = 100
s.render.image_settings.file_format = 'JPEG'
s.render.image_settings.quality = 93
s.render.filepath = str(root/"Docs"/"Relay.jpeg")
s.render.use_file_extension = False
ops.wm.save_as_mainfile(filepath=str(out/"Relay.blend"))
ops.render.render(write_still=True)
