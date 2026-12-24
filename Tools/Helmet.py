"""M-4 helmet. Design coordinates in millimeters, Y positive into wall."""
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
out = root / "Artifacts" / "Helmet"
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


paint = material("Olive composite", (.174,.178,.121), .22,.41)
steel = material("Zinc", (.4,.44,.47), .91,.32,.07)
dark = material("Blued steel", (.05,.068,.074), .64,.43)
black = material("Rubber", (.012,.016,.019), .06,.67,.11)
orange = material("Rescue orange", (.86,.132,.014), .18,.37)
ink = material("Transfer", (.82,.82,.72), grain=0)
void = material("Ink", (.006,.009,.011), grain=0)
led = material("Amber", (1,.18,.017),grain=0,glow=5)
cyan = material("Link", (.03,.61,.84),grain=0,glow=3)
wall = material("Shuttered concrete", (.26,.26,.245),0,.81,.68)
asset = bpy.data.collections.new("Helmet_M4")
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


from math import atan2

liner = material("Matte charcoal", (.037,.043,.047), .02,.72,.28)
web = material("Olive webbing", (.101,.116,.087), .01,.79,.29)
glass = material("Polarized shield", (.022,.057,.072),.65,.135,0)
glass.node_tree.nodes.get("Principled BSDF").inputs["Coat Weight"].default_value = .6
trim = material("Edge polymer", (.017,.022,.02),.02,.58,.12)


def mesh(name, points, faces, m, thick=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points,[],faces)
    obj = bpy.data.objects.new(name,data)
    s.collection.objects.link(obj)
    finish(obj,m,name)
    for p in data.polygons:
        p.use_smooth = True
    if thick:
        obj.modifiers.new("Laminate",'SOLIDIFY').thickness = thick*.001
        bevel = obj.modifiers.new("Binding",'BEVEL')
        bevel.width, bevel.segments = thick*.0003, 3
    return obj


def bust():
    # Contoured headform with an asymmetric jaw and tapered neck.
    rings = [(-255,63,62,18),(-222,62,61,17),(-170,53,52,16),(-133,48,49,12),
             (-130,43,74,-17),(-120,53,80,-18),(-91,65,85,-9),
             (-63,71,93,-3),(-34,78,99,0),(0,79,97,0),
             (39,77,96,4),(75,59,73,6),(92,27,34,8),(95,2,3,9)]
    points,faces = [],[]
    for j,(z,w,d,cy) in enumerate(rings):
        for i in range(64):
            t = i*pi/32
            points.append(mm((w*sin(t),cy-d*cos(t),z)))
            if j:
                k,l = (j-1)*64+i, (j-1)*64+(i+1)%64
                faces.append((k,l,l+64,k+64))
    faces.extend([tuple(reversed(range(64))),tuple(range(len(points)-64,len(points)))])
    head = mesh("Headform",points,faces,liner)
    head.modifiers.new("Sculpt",'SUBSURF').levels = 2


bust()
# Helmet rim lifts over the ear cups and dips at the nape.
def shell(t, k):
    end = 1.56-.30*sin(t)**4-.20*cos(t)
    a = k*end
    return (104*sin(t)*sin(a), 2-133*cos(t)*sin(a)-8*k**8*max(cos(t),0)**5,
            3+117*cos(a))


vertices = [mm((0,2,120))]
faces = []
for j in range(1,25):
    for i in range(96):
        vertices.append(mm(shell(i*pi/48,j/24)))
        k,l = 1+(j-1)*96+i,1+(j-1)*96+(i+1)%96
        faces.append((0,k,l) if j==1 else (k-96,k,l,l-96))
mesh("M4 shell",vertices,faces,paint,7)
cable([shell(i*pi/24,1) for i in range(49)],4,trim)
for side in (-1,1):
    cable([shell(side*(.54+.07*j),.69) for j in range(30)],2.3,web)
    for j in range(8):
        x,y,z = shell(side*(1.05+j*.13),.61)
        box(x+side*1,y,z,3,4,6,web,1)

# Smoked curved visor with reinforced top bar and nasal cutout.
def shield(t,v):
    notch = 24*max(0,1-abs(t)*3.1)**2
    return (97*sin(t),-127*cos(t)-1+v*7,
            25-8*abs(t)+v*(-76+notch+19*t*t))


pts,faces = [],[]
for j in range(6):
    for i in range(65):
        pts.append(mm(shield((i-32)*.04,j/5)))
        if i*j:
            k = j*65+i
            faces.append((k-66,k-1,k,k-65))
mesh("Shield",pts,faces,glass,2)
for v,r in [(0,5),(1,2.4)]:
    cable([shield((i-16)*.08,v) for i in range(33)],r,trim)
