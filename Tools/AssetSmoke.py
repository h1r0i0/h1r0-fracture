from pathlib import Path
import bpy
import bmesh

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Requires background factory startup")
out = Path(__file__).resolve().parents[1] / "Artifacts" / "AssetSmoke"
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.ops.mesh.primitive_cube_add(size=1)
obj = bpy.context.object
obj.name = "QA_SCALE"
obj.dimensions = (1, 2, 0.5)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
mat = bpy.data.materials.new("QA_neutral")
mat.use_nodes = True
obj.data.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "QA_SCALE.blend"))
file = str(out / "QA_SCALE.fbx")
bpy.ops.export_scene.fbx(filepath=file, use_selection=True, bake_anim=False,
                         axis_forward='-Y', axis_up='Z', apply_unit_scale=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=file)
obj, = bpy.context.scene.objects
mesh = obj.data
bm = bmesh.new()
bm.from_mesh(mesh)
checks = dict(scale=all(abs(x-y)<0.0001 for x,y in zip(obj.dimensions,(1,2,.5))),
              closed=all(e.is_manifold and e.is_contiguous for e in bm.edges),
              normals=bm.calc_volume(signed=True)>0,
              uv=bool(mesh.uv_layers.active), material=len(mesh.materials)==1,
              topology=len(mesh.vertices)==8 and len(mesh.polygons)==6)
bm.free()
print("FBX round trip", checks)
if not all(checks.values()):
    raise RuntimeError("Invalid calibration mesh")
