import requests,re,sys,os,json
from concurrent.futures import ThreadPoolExecutor
B='https://huggingface.co/datasets/MatrixTeam/PexelsEvents/resolve/main/videos/pexels_events_videos_%05d_of_00098.tar'; D='/work/avia/in/broll/'
ses=requests.Session()
def rng(u,a,b):
    for k in range(3):
        try: r=ses.get(u,headers={'Range':f'bytes={a}-{b}'},timeout=60); r.raise_for_status(); return r.content,int(r.headers['Content-Range'].split('/')[1])
        except Exception as e: err=e
    raise err
def parse(h): return h[:100].split(b'\0')[0].decode(errors='replace'),int(h[124:136].split(b'\0')[0].strip() or b'0',8)
def headers_in(buf,base):
    """all ustar headers in a chunk whose start is 512-aligned"""
    out=[]
    for k in range(0,len(buf)-511,512):
        if buf[k+257:k+262]==b'ustar': 
            try: n,s=parse(buf[k:k+512]); out.append((base+k,n,s))
            except Exception: pass
    return out
def firsts():
    def f(i): b,t=rng(B%i,0,4095); h=[x for x in headers_in(b,0) if x[1].endswith('.mp4')]; return i,(h[0][1] if h else headers_in(b,0)),t
    with ThreadPoolExecutor(12) as ex: return list(ex.map(f,range(1,99)))
if __name__=='__main__':
    F=firsts(); json.dump(F,open(D+'evfirst.json','w')); print(F[:6],F[-3:])
