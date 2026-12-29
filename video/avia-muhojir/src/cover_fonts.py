import glob, os, sys; from fontTools.ttLib import TTFont; from fontTools.varLib import instancer; from fontTools.merge import Merger
S='/work/avia'; R=S+'/cover/fonts/raw/'; O=S+'/fonts/'
def conv(src,out,axes=None):
    f=TTFont(src); f.flavor=None
    if axes and 'fvar' in f: f=instancer.instantiateVariableFont(f,{k:v for k,v in axes.items() if k in [a.axisTag for a in f['fvar'].axes]})
    f.save(O+out); c=f.getBestCmap(); return {ch:(ord(ch) in c) for ch in 'БИЛЕТАРЗОНҶҶКСЯ?'}
def ax(p): f=TTFont(p); return {a.axisTag:(a.minValue,a.maxValue) for a in f['fvar'].axes} if 'fvar' in f else {}
T=[('sofia-sans-extra-condensed-6.0.0/files/sofia-sans-extra-condensed-cyrillic-wght-normal.woff2','cv_sofia.ttf',dict(wght=1000)),('fira-sans-extra-condensed-6.0.1/files/fira-sans-extra-condensed-cyrillic-900-normal.woff2','cv_fira.ttf',None),('oswald-6.0.1/files/oswald-cyrillic-wght-normal.woff2','cv_oswald.ttf',dict(wght=700)),('roboto-flex-6.0.1/files/roboto-flex-cyrillic-full-normal.woff2','cv_rflex.ttf',None)]
for s,o,a in T:
    A=ax(R+s); print(o,A)
    if o=='cv_rflex.ttf': a={k:(v[0]+v[1])/2 for k,v in A.items()}; f=TTFont(R+s); a={x.axisTag:x.defaultValue for x in f['fvar'].axes}; a.update(wght=1000,wdth=50,opsz=144)
    if o=='cv_sofia.ttf': a=dict(wght=A['wght'][1])
    print('   ',''.join(k if v else '('+k+'-)' for k,v in conv(R+s,o,a).items()))
for w,n in ((62.5,'cv_noto62'),(75,'cv_noto75'),(87.5,'cv_noto87')):
    f=TTFont(O+'NotoSansDisplay.ttf'); print(n,{a.axisTag:(a.minValue,a.maxValue) for a in f['fvar'].axes}); f=instancer.instantiateVariableFont(f,dict(wght=900,wdth=w)); f.save(O+n+'.ttf')
f=TTFont(O+'Unbounded.ttf'); print({a.axisTag:(a.minValue,a.maxValue) for a in f['fvar'].axes}); instancer.instantiateVariableFont(f,dict(wght=900)).save(O+'cv_unb.ttf')
f=TTFont(O+'Rubik.ttf'); instancer.instantiateVariableFont(f,dict(wght=900)).save(O+'cv_rubik.ttf')
