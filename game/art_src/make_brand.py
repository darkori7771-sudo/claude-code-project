"""logo, splash, white weapon silhouettes, icon layers"""
import math, os, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); F = R + '/assets/fonts/head_it.ttf'
def star(c, a, b, n=8, r=0): return [(c[0] + (a if i % 2 == 0 else b) * math.cos(math.pi * i / n + r), c[1] + (a if i % 2 == 0 else b) * math.sin(math.pi * i / n + r)) for i in range(2 * n)]
def logo(w, h, s, sub=True):
    im = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = (w, h); f = ImageFont.truetype(F, s * 2)
    d.polygon(star((w, h * .92), h * .92, h * .74, r=math.pi / 8), fill=(20, 120, 126, 60)); d.polygon(star((w, h * .92), h * .70, h * .56), fill=(20, 140, 146, 60)); d.text((c[0] + 6, h * .92 + 8), 'ZARBA', (0, 0, 0, 170), font=f, anchor='mm'); d.text((c[0], h * .92), 'ZARBA', (240, 246, 250, 255), font=f, anchor='mm'); b = d.textbbox((c[0], h * .92), 'ZARBA', font=f, anchor='mm'); y = b[3] + s * .22; d.polygon([(b[0] + 30, y), (b[2], y), (b[2] - 30, y + s * .15), (b[0], y + s * .15)], fill=(255, 178, 56, 255)); return im.resize((w, h), Image.LANCZOS)
logo(900, 460, 150).save(R + '/assets/splash.png')
for p in glob.glob(R + '/assets/ui/w_*.png'):
    if p.endswith('_s.png'): continue
    a = Image.open(p).convert('RGBA').getchannel('A'); a = a.resize((a.width // 2, a.height // 2), Image.LANCZOS); o = Image.new('RGBA', a.size, (255, 255, 255, 0)); o.putalpha(a); o.save(p[:-4] + '_s.png')
def icons(fg_path):
    N = 432; bg = Image.new('RGB', (N * 2, N * 2), (9, 17, 26)); d = ImageDraw.Draw(bg, 'RGBA')
    for i in range(N * 2): t = i / (N * 2); d.line([(0, i), (N * 2, i)], fill=(int(16 + 20 * t), int(64 + 40 * (1 - t)), int(74 + 36 * (1 - t)), 255))
    c = (N, N); d.polygon(star(c, N * 1.02, N * .82, r=math.pi / 8), fill=(255, 178, 56, 40)); d.polygon(star(c, N * .74, N * .59), fill=(255, 178, 56, 235)); d.polygon(star(c, N * .68, N * .54), fill=(10, 30, 42, 255)); d.polygon(star(c, N * .60, N * .475, r=math.pi / 8), fill=(20, 126, 132, 255)); bg = bg.resize((N, N), Image.LANCZOS); bg.save(R + '/assets/icon_bg.png')
    fg = Image.open(fg_path).convert('RGBA'); fg.resize((N, N), Image.LANCZOS).save(R + '/assets/icon_fg.png'); full = bg.convert('RGBA'); full.alpha_composite(fg.resize((N, N), Image.LANCZOS)); m = 54; sq = full.crop((m, m, N - m, N - m)); mask = Image.new('L', (1024, 1024), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, 1023, 1023], 220, fill=255); q = sq.resize((1024, 1024), Image.LANCZOS); q.putalpha(mask); q.resize((512, 512), Image.LANCZOS).save(R + '/icon.png'); q.resize((192, 192), Image.LANCZOS).save(R + '/assets/icon_192.png')
import sys
if len(sys.argv) > 1: icons(sys.argv[1])
print('brand ok')
