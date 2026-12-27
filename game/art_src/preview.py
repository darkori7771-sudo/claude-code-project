import bpy, sys, math, os
from mathutils import Vector
blend, out, spp = sys.argv[1], sys.argv[2], int(sys.argv[3]); views = eval(sys.argv[4]); W, H = (int(v) for v in (sys.argv[5] if len(sys.argv) > 5 else '800x450').split('x'))
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_denoising = True; c.max_bounces = 4; c.diffuse_bounces = 3; c.use_adaptive_sampling = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .1
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
for i, (p, t, f) in enumerate(views):
    cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(f); sc.render.filepath = f'{out}_{i}.png'; bpy.ops.render.render(write_still=True)
