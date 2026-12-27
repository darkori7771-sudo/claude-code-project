"""find else/elif lines that would bind to a nested one-line if"""
import re,glob
def strip(s):                      # remove strings and bracket contents
    s=re.sub(r'"(\\.|[^"\\])*"','""',s); o='';d=0
    for c in s:
        if c in '([{': d+=1
        elif c in ')]}': d-=1
        elif d==0: o+=c
    return o
for f in sorted(glob.glob('scripts/*.gd')):
    L=open(f).read().split('\n')
    for i,l in enumerate(L):
        t=l.strip()
        if not re.match(r'(else|elif)\b',t): continue
        ind=len(l)-len(l.lstrip('\t')); j=i-1
        while j>=0 and not L[j].strip(): j-=1
        p=L[j]; pi=len(p)-len(p.lstrip('\t')); q=strip(p.strip())
        if pi==ind:
            m=re.match(r'(if|elif|else)\b[^:]*:(.*)$',q)
            if m and re.search(r'(^|;|:)\s*(if|elif)\b[^:;]*:(?!=)',m.group(2)): print(f'{f}:{i+1}: prev: {p.strip()[:170]}\n        this: {t[:90]}')
