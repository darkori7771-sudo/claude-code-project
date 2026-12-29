"""Airliner stills for the cover. Camera space: x right, y up, z depth. usage: cplane.py out_prefix size spp name[,name...]"""
import sys; sys.path.insert(0,'/work/avia/tools')
import bpy, math, os, time
from mathutils import Vector, Matrix
pre,size,spp,sel=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4].split(',')
# name: forward, up hint, bank deg, distance (in lengths), fov, sun direction (towards the light)
V=dict(
 a=((.55,.24,-.80),(0,1,0),-14,1.55,42),  b=((-.55,.20,-.81),(0,1,0),14,1.55,42),
 c=((.80,.36,-.48),(0,1,0),-10,1.55,42),  d=((.72,.42,-.55),(-.1,1,.15),-24,1.45,46),
 e=((.45,.30,-.84),(0,1,0),-22,1.35,50),  f=((.30,.22,-.93),(0,1,0),-16,1.40,48),
 g=((.62,.52,-.58),(-.25,1,.1),-8,1.45,46), h=((-.42,.26,-.87),(0,1,0),20,1.40,48),
 i=((.70,.30,-.64),(.1,1,-.55),-18,1.45,46), j=((.50,.10,-.86),(.1,1,-.60),-20,1.40,48),
 m=((.58,.46,-.67),(.05,1,-.45),-6,1.12,60), n=((.52,.42,-.74),(.05,1,-.55),-12,1.08,62), o=((.62,.40,-.67),(.10,1,-.75),-14,1.12,60), p=((.50,.50,-.70),(-.05,1,-.35),0,1.10,62),
 q=((.55,.36,-.75),(.15,1,-.85),-22,1.10,62), r=((.66,.50,-.56),(.0,1,-.60),-10,1.10,60), s=((.44,.40,-.80),(.10,1,-.70),-18,1.06,64), t=((.56,.52,-.64),(.15,1,-.95),-16,1.10,62),
 k=((.86,.42,.28),(0,1,0),-12,1.45,44), l=((.60,.62,.50),(-.2,1,-.2),-10,1.45,44))
bpy.ops.wm.read_factory_settings(use_empty=True); import plane
root,fans=plane.build(lights=False); sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02 if spp>60 else .06; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=4; c.glossy_bounces=3; c.diffuse_bounces=2; c.caustics_reflective=False; c.caustics_refractive=False
r.resolution_x=r.resolution_y=size; r.resolution_percentage=100; r.film_transparent=True; r.use_persistent_data=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; r.use_motion_blur=False
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.42
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sp.inputs[0]); cr=nt.nodes.new('ShaderNodeValToRGB'); mp=nt.nodes.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1; mp.inputs[2].default_value=1; nt.links.new(sp.outputs['Y'],mp.inputs[0]); nt.links.new(mp.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
# white cloud deck below, warm horizon, deep blue above: what a jet reflects at cruise
e=cr.color_ramp.elements; e[0].position=0.; e[0].color=(.50,.60,.74,1); e[1].position=1.; e[1].color=(.045,.16,.52,1)
for pos,col in((.30,(.66,.76,.90,1)),(.47,(.80,.86,.95,1)),(.52,(1.,.86,.62,1)),(.60,(.42,.66,1.,1)),(.78,(.12,.34,.86,1))): q=e.new(pos); q.color=col
bg.inputs[1].default_value=.62
def sun(vec,en,col,ang=.03):
    l=bpy.data.lights.new('s','SUN'); l.energy=en; l.color=col; l.angle=ang; o=bpy.data.objects.new('s',l); o.rotation_euler=(-Vector(vec)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
sun((.62,.62,.48),4.3,(1,.90,.74)); sun((-.8,.15,.1),.55,(.45,.70,1.))
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.clip_start=.01; cam.clip_end=900; co.matrix_world=Matrix.Identity(4); root.rotation_mode='QUATERNION'
fl=lambda v: Vector((v[0],v[1],-v[2])); t=time.time()
for n in sel:
    f,u,bank,dist,fov=V[n]; cam.angle=math.radians(fov); F=fl(f).normalized(); U=fl(u); Y=U.cross(F).normalized(); U=F.cross(Y); R=Matrix.Rotation(math.radians(bank),3,F); Y=R@Y; U=R@U; M=Matrix((F,Y,U)).transposed(); root.rotation_quaternion=M.to_quaternion(); root.scale=(1/57.,)*3; root.location=Vector((0,0,-dist))
    for k,fan in enumerate(fans): fan.rotation_mode='XYZ'; fan.rotation_euler=(.3*k,0,0)
    r.filepath=f'{pre}{n}.png'; bpy.ops.render.render(write_still=True); print('FR',n,round(time.time()-t,1),flush=True)
