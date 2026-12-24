"""Right glove in a closed hammer grip, local millimetres relative to guard."""
from math import sin,cos,pi
import bpy
from mathutils import Vector as V

def fit(arm,mesh,aurora=False,inspect_part=None):
    ops=bpy.ops
    palm='Hand_R'
    mats=bpy.data.materials
    hides=mats['Graphite suede']
    fabric=mats['Olive ripstop']
    rubber=mats['Impact rubber']
    stitch=mats['Binding']
    if aurora:
        for material,sheen,rough in ((rubber,.025,.46),(hides,.082,.67),(fabric,.14,.8)):
            bs=material.node_tree.nodes["Principled BSDF"].inputs
            bs["Sheen Weight"].default_value=sheen
            bs["Roughness"].default_value=rough
    offset=V((0,-.014,-.026))
    objects=[]
    paths={}
    def tube(label,points,axis,mat,binding=palm,n=16):
        verts,faces=[],[]
        centers=[V(p[:3]) for p in points]
        for j,p in enumerate(points):
            t=(centers[min(len(points)-1,j+1)]-centers[max(0,j-1)]).normalized()
            v=t.cross(V(axis)).normalized()
            u=v.cross(t)
            if u.length<.99:
                raise ValueError(label)
            for k in range(n):
                a=k*2*pi/n
                x,y=cos(a),sin(a)
                if aurora and label in ('Index','Middle','Ring','Little','Thumb'):
                    # Flatten contact pads and round the corners of each joint.
                    x=x*abs(x)**(-.24) if x else 0
                    y=y*abs(y)**(-.24) if y else 0
                verts.append(offset+.001*(centers[j]+u*p[3]*x+v*p[4]*y))
                if j:
                    i=(j-1)*n+k
                    l=(j-1)*n+(k+1)%n
                    faces.append((i,l,l+n,i+n))
        faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
        data=bpy.data.meshes.new(label)
        data.from_pydata(verts,[],faces)
        if inspect_part:
            inspect_part(label,data)
        data.materials.append(mat)
        for poly in data.polygons:
            poly.use_smooth=len(poly.vertices)==4
        obj=bpy.data.objects.new(label,data)
        bpy.context.scene.collection.objects.link(obj)
        objects.append(obj)
        if isinstance(binding,str):
            obj.vertex_groups.new(name=binding).add(list(range(len(verts))),1,'REPLACE')
        else:
            for j,group in enumerate(binding):
                g=obj.vertex_groups.get(group) or obj.vertex_groups.new(name=group)
                g.add(list(range(n*j,n*(j+1))),1,'REPLACE')
    def patch(c,d,axis,length,w,h,m,key=palm):
        tube('Panel',[(*(V(c)+V(d)*length*t),w*r,h*r)
             for t,r in ((-1,.28),(-.87,.74),(-.62,.96),(0,1),(.62,.96),(.87,.74),(1,.28))],axis,m,key,12)
    # Contoured thenar and hypothenar volumes meet the cuff below the wrist.
    tube('Palm',[(43,-94,-71,5,5),(43,-90,-71,16,17),(43,-83,-71,23,24),(41,-72,-68,27,30),(35,-60,-64,29,36),
         (29,-47,-60,30,41),(31,-35,-56,25,45),(36,-21,-56,19,46),
         (37,-3,-56,16,45),(33,10,-56,13,43),(30,16,-56,8,39)],(1,0,0),hides,n=32)
    patch((12,-40,-47),(.32,-.85,-.32),(0,0,1),31,25,19,hides)
    # Bridge hand and IK forearm with a skinned neoprene gusset.
    fore=arm.data.bones['Forearm_R']
    w=fore.tail_local
    a=fore.vector.normalized()
    b=V((-.17,.96,.18)).normalized()
    rings=[]
    for j in range(11):
        t=j/10
        center=w-.037*(1-t)**2*a+.042*t*t*b
        if aurora:
            center=w-.055*(1-t)*a+.045*t*b
        r=26+2*sin(t*pi)+.75*sin(6*t*pi)
        rings.append((*(1000*(center-offset)),r,r*1.04))
    tube('Gusset',rings,(0,0,1),rubber,palm,24)
    bridge=objects[-1]
    sleeve=bridge.vertex_groups.new(name='Forearm_R')
    for j in range(11):
        ids=list(range(24*j,24*(j+1)))
        t=j/10
        sleeve.add(ids,1-t,'REPLACE')
        bridge.vertex_groups[palm].add(ids,t,'REPLACE')
    # Separate joint landmarks for each phalanx, fingertip curling around far edge.
    for k,digit in enumerate(('Index','Middle','Ring','Little')):
        z=-24-k*21
        r=(10.6,11,10.4,9.4)[k]
        path=[(34,4,z),(26,19,z+1),(14,25,z+1),(2,26,z),(-11,25,z-1),
              (-21,19,z-2),(-26,8,z-3),(-27,-2+k,z-4),(-26,-12+2*k,z-5),
              (-21,-19+3*k,z-6),(-17,-21+3*k,z-6)]
        if k==3:
            path=[(x+max(0,3-j),y-(2.6 if aurora else 4),h+2) for j,(x,y,h) in enumerate(path)]
        names=[digit+'_'+str(i)+'_R' for i in (1,2,3)]
        profile=[.91,1,1,.99,.94,1,.98,.93,.89,.69,.23]
        if aurora:
            path=[(x+(k*k*.25-1.9 if j>=6 else (-.6 if j==5 else 0)),y+(2.1 if j in (2,3,4) else 0),
                   h+(1.5-k)*min(j,6)*.39) for j,(x,y,h) in enumerate(path)]
            r*=.90
            profile=[.98,1.04,1.01,.92,.97,1.04,.89,.94,.85,.72,.36]
            patch((0,35,z),(1,0,0),(0,0,1),11,7,2.5,rubber,names[1])
        paths.update({key:(path[a],path[b]) for key,a,b in zip(names,[0,3,6],[3,6,10])})
        tube(digit,[(*p,r*t,r*t) for p,t in zip(path,profile)],
             (0,0,1),hides,[names[min(j//3,2)] for j in range(11)],20)
        patch((-33,5,z-3),(0,1,0),(0,0,1),11,r*.8,3.3,fabric,names[2])
        patch((12,33,z), (1,0,0),(0,0,1),14,r*.74,3,rubber,names[0])
        patch((46,5,z),(-.39,.91,0),(0,0,1),13,r*.85,5,rubber,names[0])
        for s in (-1,1):
            patch((-34,5,z-3+s*5.3),(0,1,0),(0,0,1),7,.5,.56,stitch,names[2])
    # Fold the thumb diagonally across the index and middle, not out into space.
    thumb=[(20,-49,-45),(9,-43,-36),(-4,-36,-29),(-17,-33,-26),(-27,-30,-27),
           (-34,-25,-30),(-39,-18,-35),(-41,-10,-42),(-41,-6,-46),(-40,-5,-48)]
    if aurora:
        thumb=[(21,-47,-46),(13,-44,-39),(4,-40,-32),(-7,-36,-27),(-19,-38,-26),
               (-30.6,-35.5,-29),(-38.5,-28.5,-35),(-42,-21,-42),(-43,-17,-46),(-43,-15,-49)]
        # Segmented stretch panel and inset seam across the thenar eminence.
        patch((20,-65,-48),(.59,-.72,-.32),(0,0,1),26,16,4,rubber)
        for i in range(6):
            patch((10+i*3,-55-i*3.5,-43-i*1.6),(0,0,1),(1,0,0),12,.9,1.5,fabric)
        for i in range(11):
            patch((5+2.5*i,-51-3*i,-57-i),(.64,-.76,0),(0,0,1),1.25,.44,.48,stitch)
        for i in range(3):
            patch((41,-85+i*4,-93),(1,0,0),(0,1,0),15,1.6,2,rubber)
    keys=['Thumb_'+str(i)+'_R' for i in (1,2,3)]
    paths.update({key:(thumb[j*3],thumb[j*3+3]) for j,key in enumerate(keys)})
    tube('Thumb',[(*p,r,r*.94) for p,r in zip(thumb,[17,17,15,13,12,12,11,10,7,3])],
         (0,0,1),hides,[keys[min(j//3,2)] for j in range(10)],20)
    patch((-18,-49,-25) if aurora else (-18,-43,-25),(-.96,.29,0),(0,0,1),15,8.7,3.5,rubber,keys[1])
    for j in range(4):
        patch((-14-j*3,(-52 if aurora else -46)+j,-25),(0,0,1),(1,0,0),5.3,.85,.86,fabric,keys[1])
    patch((-49,-26,-39) if aurora else (-48,-16,-36),(.1,.73,-.63),(0,0,1),10,7,3,rubber,keys[2])
    patch((53,-20,-56),(0,1,0),(0,0,1),32,39,6,fabric)
    for i in range(4):
        z=-24-20*i
        patch((56,-10,z),(0,1,0),(0,0,1),19,8,5,rubber)
        for j in range(3):
            patch((60,-14+j*5,z),(0,0,1),(1,0,0),5,1.25,1.3,hides)
    for i in range(9):
        patch((57,-39,-29-7*i),(0,0,1),(1,0,0),2,.6,.65,stitch)
    patch((58,-32,-53),(0,0,1),(1,0,0),13,2,3,mats['Signal'])
    ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    ops.object.mode_set(mode='EDIT')
    for name,(a,b) in paths.items():
        bone=arm.data.edit_bones[name]
        bone.use_connect=False
        bone.head=offset+.001*V(a)
        bone.tail=offset+.001*V(b)
    ops.object.mode_set(mode='OBJECT')
    ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    ops.object.join()
    ops.object.mode_set(mode='EDIT')
    ops.mesh.select_all(action='SELECT')
    ops.uv.smart_project(island_margin=.002)
    ops.object.mode_set(mode='OBJECT')
    mesh.select_set(True)
    bpy.context.view_layer.objects.active=mesh
    ops.object.join()
    return offset
