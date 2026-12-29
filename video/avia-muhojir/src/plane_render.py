import sys; sys.path.insert(0,'/work/avia/tools')
import bpy, json, math, os, time
from mathutils import Vector, Matrix
S='/work/avia'; D=S+'/work/3d/'
name=sys.argv[1]; spp=int(sys.argv[2]); sel=sys.argv[3] if len(sys.argv)>3 else 'all'; pct=int(sys.argv[4]) if len(sys.argv)>4 else 100
bpy.ops.wm.read_factory_settings(use_empty=True); import plane
root,fans=plane.build(lights=name!='map'); J=json.load(open(D+name+'.json')); sc=bpy.context.scene
for o in bpy.data.objects:
    if o.name in('navL','navR'): o.hide_render=True
r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=3; c.glossy_bounces=2; c.diffuse_bounces=1; c.transmission_bounces=1; c.denoising_quality='BALANCED'; c.denoising_prefilter='FAST'; c.caustics_reflective=False; c.caustics_refractive=False
PAD=int(os.environ.get('PAD','0')); r.resolution_x,r.resolution_y=1080+2*PAD,1920; r.resolution_percentage=pct; r.film_transparent=True; r.use_persistent_data=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; r.image_settings.compression=15
r.use_motion_blur=name not in('end',); r.motion_blur_shutter=.55; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure={'hook':.35,'card':.45,'back':.25,'map':.2,'end':.3,'take':.1,'cloud':.15}[name]
if os.environ.get('NT'): r.threads_mode='FIXED'; r.threads=int(os.environ['NT'])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']
# studio-sky: deep blue below, bright sky-blue above, warm horizon
tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sp.inputs[0]); cr=nt.nodes.new('ShaderNodeValToRGB'); mp=nt.nodes.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1; mp.inputs[2].default_value=1; ax={'map':'Z','hook':'Y','card':'Y','back':'Y','end':'Y','take':'Y','cloud':'Z'}[name]; nt.links.new(sp.outputs[ax],mp.inputs[0]); nt.links.new(mp.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
e=cr.color_ramp.elements; e[0].position=.0; e[0].color=(.018,.045,.13,1); e[1].position=1.; e[1].color=(.55,.78,1.,1)
for pos,col in((.42,(.10,.22,.48,1)),(.52,(.85,.62,.40,1)),(.62,(.32,.55,.92,1))): q=e.new(pos); q.color=col
bg.inputs[1].default_value={'map':.55,'end':.95}.get(name,.85)
def sun(vec,en,col,ang=.03):
    l=bpy.data.lights.new('s','SUN'); l.energy=en; l.color=col; l.angle=ang; o=bpy.data.objects.new('s',l); o.rotation_euler=(-Vector(vec)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.sensor_fit='VERTICAL'; cam.clip_start=.001; cam.clip_end=500
if name=='map':
    s=J['sun']; sun(s,4.2,(1,.88,.70)); sun([-q for q in s],.35,(.4,.6,1.))
else:
    # shots are defined in camera space (x right, y up, z depth) -> world = (x, y, -z)
    cam.angle_y=math.radians(J['fov']); co.matrix_world=Matrix.Identity(4)
    if name=='take': sun((.55,.10,-.80),7.5,(1,.52,.22),.02); sun((-.5,.6,.5),.55,(.45,.62,1.)); sun((.1,-1,.3),.35,(1,.62,.40)); bg.inputs[1].default_value=.40
    elif name=='cloud': sun((-.45,.35,.82),5.0,(1,.96,.90)); sun((.6,-.3,-.4),.5,(.5,.72,1.)); bg.inputs[1].default_value=.75
    else: sun((-.35,.75,.55),3.4,(1,.93,.82)); sun((.8,.25,-.35),2.0,(.45,.72,1.)); sun((-.6,-.5,.4),.25,(.5,.7,1.))
flip=lambda v: Vector((v[0],v[1],-v[2])) if name!='map' else Vector(v)
root.rotation_mode='QUATERNION'; co.rotation_mode='QUATERNION'; qp=None; qc=None
for k,v in J['frames'].items():
    f=int(k); F,U=flip(v['f']).normalized(),flip(v['u']).normalized(); Y=U.cross(F).normalized(); U=F.cross(Y); M=Matrix((F,Y,U)).transposed(); q=M.to_quaternion(); 
    if qp and q.dot(qp)<0: q.negate()
    qp=q.copy(); sca=v['L']/57.; root.location=flip(v['p']); root.rotation_quaternion=q; root.scale=(sca,)*3
    root.keyframe_insert('location',frame=f); root.keyframe_insert('rotation_quaternion',frame=f); root.keyframe_insert('scale',frame=f)
    if name=='map':
        C=v['cam']; M=Matrix((Vector(C['R']),Vector(C['U']),-Vector(C['F']))).transposed(); q=M.to_quaternion()
        if qc and q.dot(qc)<0: q.negate()
        qc=q.copy(); co.location=C['C']; co.rotation_quaternion=q; cam.angle=2*math.atan(C['tanv']); co.keyframe_insert('location',frame=f); co.keyframe_insert('rotation_quaternion',frame=f); cam.keyframe_insert('lens',frame=f)
for a in bpy.data.actions:
    for fc in a.fcurves:
        for kp in fc.keyframe_points: kp.interpolation='LINEAR'
for fan in fans:
    fan.rotation_mode='XYZ'; 
    for f in (0,2000): fan.rotation_euler=(f*.9,0,0); fan.keyframe_insert('rotation_euler',frame=f)
    for fc in fan.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation='LINEAR'
ks=sorted(int(k) for k in J['frames'])[1:-1]; fr=ks if sel=='all' else (list(range(*[int(q) for q in sel.split(':')])) if ':' in sel else [int(q) for q in sel.split(',')]); out=D+name+('_w/' if PAD else '/'); os.makedirs(out,exist_ok=True); t=time.time()
def border(f):
    # screen bounding box of the aircraft over the shutter interval -> render only that
    from bpy_extras.object_utils import world_to_camera_view as w2c
    X=[];Y=[]
    for k in (-1,0,1):
        sc.frame_set(f+k)
        for x in (-29.5,-15,0,15,29.5):
            for y in (-29.5,-10,0,10,29.5):
                for z in (-6,13.5):
                    if abs(y)>11 and (x>12 or x<-24): continue
                    v=w2c(sc,co,root.matrix_world@Vector((x,y,z))); 
                    if v.z<=.02: return (0,1,0,1)
                    X.append(v.x); Y.append(v.y)
    m=.03; a=[max(0,min(X)-m),min(1,max(X)+m),max(0,min(Y)-m),min(1,max(Y)+m)]; return a if a[1]>a[0]+.004 and a[3]>a[2]+.004 else None
r.use_border=True; r.use_crop_to_border=False
for f in fr:
    bb=border(f)
    if bb is None: bb=(0,.01,0,.01)
    r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=bb
    fn=out+f'{f:04d}.png' if (sel=='all' or pct==100) else out+f'test_{f:04d}.png'
    if (sel=='all' or pct==100) and os.path.exists(fn): continue
    sc.frame_set(f); r.filepath=fn; bpy.ops.render.render(write_still=True); print('FR',f,round(time.time()-t,1),flush=True)
print('PLANE DONE',name,round(time.time()-t,1))
