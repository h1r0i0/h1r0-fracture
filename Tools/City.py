"""FRACTURE | Modular street elevations. Run from repository root."""
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix
from math import radians

op = bpy.ops
op.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
output = Path("Artifacts/City").resolve()
output.mkdir(parents=True, exist_ok=True)
palette = {}


def finish(name, code, metal=0, rough=.7):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    inputs = mat.node_tree.nodes.get("Principled BSDF").inputs
    inputs["Base Color"].default_value = [((code >> shift & 255)/255)**2.2
                                          for shift in (16, 8, 0)] + [1]
    inputs["Metallic"].default_value = metal
    inputs["Roughness"].default_value = rough
    palette[name] = mat


finish("Lime", 0xC0B198)
finish("Stone", 0x807B72)
finish("Chalk", 0xEBDDC4)
finish("Steel", 0x344044, .58, .38)
finish("Zinc", 0x859592, .68, .37)
finish("Pane", 0x284454, .36, .16)
finish("Sky", 0x486774, .32, .18)
finish("Oxide", 0xAA4826, .26, .44)
finish("Teal", 0x456563, .22, .5)


def part(mat, x, y, z, w, d, h, tube=False):
    mesh = bmesh.new()
    if tube:
        bmesh.ops.create_cone(mesh, cap_ends=True, segments=16,
                              radius1=.5, radius2=.5, depth=1)
    else:
        bmesh.ops.create_cube(mesh, size=1)
    mesh.transform(Matrix.Diagonal((w, d, h, 1)))
    bmesh.ops.bevel(mesh, geom=list(mesh.edges), offset=min(.007, min(w,d,h)*.12),
                    segments=1, affect='EDGES')
    mesh.transform(Matrix.Translation((x,y,z)))
    for face in mesh.faces:
        face.material_index = list(palette).index(mat)
    mesh.to_mesh(temp)
    model.from_mesh(temp)
    mesh.free()


def window(x, width, count, plant):
    trim = "Steel" if plant else "Chalk"
    part("Steel", x,-.022,1.92,width+.14,.07,2.04)
    for col in range(count):
        u = x-width/2+(col+.5)*width/count
        for row in range(3):
            part("Sky" if (row+col*2)%4 == 2 else "Pane",
                 u,-.063,1.29+row*.63,width/count-.008,.024,.625)
    for i in range(count+1):
        part(trim,x-width/2+i*width/count,-.098,1.92,
             .065 if i in (0,count) else .042,.089,1.96)
    for i in range(4):
        part(trim,x,-.098,.975+.63*i,width,.085,.044)
    for sign in (-1,1):
        part("Stone",x+sign*(width/2+.085),-.074,1.92,.1,.17,2.05)
    part(trim,x,-.105,.87,width+.38,.29,.105)
    part(trim,x,-.086,2.985,width+.36,.22,.105)
    if not plant:
        for i in range(12):
            part("Steel",x-.825+i*.15,-.24,1.18,.018,.022,.55)
        for z in (.935,1.46):
            part("Steel",x,-.24,z,1.77,.06,.045)
            for sign in (-1,1):
                part("Steel",x+sign*.87,-.15,z,.03,.2,.04)


def build(plant):
    part("Stone",3,.169,1.8,6,.302,3.6)
    for i in range(6):
        for z,h in ((.45,.888),(1.92,2.036),(3.27,.648)):
            part("Teal" if plant else "Lime",.5+i,0,z,.987,.042,h)
    if plant:
        window(2.46,3.86,8,True)
        for i in range(32):
            part("Teal",.1+i*.15,-.036,.41,.047,.05,.795)
        part("Steel",5.35,-.09,2.21,.8,.185,1.19)
        for i in range(13):
            part("Zinc",5.35,-.2,1.68+i*.085,.72,.093,.036)
        part("Oxide",5.35,-.15,2.85,.9,.36,.05)
        for i in range(3):
            part("Zinc",5.19+i*.15,-.11,.815,.055,.055,1.63,True)
        for z in (.26,1.21):
            part("Steel",5.34,-.113,z,.52,.224,.045)
    else:
        for x in (1.51,4.49):
            window(x,1.81,3,False)
            part("Stone",x,-.04,.435,2.05,.077,.52)
            part("Lime",x,-.077,.435,1.96,.049,.425)
    for z,d,h in ((.065,.18,.13),(3.31,.14,.065),(3.47,.24,.215),(3.581,.32,.038)):
        part("Steel" if plant else "Chalk",3,-.5*d,z,6,d,h)
    x = 4.73 if plant else 3
    part("Oxide" if plant else "Zinc",x,-.421,1.8,.147,.147,3.6,True)
    for z in (.39,1.68,3.16):
        part("Steel",x,-.421,z,.18,.18,.074,True)
        part("Steel",x,-.205,z,.065,.414,.045)
        for side in (-1,1):
            part("Zinc",x+side*.093,-.421,z,.025,.055,.04)
    for side in (0,1):
        part("Oxide" if plant else "Stone",.085+side*5.83,-.073,1.708,.17,.17,3.416)


