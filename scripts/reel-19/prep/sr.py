import torch,numpy as np,time
from spandrel import ModelLoader
from PIL import Image
torch.set_num_threads(4)
m=ModelLoader(device='cpu').load_from_file('models/RealESRGAN_x4plus.safetensors').eval()
im=np.asarray(Image.open('src/grafik.jpg').convert('RGB')).astype(np.float32)/255
H,W=im.shape[:2]; S=4; out=np.zeros((H*S,W*S,3),np.float32); T=256; P=12; t=time.time()
net=m.model.eval()
with torch.inference_mode():
    for y in range(0,H,T):
        for x in range(0,W,T):
            y0,x0=max(0,y-P),max(0,x-P); y1,x1=min(H,y+T+P),min(W,x+T+P)
            i=torch.from_numpy(im[y0:y1,x0:x1].transpose(2,0,1)[None].copy())
            o=net(i)[0].numpy().transpose(1,2,0)
            yy,xx=min(H,y+T),min(W,x+T)
            out[y*S:yy*S,x*S:xx*S]=o[(y-y0)*S:(yy-y0)*S,(x-x0)*S:(xx-x0)*S]
        print(y,round(time.time()-t,1),flush=True)
Image.fromarray((np.clip(out,0,1)*255+.5).astype(np.uint8)).save('work/grafik_x4.png')
print('done',round(time.time()-t,1))
