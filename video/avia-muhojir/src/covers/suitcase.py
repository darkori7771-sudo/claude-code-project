"""3D travel suitcase. usage: suitcase.py out.png size spp r g b yaw"""
import bpy, math, sys, time; from mathutils import Vector
out,size,spp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); col=tuple(float(v) for v in sys.argv[4:7]); yaw=float(sys.argv[7]); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def pm(nm,c,met=0,ro=.3,coat=0): m=bpy.data.materials.new(nm); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=met; b.inputs['Roughness'].default_value=ro; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.05; return m
shell=pm('shell',col,0,.28,.8); dark=pm('dark',(.012,.014,.02),0,.4,.3); metal=pm('metal',(.72,.75,.80),1,.18); rub=pm('rub',(.02,.02,.025),0,.7)
def box(x,y,z,sx,sy,sz,m,bev,seg=6): bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z)); o=bpy.context.object; o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='NONE'; [setattr(p,'use_smooth',True) for p in o.data.polygons]; return o
P=[box(0,.0675,0,.46,.125,.66,shell,.055,8),box(0,-.0675,0,.46,.125,.66,shell,.055,8),box(0,0,0,.455,.018,.655,dark,.008,3)]
for i in range(7): x=-.165+i*.055; P.append(box(x,-.129,0,.022,.016,.50,shell,.0075,5)); P.append(box(x,.129,0,.022,.016,.50,shell,.0075,5))
for sx in (-1,1):
    for sz in (-1,1): P.append(box(sx*.185,0,sz*.285,.10,.262,.10,shell,.045,8))
P+= [box(0,0,.352,.17,.030,.022,dark,.010,4),box(-.075,0,.340,.020,.034,.030,dark,.006,3),box(.075,0,.340,.020,.034,.030,dark,.006,3),box(-.095,.085,.52,.014,.014,.42,metal,.005,3),box(.095,.085,.52,.014,.014,.42,metal,.005,3),box(0,.085,.735,.235,.034,.034,dark,.014,5),box(.236,0,.05,.014,.05,.12,metal,.005,3),box(.236,0,-.16,.012,.044,.05,dark,.004,3)]
for sx in (-1,1):
    for sy in (-1,1):
        P.append(box(sx*.165,sy*.085,-.352,.050,.040,.040,dark,.010,4)); bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=.034,depth=.030,location=(sx*.165,sy*.085,-.392),rotation=(0,math.pi/2,0)); o=bpy.context.object; o.data.materials.append(rub); P.append(o)
root=bpy.data.objects.new('r',None); sc.collection.objects.link(root); [setattr(o,'parent',root) for o in P]; root.rotation_euler=(0,0,math.radians(yaw))
r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=5; r.threads_mode='FIXED'; r.threads=2; r.resolution_x=int(size*.72); r.resolution_y=size; r.film_transparent=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.5
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.45,.62,.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
def area(loc,s,en,cl,look=(0,0,0)): l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=s; l.energy=en; l.color=cl; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
area((1.6,-1.8,1.6),(1.2,1.6),70,(1,.95,.86)); area((-1.9,-1.1,.5),(.5,2.2),45,(.62,.82,1)); area((.4,1.6,1.8),(1.6,.6),50,(.8,.9,1)); area((0,-1.6,-1.2),(1.6,.5),10,(1,.8,.6))
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; co.location=(0,-2.9,.62); co.rotation_euler=(Vector((0,0,.17))-Vector(co.location)).to_track_quat('-Z','Y').to_euler(); cam.sensor_fit='VERTICAL'; cam.angle=math.radians(25)
t=time.time(); r.filepath=out; bpy.ops.render.render(write_still=True); print('FR suitcase',round(time.time()-t,1))
