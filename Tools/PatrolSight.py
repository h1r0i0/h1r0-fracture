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
         '#include "../../Source/Fracture/Combat/HitScan.h"',
         'using namespace Fracture;', 'constexpr bool Replay() {', 'FHumanPatrol Guard;',
         'FHitPoints Shooter(100), Target(100);', 'FWeaponState Gun(30,30,0,100);']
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
        lines.append(f'if (FireAt({ms}, Gun, Shooter, Target, 25, [] {{ return '
                     'ETraceResult::Target; }) != EShotResult::Hit || !Guard.ConfirmShot()) return false;')
lines.append('if (Target.Value() != 50 || Gun.Magazine() != 28) return false;')
# Player can pull the trigger when the camera clears cover but the muzzle does not.
for ms, height, expected in [(1000, .50, 'Obstructed'), (1100, 1.65, 'Hit')]:
    point = (-3, 5, height)
    if not clear(1.65, point):
        raise ValueError("Expected a visible aim point")
    path = 'Target' if clear(1.25, point) else 'Blocked'
    lines.append(f'if (FireAt({ms}, Gun, Shooter, Target, 25, [] {{ return '
                 f'ETraceResult::{path}; }}) != EShotResult::{expected}) return false;')
lines.append('if (Target.Value() != 25 || Gun.Magazine() != 26) return false;')
lines.extend(['return true;', '}', 'static_assert(Replay());'])
(folder / 'Sight.cpp').write_text('\n'.join(lines), encoding='utf-8')
