"""Generate P1 collision range. Blender +Y downrange, dimensions in metres."""
from pathlib import Path
import bpy
from mathutils import Vector

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Use a clean background process")
out = Path(__file__).resolve().parents[1] / "Artifacts" / "Range"
out.mkdir(parents=True, exist_ok=True)
ops = bpy.ops
ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = "METRIC"
materials = {}
for key, color in dict(concrete=(.31,.32,.33), graphite=(.05,.06,.08),
                       signal=(.9,.27,.035), chalk=(.85,.85,.8)).items():
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = .78
    materials[key] = mat


def box(pos, dims, material=None):
    ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.dimensions = dims
    ops.object.transform_apply(location=True, rotation=True, scale=True)
    if material:
        obj.data.materials.append(materials[material])
        bevel = obj.modifiers.new("Edge", "BEVEL")
        bevel.width = min(.018, min(dims)/8)
        bevel.segments = 2
        ops.object.modifier_apply(modifier=bevel.name)
    return obj


def export(name, solids, details):
    ops.object.select_all(action="DESELECT")
    parts = [box(*spec) for spec in solids + details]
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    ops.object.join()
    mesh = parts[0]
    mesh.name = name
    hulls = []
    for i, (pos, dims, _) in enumerate(solids):
        hull = box(pos, dims)
        hull.name = f"UCX_{name}_{i:02d}"
        hulls.append(hull)
    ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    ops.object.mode_set(mode="EDIT")
    ops.mesh.select_all(action="SELECT")
    ops.uv.smart_project(island_margin=.003)
    ops.object.mode_set(mode="OBJECT")
    for hull in hulls:
        hull.select_set(True)
    ops.export_scene.fbx(filepath=str(out / (name+".fbx")), use_selection=True,
                         bake_anim=False, apply_unit_scale=True, axis_forward="-Y", axis_up="Z")
    for hull in hulls:
        hull.parent = mesh
        hull.hide_set(True)
        hull.hide_render = True
    return mesh


walls = [
    ((0, 12, -.15), (14, 32, .3), "concrete"),
    *(( (x, 12, 2), (.25, 32, 4), "graphite") for x in (-7, 7)),
    *(( (0, y, 2), (14, .25, 4), "graphite") for y in (-4, 28)),
    ((-3, 2, .55), (2, .6, 1.1), "concrete"),
    ((3, 9, 1.25), (3, .4, 2.5), "concrete"),
    ((-4, 14, .35), (3, .5, .7), "concrete"),
    ((4, 19, .8), (3, .5, 1.6), "concrete"),
]
marks = [((x, 13, .002), (.06, 28, .004), "chalk") for x in (-1, 1)]
marks += [((0, y, .003), (1.9, .08, .006), "signal") for y in range(0, 26, 5)]
export("SM_Range", walls, marks)
plate = [((0, .05, 1.5), (.8, .1, 1), "chalk"),
         ((0, .05, .5), (.12, .1, 1), "graphite")]
target = export("SM_Plate", plate, [
    ((0, -.004, 1.5), (.55,.008,.55), "graphite"),
    ((0, -.012, 1.5), (.22,.008,.22), "signal")])
target.location = (-3, 5, 0)
far = target.copy()
bpy.context.collection.objects.link(far)
far.location = (0, 25, 0)
for child in target.children:
    clone = child.copy()
    bpy.context.collection.objects.link(clone)
    clone.parent = far
    clone.hide_set(True)
ops.wm.save_as_mainfile(filepath=str(out / "Range.blend"))

for name, specs in [("SM_Range", walls), ("SM_Plate", plate)]:
    ops.wm.read_factory_settings(use_empty=True)
    ops.import_scene.fbx(filepath=str(out / (name+".fbx")))
    objects = bpy.context.scene.objects
    if len(objects) != len(specs)+1 or not objects[name].data.uv_layers.active:
        raise ValueError(name)
    for i, (pos, dims, _) in enumerate(specs):
        obj = objects[f"UCX_{name}_{i:02d}"]
        points = [obj.matrix_world @ v.co for v in obj.data.vertices]
        if (len(points) != 8 or (sum(points, Vector())/8-Vector(pos)).length > .0001
                or (obj.dimensions-Vector(dims)).length > .0001):
            raise ValueError(obj.name)
    print("PASS", name, len(specs), "collision boxes")

# Exercise the reimported collision geometry, independent of render meshes.
ops.import_scene.fbx(filepath=str(out / "SM_Range.fbx"))
for i in range(2):
    near = objects[f"UCX_SM_Plate_{i:02d}"]
    second = near.copy()
    bpy.context.collection.objects.link(second)
    near.location = (-3, 5, 0)
    second.location = (0, 25, 0)
for name in ("SM_Range", "SM_Plate"):
    objects[name].hide_set(True)
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()
for origin, aim, expected in [
        ((0,0,1.65), (0,25,1.5), "UCX_SM_Plate_00"),
        ((-3,0,1.65), (-3,5,1.5), "UCX_SM_Plate_00"),
        ((-3,0,.75), (-3,5,1.5), "UCX_SM_Range_05"),
        ((3,0,1.65), (3,25,1.5), "UCX_SM_Range_06")]:
    ray = Vector(aim)-Vector(origin)
    hit, point, _, _, actor, _ = bpy.context.scene.ray_cast(
        graph, origin, ray.normalized(), distance=ray.length+.1)
    if not hit or not actor.name.startswith(expected):
        raise ValueError((origin, actor))
    print("PASS", origin, actor.name, round(point.y, 3))
