import pandas as pd,sys,requests,os
from concurrent.futures import ThreadPoolExecutor
D='/work/avia/in/broll/'; m=pd.read_parquet(D+'manifest.parquet'); B='https://huggingface.co/datasets/zengxianyu/open-sora-pexels-subset/resolve/main/videos/'
def rng(u,a,b): 
    r=requests.get(u,headers={'Range':f'bytes={a}-{b}'},timeout=120); r.raise_for_status(); return r.content
def get(v):
    r=m[m.video_id==v].iloc[0]; sh=m[m.shard==r.shard].reset_index(drop=True); fn=D+f'clips/{v}.mp4'
    if os.path.exists(fn): return v,'have'
    off=0
    for i,x in sh.iterrows():
        if x.video_id==v: break
        off+=512+(int(x.video_size_bytes)+511)//512*512
    u=B+r.shard; h=rng(u,off,off+511); name=h[:100].split(b'\0')[0].decode(errors='replace'); 
    if v not in name:   # walk headers
        off=0
        while True:
            h=rng(u,off,off+511); name=h[:100].split(b'\0')[0].decode(errors='replace'); sz=int(h[124:136].split(b'\0')[0].strip() or b'0',8)
            if v in name or not name: break
            off+=512+(sz+511)//512*512
    sz=int(h[124:136].split(b'\0')[0].strip(),8); open(fn,'wb').write(rng(u,off+512,off+512+sz-1)); return v,name,sz
os.makedirs(D+'clips',exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(lambda v:(lambda: get(v))() ,sys.argv[1:]): print(r)
