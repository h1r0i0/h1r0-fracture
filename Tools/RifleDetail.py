"""Non-destructive R-01 finish study. Coordinates below are in millimetres."""
from pathlib import Path
from math import radians, cos, sin, tau
import bpy
from mathutils import Vector, Matrix

ops = bpy.ops
root = Path(__file__).resolve().parents[1]
out = root/"Artifacts/Rifle"
out.mkdir(exist_ok=True, parents=True)
source = out/"R01.blend"
if not source.exists():
    source = root.parents[1]/"Artifacts/Rifle/R01.blend"
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Use a fresh background process")
ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
body = bpy.data.objects["R01"]
mag = bpy.data.objects["Magazine"]
materials = bpy.data.materials
for name, color, metallic, rough in [
    ("Titanium", (.31,.33,.34), .89,.27),
    ("Graphite", (.038,.049,.055), .69,.31),
    ("Ink", (.004,.006,.009), .12,.56),
    ("Copper", (.49,.245,.096), .82,.28),
    ("Print", (.71,.75,.69), .3,.45),
    ("Light", (1,.115,.004), .1,.24)]:
    m = materials.new(name)
    m.use_nodes = True
    inputs = m.node_tree.nodes["Principled BSDF"].inputs
    inputs["Base Color"].default_value = (*color,1)
    inputs["Metallic"].default_value = metallic
    inputs["Roughness"].default_value = rough
    if name == "Light":
        inputs["Emission Color"].default_value = (*color,1)
        inputs["Emission Strength"].default_value = 3

for key in ("Shell","Inset","Graphite","Ceramic","Alloy"):
    tree = materials[key].node_tree
    p = tree.nodes["Principled BSDF"]
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1750
    noise.inputs["Detail"].default_value = 2
    coords = tree.nodes.new("ShaderNodeTexCoord")
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .24
    bump.inputs["Distance"].default_value = .000062
    tree.links.new(coords.outputs["Object"],noise.inputs["Vector"])
    tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"],p.inputs["Normal"])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.19,.19,.19,1)
    ramp.color_ramp.elements[1].color = (.64,.64,.64,1)
    tree.links.new(noise.outputs["Fac"],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],p.inputs["Roughness"])

parts = {body:[], mag:[]}


def add(o, pos, mat, parent):
    o.parent = parent
    o.location = Vector(pos)*.001
    o.data.materials.append(materials[mat])
    parts[parent].append(o)
    return o


def piece(mat,x,y,z,w,d,h,angle=0,n=0,parent=body,axis='X'):
    if n:
        ops.mesh.primitive_cylinder_add(vertices=n,radius=.5,depth=1)
        size = (d,h,w) if axis=='X' else (w,h,d)
    else:
        ops.mesh.primitive_cube_add(size=1)
        size = (w,d,h)
    o = add(bpy.context.object,(x,y,z),mat,parent)
    o.data.transform(Matrix.Diagonal((*[a*.001 for a in size],1)))
    if n:
        o.rotation_euler['XYZ'.index('Y' if axis=='X' else 'X')] = radians(90)
    else:
        o.rotation_euler.x = radians(angle)
    mod = o.modifiers.new("Soft edge","BEVEL")
    mod.width = min(.00085,min(size)*.0002)
    mod.segments = 2
    mod.harden_normals = True
    ops.object.modifier_apply(modifier=mod.name)
    return o


def stamp(text,x,y,z,size,mat="Print",parent=body,rear=False):
    ops.object.text_add()
    t = bpy.context.object
    t.data.body = text
    t.data.align_x = 'CENTER'
    t.data.align_y = 'CENTER'
    t.data.size = size*.001
    t.data.extrude = .00004
    t.data.resolution_u = 3
    ops.object.convert(target="MESH")
    add(bpy.context.object,(x,y,z),mat,parent).rotation_euler = (
        radians(90),0,0 if rear else radians(90 if x>0 else -90))


def screw(s,x,y,z,r=1,parent=body):
    for offset,depth,dia,material,count in [
        (.2,.7,7.7,"Ink",24),(.66,.52,5.6,"Titanium",24),(.96,.16,3.1,"Ink",6)]:
        piece(material,s*(x+offset*r),y,z,depth*r,dia*r,dia*r,n=count,parent=parent)


