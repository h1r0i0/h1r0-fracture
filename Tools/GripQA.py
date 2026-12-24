"""Evaluate skinned surfaces, millimetres, with Blender BVHs."""
import bpy
import json
from pathlib import Path
from itertools import combinations
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np

scene=bpy.context.scene
arm=scene.objects['Armature']
glove=scene.objects['Glove_R']
knife=scene.objects['SM_Aurora']
root=Path(__file__).resolve().parents[1]

def parts(mesh):
    links=[set() for v in mesh.vertices]
    for e in mesh.edges:
        a,b=e.vertices
        links[a].add(b)
        links[b].add(a)
    faces={}
    for f in mesh.polygons:
        faces.setdefault(f.vertices[0],[]).append(tuple(f.vertices))
    seen=set()
    for i in range(len(links)):
        if i in seen:
            continue
        ids=[i]
        seen.add(i)
        for j in ids:
            for k in links[j]-seen:
                ids.append(k)
                seen.add(k)
        yield ids,[f for j in ids for f in faces.get(j,[])]

def surface(points,ids,faces):
    coords=[Vector(points[i]) for i in ids]
    remap={v:j for j,v in enumerate(ids)}
    return BVHTree.FromPolygons(coords,[[remap[v] for v in f] for f in faces]),coords

def inside(samples,tree):
    # Signed nearest surface distance for outward-facing closed parts.
    return max((max(0,-(p-q).dot(n)) for p in samples
                for q,n,_,_ in [tree.find_nearest(p)]),default=0)

digits={}
mesh=glove.data
for ids,faces in parts(mesh):
    if len(ids) in (200,220):
        key=glove.vertex_groups[mesh.vertices[ids[0]].groups[0].group].name.split('_')[0]
        if key in ('Index','Middle','Ring','Little','Thumb'):
            digits[key]=ids,faces
assert len(digits)==5, list(digits)
invalid=0
for v in mesh.vertices:
    weights=[g.weight for g in v.groups if g.weight>0]
    if abs(sum(weights)-1)>1e-5 or len(weights)>4 or any(
            glove.vertex_groups[g.group].name not in arm.data.bones for g in v.groups):
        invalid+=1
handle=[]
coords=[v.co*1000 for v in knife.data.vertices]
for ids,faces in parts(knife.data):
    if max(coords[i].z for i in ids)<=1:
        handle.append(surface(coords,ids,faces))
assert handle
finger_ids=[i for ids,_ in digits.values() for i in ids]
bridge=[v.index for v in mesh.vertices if len(v.groups)==2 and
        {glove.vertex_groups[g.group].name for g in v.groups}=={'Hand_R','Forearm_R'}]
assert bridge
results=[]
for frame in range(1,74):
    scene.frame_set(frame)
    obj=glove.evaluated_get(bpy.context.evaluated_depsgraph_get())
    tr=np.array(knife.matrix_world.inverted()@obj.matrix_world)
    pts=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get('co',pts)
    pts=(pts.reshape(-1,3)@tr[:3,:3].T+tr[:3,3])*1000
    if frame==1:
        bind=pts.copy()
    def drift(ids):
        return round(float(np.linalg.norm(pts[ids]-bind[ids],axis=1).max()),5)
    trees={k:surface(pts,*data) for k,data in digits.items()}
    hits={}
    for (a,(ta,pa)),(b,(tb,pb)) in combinations(trees.items(),2):
        if ta.overlap(tb):
            hits[a+'-'+b]=round(max(inside(pa,tb),inside(pb,ta)),3)
    for a,(ta,pa) in trees.items():
        for tb,pb in handle:
            if ta.overlap(tb):
                hits[a+'-grip']=round(max(hits.get(a+'-grip',0),inside(pa,tb),inside(pb,ta)),3)
    fore=arm.pose.bones['Forearm_R']
    gap=(fore.tail-arm.pose.bones['Hand_R'].head).length*1000
    results.append(dict(frame=frame,intersections_mm=hits,wrist_gap_mm=round(gap,6),
                        joint_skin_drift_mm=drift(finger_ids),gusset_motion_mm=drift(bridge)))
summary=dict(invalid_weights=invalid,vertices=len(mesh.vertices),handle_parts=len(handle),
             peak_mm={k:max(row[k] for row in results) for k in ('wrist_gap_mm','joint_skin_drift_mm','gusset_motion_mm')},
             contacts={k:max(row['intersections_mm'].get(k,0) for row in results)
                       for k in sorted(set().union(*(r['intersections_mm'] for r in results)))})
print(summary,flush=True)
(root/'Reports/Grip.json').write_text(json.dumps(dict(summary=summary,poses=results),indent=2)+'\n')
if invalid or summary['peak_mm']['wrist_gap_mm']>.1 or summary['peak_mm']['joint_skin_drift_mm']>.1:
    raise RuntimeError('Skinning check failed')
for contact,depth in summary['contacts'].items():
    if not contact.endswith('-grip') or depth>.5:
        raise RuntimeError((contact,depth))
