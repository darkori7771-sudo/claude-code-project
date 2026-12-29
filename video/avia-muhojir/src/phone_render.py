import bpy, bmesh, json, math, sys, os, time
from mathutils import Matrix, Vector
S='/work/avia'; D=S+'/work/3d/'; name=sys.argv[1]; spp=int(sys.argv[2]); sel=sys.argv[3] if len(sys.argv)>3 else 'all'; pct=int(sys.argv[4]) if len(sys.argv)>4 else 100
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def outline(w,h,r,n=22,e=2.55):
    P=[]
    for cx,cy,a0 in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for i in range(n+1):
            a=math.radians(a0+90*i/n); c,s=math.cos(a),math.sin(a); k=(abs(c)**e+abs(s)**e)**(-1/e); P.append((cx+r*c*k,cy+r*s*k))
    return P
def slab(nm,w,h,r,z0,z1,mat,bev=0,seg=5):
    P=outline(w,h,r); n=len(P); me=bpy.data.meshes.new(nm); V=[(x,y,z0) for x,y in P]+[(x,y,z1) for x,y in P]; F=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]; me.from_pydata(V,[],F); me.update(); o=bpy.data.objects.new(nm,me); sc.collection.objects.link(o); me.materials.append(mat)
    for p in me.polygons: p.use_smooth=len(p.vertices)==4
    if bev: m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=seg; m.limit_method='ANGLE'; m.angle_limit=math.radians(50); m.harden_normals=False
    return o
def pm(nm,col,met=0,ro=.3,coat=0,spec=.5):
    m=bpy.data.materials.new(nm); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=met; b.inputs['Roughness'].default_value=ro; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.03; b.inputs['Specular IOR Level'].default_value=spec; return m
ti=pm('ti',(.13,.20,.34),1,.30); rim=pm('rim',(.52,.62,.78),1,.16); blk=pm('blk',(.002,.002,.003),0,.06,1.,.5); back=pm('back',(.05,.10,.22),0,.35,.5)
PW,PH,PT=.715,1.47,.080
body=slab('body',PW,PH,.118,-PT/2,PT/2,ti,.017,6); edge=slab('edge',PW-.018,PH-.018,.110,PT/2-.004,PT/2+.0018,rim,.003,3); gl=slab('glass',PW-.026,PH-.026,.106,PT/2-.002,PT/2+.0040,blk,.0025,3); bk=slab('back',PW-.03,PH-.03,.104,-PT/2-.003,-PT/2+.002,back,.002,2)
root=bpy.data.objects.new('root',None); sc.collection.objects.link(root)
for x,y,h in((PW/2+.004,.26,.20),(-PW/2-.004,.44,.055),(-PW/2-.004,.30,.115),(-PW/2-.004,.155,.115)):
    b=slab('btn',.016,h,.007,-.018,.018,ti,.004,3); b.location=(x,y,0); b.parent=root
for i,(x,y) in enumerate(((-.17,.55),(-.17,.33),(.03,.44))):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.092,depth=.03,location=(x,y,-PT/2-.012)); o=bpy.context.object; o.data.materials.append(rim); o.parent=root
for o in(body,edge,gl,bk): o.parent=root
J=json.load(open(D+name+'.json')); r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=4; c.denoising_quality='BALANCED'; c.denoising_prefilter='FAST'
if os.environ.get('NT'): r.threads_mode='FIXED'; r.threads=int(os.environ['NT'])
r.resolution_x,r.resolution_y=1080,1920; r.resolution_percentage=pct; r.film_transparent=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; r.use_persistent_data=True; r.use_motion_blur=True; r.motion_blur_shutter=.5; sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.22,.50,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
def area(loc,size,en,col,look=(0,0,-3.4)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=en; l.color=col; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
area((-2.6,1.6,-1.6),(.55,3.2),70,(.85,.94,1.)); area((2.8,.6,-2.4),(.35,3.4),62,(.45,.75,1.)); area((.6,3.0,-2.6),(2.6,.7),46,(1.,.93,.80)); area((-1.2,-2.4,-2.0),(1.6,.5),16,(1,.80,.45))
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.sensor_fit='VERTICAL'; cam.angle=math.radians(J['fov']); cam.clip_start=.01
root.rotation_mode='QUATERNION'; qp=None
for k,v in J['frames'].items():
    q=Matrix(v['m']).to_quaternion(); 
    if qp and q.dot(qp)<0: q.negate()
    qp=q.copy(); root.location=(v['p'][0],v['p'][1],-v['p'][2]); root.rotation_quaternion=q; root.keyframe_insert('location',frame=int(k)); root.keyframe_insert('rotation_quaternion',frame=int(k))
for fc in root.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation='LINEAR'
ks=sorted(int(k) for k in J['frames'])[1:-1]; fr=ks if sel=='all' else [int(x) for x in sel.split(',')]; os.makedirs(D+name,exist_ok=True); t=time.time()
for f in fr:
    fn=D+name+(f'/{f:04d}.png' if sel=='all' else f'/test_{f:04d}.png')
    if sel=='all' and os.path.exists(fn): continue
    sc.frame_set(f); r.filepath=fn; bpy.ops.render.render(write_still=True)
print('PHONE DONE',name,round(time.time()-t,1))
