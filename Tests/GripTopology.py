"""Run with Blender on Viewmodel.blend. Check generated parts before joining."""
import sys
from pathlib import Path
import bpy
import bmesh

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Tools'))
from KnifeGrip import fit

counts = {}
def check(label, data):
    if label not in ('Index','Middle','Ring','Little','Thumb'):
        return
    bm = bmesh.new()
    bm.from_mesh(data)
    visited = set()
    stack = [next(iter(bm.verts))]
    while stack:
        v = stack.pop()
        if v not in visited:
            visited.add(v)
            stack.extend(e.other_vert(v) for e in v.link_edges)
    counts[label] = (sum(len(f.verts)==4 for f in bm.faces),
                     len(bm.verts)-len(visited),
                     sum(not v.link_edges for v in bm.verts),
                     sum(f.calc_area() < 1e-12 for f in bm.faces),
                     sum(not e.is_manifold or not e.is_contiguous for e in bm.edges),
                     sum(not v.is_manifold for v in bm.verts))
    bm.free()

fit(bpy.data.objects['Armature'],bpy.data.objects['SK_Viewmodel'],True,check)
print('Topology',counts,'sides',sum(row[0] for row in counts.values()),flush=True)
assert len(counts)==5
for key,row in counts.items():
    assert row == (180 if key=='Thumb' else 200,0,0,0,0,0), (key,row)
import json
(Path(__file__).resolve().parents[1]/'Reports/GripTopology.json').write_text(
    json.dumps(dict(columns=['quads','unreachable','isolated','degenerate','bad_edges','bad_vertices'],
                    parts=counts),indent=2)+'\n')
