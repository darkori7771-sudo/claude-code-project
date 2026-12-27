"""Cycles light baking. args: in.blend out_dir size samples pass(es) objects"""
import bpy, sys, os, time
import numpy as np
blend, out, size, spp, passes, names = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5].split(','), sys.argv[6].split(',')
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = False; c.max_bounces = 6; c.diffuse_bounces = 5; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
if len(sys.argv) > 7: sc.render.threads_mode = 'FIXED'; sc.render.threads = int(sys.argv[7])
sun = bpy.data.objects['sun']; bg = sc.world.node_tree.nodes['Background']; lamps = [o for o in bpy.data.objects if o.name.startswith('lamp')]; xl = [o for o in bpy.data.objects if o.name.startswith('xlamp')]; em = bpy.data.materials['emit'].node_tree.nodes['Principled BSDF']; os.makedirs(out, exist_ok=True); W0 = bg.inputs[1].default_value
def setup(p):
    s = p != 'sky'; sun.hide_render = p in ('sky', 'xlamp'); bg.inputs[1].default_value = 0 if s else W0; em.inputs['Emission Strength'].default_value = 0 if s else 6
    for l in lamps: l.hide_render = s
    for l in xl: l.hide_render = p != 'xlamp'
for n in names:
    o = bpy.data.objects[n]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    vert = 'LM' not in o.data.uv_layers
    if not vert: o.data.uv_layers.active = o.data.uv_layers['LM']
    for p in passes:
        setup(p); t = time.time(); f = {'DIRECT', 'INDIRECT'} if p in ('sky', 'xlamp') else ({'INDIRECT'} if p == 'sunind' else {'DIRECT'}); c.samples = max(8, spp // 4) if p == 'sundir' else spp
        if vert:
            a = o.data.color_attributes.get('B') or o.data.color_attributes.new('B', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = a
            bpy.ops.object.bake(type='DIFFUSE', pass_filter=f, target='VERTEX_COLORS'); r = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', r); np.save(f'{out}/{n}_{p}.npy', r.reshape(-1, 4)[:, :3])
        else:
            im = bpy.data.images.new(f'{n}_{p}', size, size, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'
            for m in o.data.materials:
                nt = m.node_tree; k = nt.nodes.get('BK') or nt.nodes.new('ShaderNodeTexImage'); k.name = 'BK'; k.image = im; nt.nodes.active = k
            bpy.ops.object.bake(type='DIFFUSE', pass_filter=f, margin=6, margin_type='EXTEND', use_clear=True, target='IMAGE_TEXTURES'); r = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(r); np.save(f'{out}/{n}_{p}.npy', r.reshape(size, size, 4)); bpy.data.images.remove(im)
        print('BAKED', n, p, f'{time.time()-t:.1f}s mean {np.nanmean(r):.3f} max {np.nanmax(r):.2f}', flush=True)
