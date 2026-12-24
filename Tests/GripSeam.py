"""Measure edge stretch against authored rest shape across the glove seam."""
import bpy
import numpy as np
scene=bpy.context.scene
glove=scene.objects['Glove_R']
mesh=glove.data
ids={v.index for v in mesh.vertices if
     {glove.vertex_groups[g.group].name for g in v.groups}=={'Hand_R','Forearm_R'}}
a,b=np.array([tuple(e.vertices) for e in mesh.edges if set(e.vertices)<=ids]).T

def lengths(data):
    pts=np.empty(len(data.vertices)*3,dtype=np.float32)
    data.vertices.foreach_get('co',pts)
    xyz=pts.reshape(-1,3)
    return np.linalg.norm(xyz[a]-xyz[b],axis=1)

rest=lengths(mesh)
ratios=[]
for frame in range(1,74):
    scene.frame_set(frame)
    evaluated=glove.evaluated_get(bpy.context.evaluated_depsgraph_get())
    ratios.append(lengths(evaluated.data)/rest)
print('Gusset edges',len(a),'min/max',np.min(ratios),np.max(ratios))
assert np.isfinite(ratios).all() and np.min(ratios)>.01
from pathlib import Path
import json
assert len(a)==504 and np.max(ratios)<2.2
(Path(__file__).resolve().parents[1]/'Reports/GripSeam.json').write_text(
    json.dumps(dict(edges=len(a),poses=len(ratios),min_ratio=float(np.min(ratios)),
                    max_ratio=float(np.max(ratios))),indent=2)+'\n')