def validate(obj):
    data = obj.data
    assert len(data.uv_layers) == 1 and not data.validate()
    points = [obj.matrix_world @ v.co for v in data.vertices]
    for axis,lo,hi in ((0,0,6),(2,0,3.6)):
        assert abs(min(p[axis] for p in points)-lo)<.0001
        assert abs(max(p[axis] for p in points)-hi)<.0001
    assert all(-.00001 <= c <= 1.00001 for uv in data.uv_layers[0].data for c in uv.uv)
    return len(data.loop_triangles), sorted(m.name for m in data.materials)


scene.render.engine = 'CYCLES'
scene.cycles.samples = 5
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.render.resolution_x = 920
scene.render.resolution_y = 600
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 93
scene.world = bpy.data.worlds.new("Overcast")
scene.world.color = (.53,.68,.85)
op.object.light_add(type="SUN", rotation=(radians(47),radians(-36),0))
bpy.context.object.data.energy = 4
op.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.lens = 49
temp = bpy.data.meshes.new("Component")
for name in ("Court","Plant"):
    model = bmesh.new()
    build(name=="Plant")
    data = bpy.data.meshes.new(name)
    model.to_mesh(data)
    model.free()
    for mat in palette.values():
        data.materials.append(mat)
    obj = bpy.data.objects.new("SM_City_"+name,data)
    scene.collection.objects.link(obj)
    op.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    op.object.material_slot_remove_unused()
    op.object.mode_set(mode='EDIT')
    op.mesh.select_all(action='SELECT')
    op.uv.smart_project(island_margin=.002,margin_method='ADD',scale_to_bounds=True)
    op.object.mode_set(mode='OBJECT')
    original = validate(obj)
    path = str(output/(obj.name+".fbx"))
    collision_name = "UCX_"+obj.name+"_00"
    op.mesh.primitive_cube_add(size=1)
    hull = bpy.context.object
    hull.name = collision_name
    hull.data.transform(Matrix.Translation((3,-.1,1.8)) @ Matrix.Diagonal((6,.84,3.6,1)))
    obj.select_set(True)
    op.export_scene.fbx(filepath=path,use_selection=True,bake_anim=False)
    bpy.data.objects.remove(obj,do_unlink=True)
    for m in palette.values():
        m.name = "Source_"+m.name.removeprefix("Source_")
    bpy.data.objects.remove(hull,do_unlink=True)
    op.import_scene.fbx(filepath=path)
    hull, = [m for m in bpy.context.selected_objects if m.name == collision_name]
    obj, = [m for m in bpy.context.selected_objects if m != hull]
    assert len(hull.data.vertices) == 8 and len(hull.data.loop_triangles) == 12
    corners = {tuple(round(c,4) for c in hull.matrix_world @ v.co) for v in hull.data.vertices}
    assert corners == {(x,y,z) for x in (0,6) for y in (-.52,.32) for z in (0,3.6)}
    print(name, "vertices", len(obj.data.vertices), "UCX", hull.name, len(corners))
    bpy.data.objects.remove(hull,do_unlink=True)
    print(name,original,validate(obj),flush=True)
    assert original == validate(obj)
    for i in (-1,0,1):
        for j in (-1,0,1):
            if i or j:
                tile = obj.copy()
                scene.collection.objects.link(tile)
                tile.location += Vector((6*i,0,3.6*j))
    camera.location = (5.85,-9.75,1.12)
    camera.rotation_euler = (Vector((3,-.13,1.84))-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath = str(Path("Docs/City"+name+".jpeg").resolve())
    if '--export-only' not in sys.argv:
        op.render.render(write_still=True)
    for tile in list(scene.objects):
        if tile.type=="MESH":
            bpy.data.objects.remove(tile,do_unlink=True)
    for mat in list(bpy.data.materials):
        if mat not in palette.values():
            bpy.data.materials.remove(mat,do_unlink=True)
    for key,mat in palette.items():
        mat.name = key
