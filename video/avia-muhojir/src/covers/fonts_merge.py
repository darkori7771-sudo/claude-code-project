import glob; from fontTools.ttLib import TTFont; from fontTools.varLib import instancer; from fontTools.merge import Merger
S='/work/avia'; R=S+'/cover/fonts/raw/'; O=S+'/fonts/'; T=S+'/cv/tmpf'; import os; os.makedirs(T,exist_ok=True)
for n,d,pat,ax in (('cv_oswald','oswald-6.0.1','oswald-%s-wght-normal.woff2',dict(wght=700)),('cv_fira','fira-sans-extra-condensed-6.0.1','fira-sans-extra-condensed-%s-900-normal.woff2',None),('cv_firai','fira-sans-extra-condensed-6.0.1','fira-sans-extra-condensed-%s-900-italic.woff2',None)):
    P=[]
    for s in ('cyrillic','cyrillic-ext','latin'):
        f=TTFont(R+f'{d}/files/'+pat%s); f.flavor=None
        if ax and 'fvar' in f: f=instancer.instantiateVariableFont(f,ax)
        for t in ('GSUB','GPOS','GDEF','STAT','HVAR','MVAR','avar','DSIG','meta'):
            if t in f and t!='GPOS': del f[t]
        p=f'{T}/{n}_{s}.ttf'; f.save(p); P.append(p)
    m=Merger().merge(P); m.save(O+n+'.ttf'); c=TTFont(O+n+'.ttf').getBestCmap(); print(n,''.join(ch if ord(ch) in c else f'({ch}-)' for ch in 'БИЛЕТҶҲҚӮӢҒЁ?!-– 0'))
