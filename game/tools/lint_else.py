"""find else/elif lines that attach to a nested one-line `if` instead of the intended one"""
import re, glob, sys
def strip(s):                      # remove strings and bracket contents
    s = re.sub(r'"(\\.|[^"\\])*"', '""', s); o = ''; d = 0
    for c in s:
        if c in '([{': d += 1
        elif c in ')]}': d -= 1
        elif d == 0: o += c
    return o
n = 0
for f in sorted(glob.glob('scripts/*.gd') + glob.glob('tools/*.gd')):
    L = open(f).read().split('\n')
    for i, l in enumerate(L):
        t = l.strip()
        if not re.match(r'(else|elif)\b', t): continue
        ind = len(l) - len(l.lstrip('\t')); j = i - 1
        while j >= 0 and not L[j].strip(): j -= 1
        p = L[j]
        if len(p) - len(p.lstrip('\t')) != ind: continue
        ifs = re.findall(r'(?:^|;|:)\s*(?:if|elif|for|while)\b[^:;]*:(?!=)', strip(p.strip()))
        if len(ifs) > 1: n += 1; print(f'{f}:{i+1}\n   prev: {p.strip()[:190]}\n   this: {t[:110]}')
print('suspicious:', n); sys.exit(1 if n else 0)
