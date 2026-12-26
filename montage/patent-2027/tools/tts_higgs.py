# The author's own voice (cloned from this very recording, at the author's request) reads the corrected FNS statement.
# Higgs TTS 3 (Boson AI, Creator Use Grant). Prompt: <|tts|> <|ref_text|>txt<|ref_audio|>codes ... <|text|>txt<|audio|>
import torch, json, sys, time, os, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from safetensors import safe_open
from transformers import Qwen3Config, Qwen3Model, AutoTokenizer, HiggsAudioV2TokenizerModel
from transformers.models.qwen3.modeling_qwen3 import Qwen3RotaryEmbedding
from transformers.cache_utils import DynamicCache
M="models/higgs3"; N,V,BOC,EOC=8,1026,1024,1025
torch.set_num_threads(4); torch.set_grad_enabled(False)
def load():
    t=time.time(); cj=json.load(open(M+"/config.json"))["text_config"]; c=Qwen3Config(**{k:v for k,v in cj.items() if k not in("architectures","_name_or_path","model_type","dtype")}); c._attn_implementation="sdpa"
    with torch.device("meta"): m=Qwen3Model(c)
    f=safe_open(M+"/model.safetensors","pt"); sd={k[5:]:f.get_tensor(k) for k in f.keys() if k.startswith("body.")}; sd["embed_tokens.weight"]=f.get_tensor("tied.embedding.text_embedding.weight")
    print(m.load_state_dict(sd,strict=False,assign=True)); m.rotary_emb=Qwen3RotaryEmbedding(config=c); m.eval()
    ae=f.get_tensor("tied.embedding.modality_embeddings.0.embedding.weight"); hd=f.get_tensor("tied.head.modality_heads.0.weight"); print("tied head equal:",torch.equal(ae,hd))
    tok=AutoTokenizer.from_pretrained(M); print("loaded %.1fs"%(time.time()-t)); return m,ae,hd,tok
def codec(): return HiggsAudioV2TokenizerModel.from_pretrained("models/higgs_tok",dtype=torch.float32).eval()
def delay(c):
    T=c.shape[0]; d=torch.full((T+N-1,N),EOC,dtype=torch.long)
    for k in range(N): d[:k,k]=BOC; d[k:k+T,k]=c[:,k]
    return d
def aemb(ae,codes): return ae[(codes+torch.arange(N)*V)].float().sum(-2).to(ae.dtype)
def prompt(m,ae,tok,refs,text):
    sp=lambda s: tok.convert_tokens_to_ids(s); E=lambda ids: m.embed_tokens(torch.tensor(ids)); P=[E([sp("<|tts|>")])]
    for t,c in refs: P+= [E([sp("<|ref_text|>")]+tok.encode(t,add_special_tokens=False)+[sp("<|ref_audio|>")]),aemb(ae,delay(c))]
    P.append(E([sp("<|text|>")]+tok.encode(text,add_special_tokens=False)+[sp("<|audio|>")])); return torch.cat(P)[None]
def generate(m,ae,hd,emb,B=6,temp=.8,top_k=50,top_p=.95,seed=0,maxf=500):
    g=torch.Generator().manual_seed(seed); cache=DynamicCache(); t0=time.time()
    h=m(inputs_embeds=emb,past_key_values=cache,use_cache=True).last_hidden_state[:,-1]; cache.batch_repeat_interleave(B); h=h.repeat(B,1); print("prefill %d tok %.1fs"%(emb.shape[1],time.time()-t0),flush=True)
    rows=[[] for _ in range(B)]; dc=0; cd=[None]*B; done=[False]*B; t0=time.time()
    for step in range(maxf):
        lg=torch.nn.functional.linear(h,hd).float().view(B,N,V)/temp
        kth=lg.topk(top_k,-1).values[...,-1:]; lg=lg.masked_fill(lg<kth,-1e9); p=lg.softmax(-1)
        if top_p<1: s,i=p.sort(-1,descending=True); keep=(s.cumsum(-1)-s)<top_p; p=torch.zeros_like(p).scatter(-1,i,s*keep); p=p/p.sum(-1,keepdim=True)
        c=torch.multinomial(p.view(-1,V),1,generator=g).view(B,N)
        if dc<N:
            if dc+1<N: c[:,dc+1:]=BOC
        for b in range(B):
            if done[b]: continue
            if dc>=N:
                if cd[b] is not None:
                    cd[b]-=1
                    if cd[b]<=0: done[b]=True
                elif int(c[b,0])==EOC: cd[b]=N-2
            rows[b].append(c[b].clone())
        dc+=1
        if all(done): break
        h=m(inputs_embeds=aemb(ae,c)[:,None],past_key_values=cache,use_cache=True).last_hidden_state[:,-1]
    print("gen %d steps %.1fs"%(step+1,time.time()-t0),flush=True); out=[]
    for r in rows:
        d=torch.stack(r); T=d.shape[0]-N+1; out.append(torch.stack([d[k:k+T,k] for k in range(N)],1).clamp(max=1023) if T>0 else None)
    return out
def dec(cd,c): return cd.decode(c.T[None]).audio_values.reshape(-1).float().numpy()
def refcodes(cd,x,sr):
    g=np.gcd(int(sr),24000); y=resample_poly(x,24000//g,int(sr)//g).astype(np.float32); y=y/np.abs(y).max()*.7; return cd.encode(torch.from_numpy(y)[None,None]).audio_codes[0].T.long()
REF={ # start, end, what is really said
"S3":(13.80,28.50,"ФНС-и Россия аз бисту дуюми январи соли ду ҳазору ҳаждаҳ як қонунро қабул карданд, ки ҳар як муҳоҷире, ки тибқи патент дар Федератсияи Россия кор мекунанд, пешакӣ суммаи патентро месупоранд, ва баъди соли нав агар нархи патент қимат шавад, дигар доплата намекунанд."),
"S2":(7.02,13.66,"Мувофиқи статьяи сенздаҳ точка се, пункти панҷ, саду понздаҳ федеральный закон, суммаи патентро пешакӣ супоридан мумкинай."),
"S1":(0.02,6.95,"Баъди соли нав нархи патент қимат мешавад, ва то пеш аз соли нав мо суммаи патентро супорем, ва баъди соли нав доплата месупорем, ё ки не?"),
"S4":(28.80,35.95,"Аллакай бисёрҳо медонанд, ки аз якуми январи ду ҳазору бисту ҳафт нархи патент қимат мешавад, ва барои сари ҳар як фарзанде, ки то ҳаждаҳсола аст.")}
TEXT="дар мактуби худ фаҳмондааст, ки дар ҳолати зикршуда барои моҳҳои пешакӣ супоридашуда, аз сабаби тағйир ёфтани коэффитсиенти дефлятор, доплата лозим набуд."
