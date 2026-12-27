"""list one-line blocks that are wrongly continued on a deeper line"""
import re,sys,glob
for f in sorted(glob.glob('scripts/*.gd')):
    L=open(f).read().split('\n')
    for i,l in enumerate(L[:-1]):
        s=l.strip()
        if not s or s.startswith('#') or s.startswith('"""'): continue
        ind=len(l)-len(l.lstrip('\t')); j=i+1
        while j<len(L) and not L[j].strip(): j+=1
        if j>=len(L): continue
        n=L[j]; ni=len(n)-len(n.lstrip('\t'))
        if ni>ind and not re.sub(r'\s+#.*$','',s).endswith((':','(','[','{',',')): print(f'{f}:{i+1}: {s[:150]}\n      -> {n.strip()[:110]}')
