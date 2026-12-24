"""Transfer the procedural enamel from the A-07 source scene to UV textures."""
import bpy
from pathlib import Path

ops = bpy.ops
if not bpy.app.background or Path(bpy.data.filepath).name != "Relay.blend":
    raise RuntimeError("Requires generated Relay.blend")
out = Path(__file__).resolve().parents[1] / "Artifacts" / "Relay" / "Door"
out.mkdir(exist_ok=True, parents=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 1
scene.render.bake.margin = 6
door = scene.objects["Door"]
ops.object.select_all(action="DESELECT")
door.select_set(True)
bpy.context.view_layer.objects.active = door
ops.object.convert(target='MESH')
ops.object.mode_set(mode='EDIT')
ops.mesh.select_all(action='SELECT')
ops.uv.smart_project(island_margin=.018)
ops.object.mode_set(mode='OBJECT')
tree = door.active_material.node_tree
shader = tree.nodes["Principled BSDF"]
surface = tree.nodes["Material Output"].inputs["Surface"]
emit = tree.nodes.new("ShaderNodeEmission")
tex = tree.nodes.new("ShaderNodeTexImage")
tree.nodes.active = tex
for name in ("Base Color", "Roughness", "Normal"):
    image = bpy.data.images.new(name, 1024, 1024, alpha=False)
    image.colorspace_settings.name = 'sRGB' if name == "Base Color" else 'Non-Color'
    tex.image = image
    if name == "Normal":
        tree.links.new(shader.outputs[0], surface)
        scene.render.bake.normal_g = 'NEG_Y'
        mode = 'NORMAL'
    else:
        tree.links.new(shader.inputs[name].links[0].from_socket, emit.inputs[0])
        tree.links.new(emit.outputs[0], surface)
        mode = 'EMIT'
    if ops.object.bake(type=mode) != {'FINISHED'}:
        raise RuntimeError(name)
    image.filepath_raw = str(out / (name.replace(' ', '') + '.png'))
    image.file_format = 'PNG'
    image.save()
    image.reload()
    samples = image.pixels[:][::404]
    if tuple(image.size) != (1024, 1024) or len(set(samples)) < 4:
        raise ValueError(f"Missing variation in {name}")
    print("PASS", name, len(set(samples)), "sampled red levels")
print("Metallic scalar", shader.inputs['Metallic'].default_value)
ops.export_scene.fbx(filepath=str(out/"Door.fbx"), use_selection=True, bake_anim=False,
                     object_types={'MESH'}, path_mode='STRIP')
