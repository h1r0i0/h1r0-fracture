"""Render the technical range from its generated blend file."""
import bpy
from mathutils import Vector
from pathlib import Path

scene = bpy.context.scene
if not bpy.app.background or "SM_Range" not in scene.objects:
    raise RuntimeError("Open Range.blend in background mode")
scene.render.engine = 'CYCLES'
scene.cycles.samples = 5
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = True
scene.render.resolution_x = 1200
scene.render.resolution_y = 630
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Overcast")
scene.world.color = (.56, .68, .88)
bpy.ops.object.light_add(type='SUN', location=(0,0,10))
sun = bpy.context.object
sun.data.energy = 3.6
sun.data.angle = .13
sun.data.color = (1,.87,.72)
sun.rotation_euler = (.5,-.38,.2)
bpy.ops.object.camera_add(location=(4.8,-3.4,3.8))
scene.camera = cam = bpy.context.object
cam.rotation_euler = (Vector((-1,7,.4))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 22
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 90
scene.render.filepath = str(Path(__file__).resolve().parents[1]/"Docs"/"Range.jpg")
bpy.ops.render.render(write_still=True)
