import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2
from colour import *
n=65; g=np.linspace(0,1,n); B,G,R=np.meshgrid(g,g,g,indexing='ij')   # blue slowest, red fastest
o=final_look(np.stack([R,G,B],-1).reshape(-1,3).astype(np.float64))
with open('work/look.cube','w') as f:
    f.write(f'LUT_3D_SIZE {n}\n'); f.write('\n'.join('%.6f %.6f %.6f'%tuple(x) for x in o)); f.write('\n')
print('lut ok',o.min(),o.max())
