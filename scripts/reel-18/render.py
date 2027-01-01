# render.py <first frame> <last frame excl> <out.mkv> : near-lossless intermediate for a range of output frames
import sys,time,subprocess; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import comp; from comp import *
a,b,out=int(sys.argv[1]),min(int(sys.argv[2]),N),sys.argv[3]
e=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-vf","scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p","-c:v","libx264","-preset","ultrafast","-crf","5","-g","15","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv","-threads","1",out],stdin=subprocess.PIPE)
S=Source(); t=time.time()
for n in range(a,b):
    e.stdin.write(compose(n,S).tobytes())
    if (n-a)%60==59: print(n,round((time.time()-t)/(n-a+1),3),"s/frame",flush=True)
S.close(); e.stdin.close(); e.wait(); print("done",a,b,round(time.time()-t),"s",flush=True)
