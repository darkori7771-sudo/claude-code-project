"""aircraft stills for the ten covers. usage: planes.py name size spp"""
import sys; sys.path.insert(0,'/work/avia/tools')
import bpy, math, os, time
from mathutils import Vector, Matrix
n,size,spp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); O='/work/avia/cv/3d/'
V=dict(front=((.0,.07,-1.),(0,1,0),0,1.18,58,'day'), front2=((.16,.10,-.98),(0,1,0),-7,1.18,58,'gold'), below=((.26,.40,-.88),(0,1,0),-16,1.20,58,'night'), away=((.55,.50,.62),(-.1,1,-.25),-14,1.45,44,'day'), side=((.90,.24,-.36),(.02,1,-.22),-5,1.30,48,'day'), sunset=((.60,.42,-.68),(.05,1,-.45),-8,1.15,58,'gold'))
f,u,bank,dist,fov,env=V[n]; bpy.ops.wm.read_factory_settings(use_empty=True); import plane; root,fans=plane.build(lights=env=='night'); sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=4; c.glossy_bounces=3; c.diffuse_bounces=2; c.caustics_reflective=False; c.caustics_refractive=False; r.threads_mode='FIXED'; r.threads=2
r.resolution_x=r.resolution_y=size; r.resolution_percentage=100; r.film_transparent=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=dict(day=.50,gold=.45,night=.70)[env]
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sp.inputs[0]); cr=nt.nodes.new('ShaderNodeValToRGB'); mp=nt.nodes.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1; mp.inputs[2].default_value=1; nt.links.new(sp.outputs['Y'],mp.inputs[0]); nt.links.new(mp.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
R=dict(day=[(0,(.36,.48,.66)),(.30,(.55,.68,.86)),(.47,(.78,.86,.96)),(.52,(1.,.90,.72)),(.60,(.36,.60,.98)),(.78,(.09,.28,.80)),(1,(.03,.12,.46))],gold=[(0,(.20,.12,.16)),(.35,(.62,.34,.20)),(.47,(1.,.62,.26)),(.52,(1.3,.86,.42)),(.62,(.72,.46,.36)),(.80,(.24,.26,.44)),(1,(.10,.14,.32))],night=[(0,(.05,.035,.03)),(.38,(.22,.11,.04)),(.47,(.95,.46,.14)),(.52,(.60,.30,.14)),(.60,(.07,.09,.16)),(.80,(.02,.035,.08)),(1,(.01,.02,.05))])[env]
e=cr.color_ramp.elements; e[0].position=R[0][0]; e[0].color=(*R[0][1],1); e[1].position=1.; e[1].color=(*R[-1][1],1)
for p_,q_ in R[1:-1]: x=e.new(p_); x.color=(*q_,1)
bg.inputs[1].default_value=dict(day=.55,gold=.75,night=.85)[env]
def sun(vec,en,col,ang=.03):
    l=bpy.data.lights.new('s','SUN'); l.energy=en; l.color=col; l.angle=ang; o=bpy.data.objects.new('s',l); o.rotation_euler=(-Vector(vec)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
if env=='day': sun((.55,.70,.45),5.2,(1,.92,.78)); sun((-.8,.1,.2),.5,(.45,.70,1.))
elif env=='gold': sun((-.75,.35,.35),5.5,(1,.66,.32)); sun((.8,.4,.2),1.4,(.55,.62,1.))
else: sun((.9,.25,-.30),3.6,(1,.55,.22)); sun((-.85,.35,-.05),1.6,(.30,.55,1.)); sun((0,-1,.4),.5,(1,.62,.35))
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.clip_start=.01; cam.clip_end=900; co.matrix_world=Matrix.Identity(4); root.rotation_mode='QUATERNION'; cam.angle=math.radians(fov); fl=lambda v: Vector((v[0],v[1],-v[2])); F=fl(f).normalized(); U=fl(u); Y=U.cross(F).normalized(); U=F.cross(Y); Q=Matrix.Rotation(math.radians(bank),3,F); Y=Q@Y; U=Q@U; root.rotation_quaternion=Matrix((F,Y,U)).transposed().to_quaternion(); root.scale=(1/57.,)*3; root.location=Vector((0,0,-dist))
for k,fan in enumerate(fans): fan.rotation_mode='XYZ'; fan.rotation_euler=(.3*k,0,0)
t=time.time(); r.filepath=O+n+'.png'; bpy.ops.render.render(write_still=True); print('FR',n,round(time.time()-t,1),flush=True)
