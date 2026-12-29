import numpy as np, cv2, os
S='/work/avia'; PL=S+'/work/plate/'; os.makedirs(PL+'hand',exist_ok=True)
HD=np.load(PL+'landmarks.npz')['hand']; LM=np.load(PL+'lm_stab.npy'); ST=np.load(PL+'stab.npy'); CH=[[0,1,2,3,4],[0,5,6,7,8],[5,9,10,11,12],[9,13,14,15,16],[13,17,18,19,20],[0,17]]
def guided(I,p,r,eps):
    b=lambda x:cv2.blur(x,(2*r+1,2*r+1)); mI,mp=b(I),b(p); a=(b(I*p)-mI*mp)/(b(I*I)-mI*mI+eps); c=mp-a*mI; return b(a)*I+b(c)
def mask(f):
    im=cv2.imread(PL+f'fg/{f:04d}.jpg'); h,w=im.shape[:2]; y=cv2.cvtColor(im,cv2.COLOR_BGR2YCrCb); Y,Cr,Cb=[y[...,i].astype(np.float32) for i in range(3)]
    skin=((Cr>141)&(Cb<128)&(Y>70)).astype(np.uint8); lm=LM[f]; chin=lm[152]; allow=np.zeros((h,w),np.uint8); allow[1240 if f<900 else 1040:,480 if f<900 else 640:]=1
    H=HD[f]; ok=not np.isnan(H[0,0])
    neck=np.zeros((h,w),np.uint8); cv2.rectangle(neck,(0,0),(int(chin[0]+230),int(chin[1]+215)),1,-1); hull=np.zeros((h,w),np.uint8)
    if ok:
        H=H@ST[f][:,:2].T+ST[f][:,2]
        for c in CH: cv2.polylines(hull,[np.round(H[c]).astype(np.int32)],False,1,92)
        cv2.circle(hull,tuple(int(v) for v in H[8]),44,1,-1); allow&=((neck==0)|(hull>0)).astype(np.uint8)
    else: allow&=(neck==0).astype(np.uint8)
    m=skin&allow; m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((7,7),np.uint8)); n,L,st,_=cv2.connectedComponentsWithStats(m); 
    if n<2: return np.zeros((h,w),np.float32),im
    k=1+st[1:,4].argmax()
    if st[k,4]<2500: return np.zeros((h,w),np.float32),im
    m=(L==k).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((41,41),np.uint8)); cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); m[:]=0; cv2.drawContours(m,cs,-1,1,-1)
    # grabcut refinement in a band
    gc=np.where(cv2.erode(m,np.ones((17,17),np.uint8))>0,cv2.GC_FGD,np.where(cv2.dilate(m,np.ones((23,23),np.uint8))==0,cv2.GC_BGD,np.where(m>0,cv2.GC_PR_FGD,cv2.GC_PR_BGD))).astype(np.uint8)
    ys,xs=np.where(m>0); y0,x0=max(0,ys.min()-60),max(0,xs.min()-60); sub=im[y0:,x0:]; g=gc[y0:,x0:].copy(); cv2.grabCut(sub,g,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK); r=np.zeros((h,w),np.float32); r[y0:,x0:]=((g==1)|(g==3)); r=cv2.medianBlur((r*255).astype(np.uint8),7).astype(np.float32)/255
    a=guided(Y/255,r,5,1e-4); a=np.clip((a-.12)/.76,0,1)*(cv2.dilate(r,np.ones((7,7)))>0); return a,im
if __name__=='__main__':
    T=[]
    for f in list(range(427,445))+list(range(988,1008)):
        a,im=mask(f); cv2.imwrite(PL+f'hand/{f:04d}.png',(a*255+.5).astype(np.uint8)); 
        if f%2==0: o=im*a[...,None]+np.array([200,120,40])*(1-a[...,None]); q=cv2.resize(o[1150:].astype(np.uint8),(216,154)); cv2.putText(q,str(f),(5,20),0,.6,(255,255,255),2); T.append(q)
    while len(T)%9: T.append(np.zeros_like(T[0]))
    cv2.imwrite(PL+'handmasks.jpg',np.vstack([np.hstack(T[i:i+9]) for i in range(0,len(T),9)]))
    a,im=mask(433); cv2.imwrite(S+'/work/ui/hand.png',np.dstack([im,(a*255).astype(np.uint8)])[1230:,480:]); H=HD[433]@ST[433][:,:2].T+ST[433][:,2]; print('fingertip',H[8].round(1))
