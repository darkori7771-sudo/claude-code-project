"""compact source images: colour+roughness as WebP, normals and sky as full-chroma JPEG"""
import os
from PIL import Image
def save_img(im, base):
    if im.mode == 'RGBA': p = base + '.webp'; im.save(p, quality=94, method=5, exact=True)
    else: p = base + '.jpg'; im.convert('RGB').save(p, quality=96, subsampling=0, optimize=True)
    for e in ('.png', '.png.import'):
        if os.path.exists(base + e): os.remove(base + e)
    return p