for s in (-1,1):
    # Receiver relief, serial plaque and inset ribs.
    for y in (-55,87):
        for z in (-6,24):
            screw(s,42.45,y,z)
    piece("Graphite",s*43,16,9,1.4,65,34)
    piece("Ink",s*43.72,16,12,.54,59,18)
    stamp("R - 0 1   //   S I G N A L",s*44.04,16,12,5.2)
    stamp("FR   0178     /     C-9",s*43.82,16,-3,3.35,"Titanium")
    for k in range(5):
        piece("Inset",s*42.88,55+k*5,10,1.5,3.1,27,-18)
    stamp("01",s*44.1,-35,10,13,"Ink")
    for k in range(9):
        piece("Ink",s*44.1,-43+k*2,1,.33,1 if k%3 else .4,2.8)
    piece("Graphite",s*36.4,28,44,1.7,173,12)
    for k in range(16):
        piece("Alloy",s*37.4,-49+k*3.8,44,1.1,1.7,9,-15)
    piece("Ink",s*37.4,62,44,1,93,7)
    piece("Titanium",s*38.1,49,44,1,58,3.7)
    piece("Copper",s*38.7,23,44,.7,5,3.8)
    for y in (-81,0,65,145):
        screw(s,36,y,-25)
    piece("Inset",s*36,125,4,2,47,51)
    piece("Graphite",s*37,125,4,2,41,46)
    for k in range(7):
        piece("Shell",s*38.3,125,-11+k*5,1.3,32,2.8)
    # Stock, magazine and fore panels.
    piece("Graphite",s*34.6,-237,28,2,128,31)
    for k in range(17):
        piece("Inset",s*35.9,-282+k*5.5,28,1.4,2.6,21,-22)
    for y in (-295,-179):
        screw(s,35.6,y,28,.8)
    piece("Graphite",s*24,0,-114,2.3,61,15,parent=mag)
    stamp("C  /  07     +     038",s*25.3,0,-114,5,parent=mag)
    for k in range(9):
        piece("Graphite",s*24,0,-139-k,1.3,58,.5,parent=mag)
    for k in range(7):
        y = 202+k*22
        piece("Graphite",s*34.2,y,13,1.2,8,34,-25)
        piece("Ink",s*34.9,y,13,.64,5,30,-25)
    for z in (-22,38):
        piece("Inset",s*32.7,269,z,1.5,179,4)
        for y in (184,353):
            screw(s,33.4,y,z,.85)
    for k in range(16):
        piece("Graphite",s*33,210+k*8,-14,1.8,4,7,15)
    # Optic housing and knurled adjustment dial.
    piece("Graphite",s*31,25,107,3.2,38,47)
    for y in (10,40):
        for z in (89,125):
            screw(s,32.5,y,z,.74)
    for x,w,d,m in ((33,3,26,"Ink"),(35,2,23,"Copper"),(37,3,22,"Graphite"),
                    (38.7,1,17,"Alloy"),(39.35,.6,14,"Inset")):
        piece(m,s*x,25,107,w,d,d,n=40)
    for i in range(28):
        a = tau*i/28
        piece("Titanium",s*37,25+11*cos(a),107+11*sin(a),2.6,1.2,.88,i*360/28)
    stamp("+",s*39.74,25,107,11)
    piece("Alloy",s*26,3.1,106,8,2,49)
    piece("Graphite",s*26,1.7,106,6,1.3,47)
    for z in (88,125):
        piece("Titanium",s*26,.8,z,4,1,4,n=20,axis='Y')
        piece("Ink",s*26,.2,z,2,.5,2,n=6,axis='Y')
    for y in (-6,55):
        screw(s,31.5,y,76,.9)
    for i in range(10):
        piece("Titanium",s*21,90+i*16,66,1.2,4,.9)
piece("Titanium",0,3,134,44,2,7)
piece("Inset",0,1.5,134,42,1.4,5.7)
stamp("F R   /   O S - 7",0,.65,134,3.9,rear=True)
piece("Inset",0,-14.5,76,51,3,10)
for k in range(4):
    piece("Light" if k<3 else "Alloy",-15+k*4,-16.1,76,2,.5,3.5)
stamp("L  /  3",11,-16.1,76,4,rear=True)
for i in range(4):
    piece("Alloy",0,379+i*9,0,40,3,40,n=32,axis='Y')
for i in range(3):
    piece("Graphite",0,433+i*17,0,50,7,50,n=32,axis='Y')

for parent, group in parts.items():
    ops.object.select_all(action='DESELECT')
    for ob in group:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = group[0]
    ops.object.join()
    group[0].name = parent.name+"_Finish"

ops.wm.save_as_mainfile(filepath=str(out/"R01Detail.blend"))
scene.cycles.samples = 8
scene.cycles.use_denoising = True
scene.render.resolution_x,scene.render.resolution_y = 1280,720
scene.render.image_settings.quality = 94
for view,pos,target,lens in [
    ("Full",(1.25,-.47,.32),(0,.055,-.028),54),
    ("Close",(.255,-.279,.195),(0,.019,.067),57)]:
    cam = scene.camera
    cam.location = pos
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens = lens
    scene.render.filepath = str(root/"Docs"/("RifleDetail"+view+".jpeg"))
    ops.render.render(write_still=True)
