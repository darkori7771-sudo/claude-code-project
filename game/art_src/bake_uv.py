"""Join lightmapped materials into two atlases, unwrap UV2 and report density"""
import bpy, sys, math, time
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); VERT = {'plain', 'burlap', 'metal'}; SKIP = {'leaves', 'water', 'emit', 'world-colonly', 'occ', 'probe'}
obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in SKIP and o.name not in VERT]
def sel(l): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in l]; bpy.context.view_layer.objects.active = l[0]
sel(obs); bpy.ops.object.join(); J = bpy.context.view_layer.objects.active; J.name = 'static'
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
me = J.data
for p in me.polygons: p.select = p.center.x > .35
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
A = J; B = [o for o in bpy.context.selected_objects if o != J][0]; A.name = 'lmW'; B.name = 'lmE'
for o in (A, B):
    t = time.time(); ar = sum(p.area for p in o.data.polygons); uv = o.data.uv_layers.new(name='LM'); o.data.uv_layers.active = uv; sel([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=False, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='ADD', margin=.0012, shape_method='AABB', merge_overlap=False)
    bpy.ops.object.mode_set(mode='OBJECT'); ua = 0
    d = o.data.uv_layers['LM'].data
    for p in o.data.polygons:
        q = [d[i].uv for i in p.loop_indices]; ua += abs(sum(q[i].x * q[(i + 1) % len(q)].y - q[(i + 1) % len(q)].x * q[i].y for i in range(len(q)))) / 2
    print(f'{o.name}: {len(o.data.polygons)} faces, area {ar:.0f} m2, uv use {ua*100:.0f}%, density {math.sqrt(ua/ar)*2048:.1f} px/m @2048, {time.time()-t:.1f}s'); o.data.uv_layers.active = o.data.uv_layers['UVMap']; o.data.uv_layers['UVMap'].active_render = True
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
