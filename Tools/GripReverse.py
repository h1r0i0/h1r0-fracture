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

if name == 'Aurora':
    from mathutils import Vector
    scene.frame_set(37)
    center=scene.objects['SM_Aurora'].matrix_world @ Vector((0,0,-.055))
    cam.location=center+Vector((-.18,.146,.058))
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=46
    scene.render.filepath=str(Path(__file__).resolve().parents[1]/'Docs/AuroraClose.jpeg')
    bpy.ops.render.render(write_still=True)