for side in (-1,1):
    cable([shield(side*1.28,v) for v in (0,.5,1)],4,trim)
    # Flat chin webbing with overlapping clasp.
    band = [(side*73,-50,4),(side*75,-48,-43),(side*68,-50,-89),
            (side*47,-53,-124),(side*28,-54,-135),(0,-54,-138)]
    strip = [mm((x,y+dy,z)) for x,y,z in band for dy in (-9,9)]
    mesh("Webbing",strip,[(i,i+1,i+3,i+2) for i in range(0,10,2)],web,3)
    box(side*75,-54,-69,10,25,23,trim,2,ang=-side*21)
    box(side*80,-54,-69,3,16,9,steel,1,ang=-side*21)
    cable([(side*82,53,6),(side*75,47,-27),(side*67,-12,-66),
           (side*62,-48,-92)],5,web)
    # Shaped rail, pivot and flexible lead.
    box(side*99,1,40,13,105,24,dark,4)
    for z in (31,49):
        box(side*106,1,z,5,99,4,trim,1)
    for j in range(9):
        box(side*106,-33+j*8,40,3,4,9,void,1)
    for y in (-44,46):
        drum(side*109,y,40,5,3,steel,.4,24,'x')
        drum(side*111,y,40,2,1,void,.2,6,'x')
    drum(side*101,-40,3,15,10,dark,1,32,'x')
    drum(side*108,-40,3,9,5,steel,.7,32,'x')
    drum(side*111,-40,3,6,3,black,.4,8,'x')
    cable([(side*77,71,27),(side*111,66,0),(side*114,48,-6),
           (side*109,28,-19)],2.6,trim)
    box(side*86,5,-38,24,76,99,black,11)
    box(side*103,5,-38,22,70,91,paint,10)
    box(side*115,5,-38,6,52,65,web,3)
    box(side*119,5,-38,4,44,35,dark,1.5)
    for j in range(5):
        box(side*121,5,-48+j*5,1.5,26,2,black,.6)
    cable([(side*119,-23,-36),(side*118,-21,12),(side*116,1,30),
           (side*118,28,12),(side*119,33,-36)],2.5,steel)
    box(side*113,3,23,15,28,24,black,4)
    for y in (-23,33):
        drum(side*117,y,-36,7,8,trim,.5,24,'x')
        drum(side*122,y,-36,3,3,steel,.4,16,'x')
    box(side*118,6,-63,2,24,4,orange,.55)
    # Printed unit tab above the rail.
    tag = box(side*88,0,65,5,67,19,trim,2,ang=-side*28)
    caption(side*92,0,67,"A / 07",14)
    t=bpy.context.object
    t.rotation_euler = (radians(62),0,side*pi/2)
# Forehead bracket and paired fasteners.
box(0,-123,56,58,12,47,dark,5).rotation_euler.x = radians(-22)
box(0,-132,55,31,12,29,black,3).rotation_euler.x = radians(-22)
box(0,-139,56,20,5,11,steel,1).rotation_euler.x = radians(-22)
for x in (-22,22):
    screw(x,-131,47)
# Bendable radio microphone.
drum(119,-9,-62,10,9,dark,1,24,'x')
cable([(123,-9,-62),(122,-53,-76),(102,-105,-85),(64,-132,-86),(29,-133,-88)],3,trim)
box(25,-133,-88,33,19,21,liner,8)
for j in range(4):
    box(16+5*j,-142,-88,2,1,10,black,.3)
mount=False
box(0,365,0,2500,15,2300,wall,2,"Backdrop")
drum(0,16,-226,90,19,dark,3,64,'z',"Base")

s.world = bpy.data.worlds.new("Ambient")
s.world.color = (.32,.34,.36)
for pos,power,color,width in [((-.65,-.6,.62),19,(1,.79,.61),.55),
                               ((.7,-.33,.23),13,(.52,.77,1),.44),
                               ((.12,-.78,-.2),4,(.73,.83,1),.65)]:
    ops.object.light_add(type='AREA', location=pos)
    light = bpy.context.object
    light.rotation_euler = (-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.color,light.data.size,light.data.energy = color,width,power
ops.object.camera_add(location=(.56,-.71,.12))
s.camera = cam = bpy.context.object
cam.rotation_euler = (Vector((0,-.01,-.052))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 72
s.render.engine = 'CYCLES'
s.cycles.samples = 6
s.cycles.max_bounces = 3
s.cycles.use_denoising = True
s.render.resolution_x,s.render.resolution_y = 1080,1080
s.render.resolution_percentage = 100
s.render.image_settings.file_format = 'JPEG'
s.render.image_settings.quality = 93
s.render.filepath = str(root/"Docs"/"Helmet.jpeg")
s.render.use_file_extension = False
ops.wm.save_as_mainfile(filepath=str(out/"Helmet.blend"))
ops.render.render(write_still=True)
