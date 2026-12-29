import torch, sys, time, soundfile as sf, os, gc
from diffusers import AceStepPipeline
S='/work/avia'
seed=int(sys.argv[1]); dur=float(sys.argv[2]); tag=sys.argv[3]; steps=int(sys.argv[4]) if len(sys.argv)>4 else 8
torch.set_num_threads(int(os.environ.get('NT','4')))
P={
'A':"Luxury travel commercial music, modern corporate electronic, cinematic uplifting, premium airline advertisement. Soft deep sub bass, warm atmospheric synthesizer pads, airy bell-like pluck melody, shimmering arpeggio, crisp modern percussion with tight kick, finger snaps and light shakers, sidechained pads, wide stereo, clean polished studio mix, optimistic, elegant, inspiring, high-end brand film",
'B':"Premium lifestyle brand film score, melodic house and future garage influence, 104 BPM, silky analog pads, round deep bass, delicate marimba and glass pluck hook, airy synth lead, soft four-on-the-floor kick, organic percussion, rising filter sweeps, motivational, elegant, spacious, expensive sounding, polished modern commercial mix",
}
t=time.time()
pipe=AceStepPipeline.from_pretrained(S+'/models/ace/xlturbo',torch_dtype=torch.bfloat16)
pipe.vae.to(torch.float32)
print('loaded',round(time.time()-t,1),flush=True)
def cb(pipe,i,ts,kw): print('step',i,round(time.time()-t,1),flush=True); return kw
with torch.inference_mode():
    out=pipe(prompt=P[tag],lyrics="[Instrumental]",audio_duration=dur,num_inference_steps=steps,bpm=104,keyscale="D major",timesignature="4",generator=torch.Generator('cpu').manual_seed(seed),output_type='latent',callback_on_step_end=cb)
    lat=out.audios if hasattr(out,'audios') else out[0]
    torch.save(lat.float(),f'{S}/work/audio/music/{tag}{seed}.pt')
    print('latent',lat.shape,round(time.time()-t,1),flush=True)
