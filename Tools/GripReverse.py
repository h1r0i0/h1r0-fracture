import bpy
from pathlib import Path
scene = bpy.context.scene
name = Path(bpy.data.filepath).stem
scene.frame_set(1)
cam = scene.camera
cam.location = (-.17,.32,.10)
cam.rotation_euler = (-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 36
scene.render.filepath = str(Path(__file__).resolve().parents[1]/'Docs'/f'{name}Reverse.jpeg')
bpy.ops.render.render(write_still=True)
