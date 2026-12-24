"""Generate compile-time patrol inputs from the P1 range's FBX hulls."""
from pathlib import Path
import bpy
from mathutils import Vector

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Requires factory startup in background")
folder = Path(__file__).resolve().parents[1] / "Artifacts" / "Range"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(folder / "SM_Range.fbx"))
scene = bpy.context.scene
scene.objects["SM_Range"].hide_set(True)
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()


def clear(height, target):
    origin = Vector((-3, 0, height))
    ray = Vector(target) - origin
    return not scene.ray_cast(graph, origin, ray.normalized(), distance=ray.length)[0]


lines = ['#include "../../Source/Fracture/AI/HumanPatrol.h"',
         'using namespace Fracture;', 'constexpr bool Replay() {', 'FHumanPatrol Guard;']
for ms, height, expected_mode, shot in [
    (0, 1.65, 'Acquire', False), (350, 1.65, 'Engage', True),
    (400, .50, 'Engage', False), (450, .15, 'Search', False),
    (500, 1.65, 'Acquire', False), (850, 1.65, 'Engage', True)]:
    point = (-3, 5, height)
    eyes, muzzle = clear(1.65, point), clear(1.25, point)
    print(ms, eyes, muzzle)
    observation = f'{{{int(eyes)}, {int(muzzle)}, {{-300,500,{round(height*100)}}}}}'
    lines.append(f'auto Step{ms} = Guard.Update({ms}, {observation});')
    lines.append(f'if (Step{ms}.Mode != EGuardMode::{expected_mode} || '
                 f'Step{ms}.WantsShot != {int(shot)}) return false;')
    if shot:
        lines.append('if (!Guard.ConfirmShot()) return false;')
lines.extend(['return true;', '}', 'static_assert(Replay());'])
(folder / 'Sight.cpp').write_text('\n'.join(lines), encoding='utf-8')
