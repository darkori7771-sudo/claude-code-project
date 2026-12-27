"""write import settings before the first engine import"""
import glob, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
T = '''[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://{src}"

[params]

compress/mode={mode}
compress/high_quality={hq}
compress/lossy_quality=0.82
compress/hdr_compression=1
compress/normal_map={nm}
compress/channel_pack=0
mipmaps/generate={mip}
mipmaps/limit=-1
roughness/mode=0
process/fix_alpha_border=false
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit={lim}
detect_3d/compress_to=0
'''
def put(path, txt):
    # rewrite only when a setting really changes, otherwise the engine would reimport everything
    if os.path.exists(path):
        old = open(path).read(); par = [l for l in txt.split('[params]')[1].split('\n') if '=' in l]
        if all(l in old for l in par): return
    open(path, 'w').write(txt)
def tex(rel, mode=2, hq='true', mip='true', nm=2, lim=0):
    p = os.path.join(ROOT, rel); put(p + '.import', T.format(src=rel, mode=mode, hq=hq, mip=mip, nm=nm, lim=lim))
SMALL = ('metal_', 'concrete_', 'carpet_n', 'dome_n', 'burlap_', 'noise', 'items')
for f in [q for e in ('png', 'webp', 'jpg') for q in glob.glob(ROOT + '/assets/tex/*.' + e)]: r = os.path.relpath(f, ROOT); tex(r, lim=512 if os.path.basename(f).startswith(SMALL) else 0)
for f in glob.glob(ROOT + '/assets/map/lm?.webp'): tex(os.path.relpath(f, ROOT), mip='false')
for f in glob.glob(ROOT + '/assets/map/probe.png') + glob.glob(ROOT + '/assets/map/surf.png'): tex(os.path.relpath(f, ROOT), mode=0, mip='false')
LIM = {'w_barq_n': 1024, 'w_sher_n': 1024, 'w_mor_n': 1024, 'w_tufon_n': 1024, 'w_uqob_n': 1024, 'soldier_a_n': 1024, 'soldier_b_n': 1024}         # relief needs less detail than colour. Only powers of two: phones that must unpack ASTC in software cannot handle other sizes
for f in [q for e in ('png', 'webp', 'jpg') for q in glob.glob(ROOT + '/assets/models/*.' + e)]: b = os.path.basename(f); tex(os.path.relpath(f, ROOT), lim=LIM.get(os.path.splitext(b)[0], 0 if not b.startswith('items') else 1024))
for f in glob.glob(ROOT + '/assets/*.png') + [ROOT + '/icon.png']: tex(os.path.relpath(f, ROOT), mode=0, hq='false', mip='false')
for f in glob.glob(ROOT + '/assets/ui/*.png'): tex(os.path.relpath(f, ROOT), mode=0, hq='false', mip='true')
S = '''[remap]

importer="scene"
importer_version=1
type="PackedScene"

[deps]

source_file="res://{src}"

[params]

nodes/root_type=""
nodes/root_name=""
nodes/apply_root_scale=true
nodes/root_scale=1.0
nodes/import_as_skeleton_bones=false
meshes/ensure_tangents=true
meshes/generate_lods={lod}
meshes/create_shadow_meshes={sh}
meshes/light_baking=0
meshes/lightmap_texel_size=0.2
meshes/force_disable_compression=false
skins/use_named_skins=true
animation/import=true
animation/fps=30
animation/trimming=false
animation/remove_immutable_tracks=true
gltf/naming_version=2
gltf/embedded_image_handling=1
'''
for f in glob.glob(ROOT + '/assets/map/*.glb') + glob.glob(ROOT + '/assets/models/*.glb'):
    r = os.path.relpath(f, ROOT); put(f + '.import', S.format(src=r, lod='false' if 'map' in r or 'vm_' in r else 'true', sh='false' if 'map' in r else 'true'))
print('import settings ok')
