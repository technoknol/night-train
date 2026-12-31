# export.py <first> <last>: the visible part of the scene, its lamps, camera path and rain, for index.html
# runs blend/flight.py to build the scene. needs the bpy package (see README.md)
import bpy, sys, os, runpy, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE) + "/"
F0, F1 = (int(x) for x in (sys.argv[1:3] if len(sys.argv) > 2 else (60, 149)))
# flight.py renders every picture that does not exist yet: give it empty ones, so it only builds the scene
skip = R + "work/film/_export"
os.makedirs(skip, exist_ok=True)
for f in range(F0, F1 + 1):
    open(f"{skip}/f{f:04d}.npy", "wb").close()
sys.argv = ["blender", "--", str(F0), str(F1), "1", "16", "40", "_export"]
os.environ["DEV"] = ""
bpy.ops.wm.read_factory_settings()
g = runpy.run_path(R + "blend/flight.py", run_name="__main__")
shutil.rmtree(skip)
import numpy as np, json, mathutils
S=g["S"]; PP=g["PP"]; V=g["V"]; FPS=g["FPS"]; D=R+"work/film/scene/"
os.makedirs(D,exist_ok=True)
shutil.copy(R+"work/decals.png",D)
S.frame_set(F0); dg=bpy.context.evaluated_depsgraph_get()
ylo,yhi=PP[F0][1]-14, PP[F1][1]+175
off0=V*F0/FPS
def under_train(o):
    while o:
        if o.name.startswith("train"): return True
        o=o.parent
    return False
meshes={}; inst={}
ico=mathutils.Matrix()
import bmesh
def tri_data(o, stone):
    me=o.data
    if stone:
        co=np.array([v.co for v in me.vertices]); lo,hi=co.min(0),co.max(0); c,h=(lo+hi)/2,(hi-lo)/2
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1.05)
        rs=np.random.default_rng(len(co)+int(abs(co[0][0])*1e5))
        for v in bm.verts: v.co*=float(rs.uniform(0.7,1.2))
        bmesh.ops.triangulate(bm,faces=bm.faces[:])
        P=np.array([[c+np.array(v.co)*h for v in f.verts] for f in bm.faces],np.float32).reshape(-1,3); bm.free()
        return P,[("stone",0,len(P))]
    me.calc_loop_triangles()
    n=len(me.loop_triangles)
    vi=np.empty(n*3,np.int32); me.loop_triangles.foreach_get("vertices",vi)
    mi=np.empty(n,np.int32); me.loop_triangles.foreach_get("material_index",mi)
    co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
    order=np.argsort(mi,kind="stable")
    P=co[vi.reshape(-1,3)[order]].reshape(-1,3)
    groups=[]; s=0
    for m in np.unique(mi):
        c=int((mi==m).sum())*3
        name=me.materials[int(m)].name if int(m)<len(me.materials) and me.materials[int(m)] else "none"
        groups.append((name,s,c)); s+=c
    return P,groups
for i in dg.object_instances:
    o=i.object
    if o.type!="MESH" or o.hide_render: continue
    nm=o.name; mats=[m.name for m in o.data.materials if m]
    if any(k in mats for k in ("haze","water","rain","stonefar")) or nm.startswith(("rain","splash")): continue
    par=i.parent if i.is_instance else o
    tr=under_train(par.original if par else o.original)
    if not i.is_instance and o.original.visible_camera==False: continue
    M=i.matrix_world.copy(); y=M.translation.y; x=M.translation.x
    stone=mats[:1]==["stone"]
    bb=np.array([M @ mathutils.Vector(c) for c in o.bound_box])
    if tr: pass
    if bb[:,1].max()<ylo-(45 if tr else 0) or bb[:,1].min()>yhi: continue
    if stone and not (ylo<y+(off0 if tr else 0)<ylo+95 and abs(x)<9): continue
    if bb[:,0].min()>40 or bb[:,0].max()<-40: continue
    key=o.data.name
    if key not in meshes: meshes[key]=tri_data(o,stone)
    c=o.original.color
    row=[M[r][k] for r in range(3) for k in range(4)]+[c[0],c[1],c[2],c[3],1.0 if tr else 0.0]
    inst.setdefault(key,[]).append(row)
mats={}
for m in bpy.data.materials:
    d={"color":[0.2,0.2,0.2],"rough":0.6,"metal":0.0,"emit":None}
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.bl_idname=="ShaderNodeBsdfPrincipled":
                b=n.inputs["Base Color"]
                if not b.is_linked: d["color"]=list(b.default_value)[:3]
                for k,key in (("Roughness","rough"),("Metallic","metal")):
                    if not n.inputs[k].is_linked: d[key]=n.inputs[k].default_value
                e=n.inputs["Emission Strength"].default_value
                if e>0: d["emit"]=[v*e for v in list(n.inputs["Emission Color"].default_value)[:3]]
            if n.bl_idname=="ShaderNodeEmission":
                c=list(n.inputs["Color"].default_value)[:3]; s=n.inputs["Strength"]
                k=s.default_value
                if s.is_linked:
                    vals=[i.default_value for i in s.links[0].from_node.inputs if not i.is_linked and isinstance(i.default_value,float)]
                    k=max(vals+[1.0])
                d["emit"]=[v*k for v in c]
    mats[m.name]=d
blob=bytearray(); meta={"first":F0,"meshes":[],"mats":mats,"lights":[],"frames":[]}
def put(a):
    off=len(blob); blob.extend(np.ascontiguousarray(a,np.float32).tobytes()); return [off,a.size]
tot=0
for k,(P,groups) in meshes.items():
    I=np.array(inst[k],np.float32); tot+=len(P)//3*len(I)
    meta["meshes"].append({"name":k,"pos":put(P),"groups":groups,"inst":put(I),"n":len(I)})
for o in g["LG"]:
    l=o.data; d=o.matrix_world.to_quaternion() @ mathutils.Vector((0,0,-1))
    meta["lights"].append({"p":list(o.matrix_world.translation),"d":list(d),"c":list(l.color),"e":l.energy,"a":l.spot_size/2,"blend":l.spot_blend})
for f in range(F0,F1+1):
    S.frame_set(f)
    g["rainat"](f,0.45)
    me=g["RO"].data
    v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get("co",v)
    al=np.empty(len(me.vertices),np.float32); me.attributes["al"].data.foreach_get("value",al)
    mw=S.camera.matrix_world
    q=mw.to_quaternion()
    meta["frames"].append({"p":list(mw.translation),"q":[q.x,q.y,q.z,q.w],"off":V*f/FPS,"rain":put(v),"al":put(al)})
open(D+"scene.bin","wb").write(blob); json.dump(meta,open(D+"scene.json","w"))
print("meshes",len(meshes),"tris",tot,"bytes",len(blob))
print({k:v for k,v in mats.items() if v["emit"]}.keys())
for k in ("tailred","refl","head","sigp","lampbox"): print(k,mats.get(k))
