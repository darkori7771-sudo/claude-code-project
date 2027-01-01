import json,wave,numpy as np,torch,torchaudio
torch.set_num_threads(4)
from transformers import AutoProcessor, AutoModelForCTC
p='models/omni-ctc-1b'; proc=AutoProcessor.from_pretrained(p); m=AutoModelForCTC.from_pretrained(p,dtype=torch.float32).eval(); tok=proc.tokenizer
w=wave.open('work/orig_16k.wav','rb'); x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
# (spoken form for acoustic alignment) | (subtitle orthography) word by word
P=[
((0.55,2.95),"фмс сахарова то кадом рӯза кор намекунад","ФМС Сахарово то кадом рӯз кор намекунад?"),
((3.05,5.35),"ассалому алейкум ва раҳматуллоҳи баракату бародарапо","Ассалому алейкум ва раҳматуллоҳи баракотуҳ, бародар-апаҳо!"),
((5.42,10.12),"официально фмс сахарова эълон кардагие ки то ҳаштуми январа фмс кор намекунад","Официально ФМС Сахарово эълон кардагӣ, ки то 8-уми январ ФМС кор намекунад."),
((10.24,14.55),"кадоме ки патент супорданӣ бошад ё ин ки патенташ тайёр а ва мехоҳад ки получать кунад","Кадоме ки патент супорданӣ бошад, ё ин ки патенташ тайёр аст ва мехоҳад, ки получать кунад,"),
((14.70,17.78),"метавонед ки ай нуҳуми январ фмс рафта патент супоред","метавонед, ки аз 9-уми январ ФМС рафта, патент супоред,"),
((17.88,20.38),"ё ки патенти тайёршудагиро получать кунед","ё ки патенти тайёршудагиро получать кунед."),
((20.48,23.75),"ҳатман ан видеоро ба шиносотон рои кунед ки то што ҳамин видеора дида","Ҳатман ин видеоро ба шиносҳотон роҳӣ кунед, ки то что ҳамин видеоро дида,"),
((23.86,27.95),"ва то ҳаштуми январ хучона ғам натанӯ ва вақтчона беуда сарф накарда","ва то 8-уми январ худашонро ғам надиҳанду ва вақташонро беҳуда сарф накарда,"),
((28.10,29.15),"фмс нараванд","ФМС нараванд."),
((29.18,32.10),"ва баъди нуҳуми январ озод метонед ки фмс равед","Ва баъди 9-уми январ озод метавонед, ки ФМС равед."),
((32.26,34.30),"каҷойда бошен хутона эҳтиёт кунен","Куҷо бошед, худатонро эҳтиёт кунед."),
]
out=[]
for (a,b),sp,sub in P:
    inp=proc(x[int(a*16000):int(b*16000)],sampling_rate=16000,return_tensors='pt')
    with torch.no_grad(): L=torch.log_softmax(m(**inp).logits.float(),-1)
    ids=[i for i in tok(sp,add_special_tokens=False).input_ids if i!=0]
    al,sc=torchaudio.functional.forced_align(L,torch.tensor([ids]),blank=0)
    spans=torchaudio.functional.merge_tokens(al[0],sc[0].exp(),blank=0)
    fr=(b-a)/L.shape[1]; words=sp.split(' '); subs=sub.split(' ')
    assert len(spans)==len(ids),(len(spans),len(ids))
    wi=0; cur=[]; W=[]
    space=tok.convert_tokens_to_ids(' ')
    for s,i in zip(spans,ids):
        if i==space: W.append(cur); cur=[]
        else: cur.append(s)
    W.append(cur)
    assert len(W)==len(words)==len(subs),(len(W),len(words),len(subs),sp)
    for wd,sw,sps in zip(words,subs,W):
        st=a+sps[0].start*fr; en=a+sps[-1].end*fr; q=float(np.mean([s.score for s in sps]))
        out.append(dict(spoken=wd,sub=sw,start=round(st,3),end=round(en,3),score=round(q,2)))
    print(f'[{a}-{b}] '+' '.join(f"{o['sub']}<{o['start']:.2f}-{o['end']:.2f}|{o['score']}>" for o in out[-len(words):]))
json.dump(out,open('work/words.json','w'),ensure_ascii=False,indent=0)
