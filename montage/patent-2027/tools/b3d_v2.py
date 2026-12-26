# new 3D assets of version 2: the A-MIXUZ shop (opening day: red ribbon, gold bow) and a child figure
import sys; ARGV=sys.argv[1:]; sys.argv=["b3d"]
from b3d import *


def ribbon_loop(side, m, w=.36):
    """one half of the bow: a flat band bent into a loop"""
    bm=bmesh.new(); P=[]
    for i in range(41):
        t=i/40*2*math.pi; r=.62*(math.sin(t/2)**.75 if t<=2*math.pi else 0); a=math.radians(18)*math.cos(t/2)*1.35; x=side*(.10+1.02*math.sin(t/2)**1.1); z=.40*math.sin(t)*(.72+.28*math.sin(t/2)); P.append((x,z,-.10*math.sin(t/2)))
    R=[]
    for x,z,y in P: k=.62+.38*min(1,abs(x)/.8); R.append((bm.verts.new((x,y-w*k/2,z)),bm.verts.new((x,y+w*k/2,z))))
    for a,b in zip(R[:-1],R[1:]): f=bm.faces.new((a[0],b[0],b[1],a[1])); f.smooth=True
    me=bpy.data.meshes.new("loop"); bm.to_mesh(me); bm.free(); o=link(bpy.data.objects.new("loop",me)); me.materials.append(m); s=o.modifiers.new("s","SOLIDIFY"); s.thickness=.07; s.offset=0; b=o.modifiers.new("b","BEVEL"); b.width=.025; b.segments=3; return o


def A_shop(f, n):
    if f==0:
        reset(1240, 860, 85, 25.2, (0, 0, .02), 9, bg=.62, key=2300, rim=1500, fill=520)
        wall=mat("#eef1f6",.42,0,.25); ink=mat("#14171f",.28,0,.8); gold=mat("#ffc928",.22,.15,.9); goldm=mat("#ffc021",.16,1.,.6); white=mat("#ffffff",.35,0,.4); frame=mat("#23283a",.35,0,.5); base=mat("#2a2f3c",.5); red=mat("#e0202b",.30,0,.7); wood=mat("#c98a4b",.45,0,.3)
        warm=mat("#ffd89a",.6,emis=1.15); G=mat("#cfe4ff",.03,0,.6,trans=.94,alpha=.42); P=[]
        P.append(box(7.6,3.5,.20,(0,-.15,-2.02),base,.07)); P.append(box(7.0,2.6,.10,(0,-.35,-1.88),mat("#3a4152",.5),.04))
        # body: side walls, back wall, floor and roof -> a lit room is visible through the glass
        P+= [box(.30,1.9,3.0,(-3.2,.35,-.35),wall,.05),box(.30,1.9,3.0,(3.2,.35,-.35),wall,.05),box(6.6,.16,3.0,(0,1.25,-.35),warm,.02),box(6.6,2.0,.24,(0,.35,1.2),wall,.05),box(6.6,.24,.34,(0,-.60,-1.70),wall,.05)]
        P+= [box(.26,.24,2.8,(x,-.60,-.40),wall,.05) for x in (-.96,.96)]
        for x0,x1 in ((-3.05,-1.09),(1.09,3.05)):                                                       # shop windows
            cx=(x0+x1)/2; P.append(box(x1-x0,.04,2.45,(cx,-.60,-.30),G,.0)); P.append(box(x1-x0,.05,.05,(cx,-.64,-.62),frame,.01))
            for r,z in enumerate((-1.02,-.18)):
                P.append(box(x1-x0-.10,.55,.07,(cx,.35,z-.02),wood,.02))
                for k in range(4):
                    px=x0+.32+k*.445; c=["#22C782","#3d8bff","#FFC928","#ff6b6b","#8f7bff","#20c4c4","#ffffff","#22C782"][k+4*r if cx<0 else 7-k-4*r]; ph=slab(rrect(.30,.56,.06),.07,.015,mat(c,.25,0,.8,emis=.55),None,mat("#15181f",.3,.4,.6)); ph.location=(px,.22,z+.31); ph.rotation_euler=(math.radians(-8),0,0); P.append(ph)
        P+= [box(1.66,.06,2.32,(0,-.62,-.62),G,.0),box(.09,.12,2.4,(-.80,-.64,-.62),frame,.02),box(.09,.12,2.4,(.80,-.64,-.62),frame,.02),box(1.68,.12,.10,(0,-.64,.56),frame,.02),box(.06,.12,2.3,(0,-.64,-.62),frame,.02),box(.05,.10,.62,(-.14,-.74,-.62),goldm,.02),box(.05,.10,.62,(.14,-.74,-.62),goldm,.02)]
        # counter inside
        P.append(box(1.5,.5,.80,(0,.75,-1.42),gold,.06))
        # striped awning with rounded ends
        N=11; wd=6.9/N; y0,z0,y1,z1=-.62,1.02,-1.62,.52; ln=math.hypot(y1-y0,z1-z0); an=math.atan2(z1-z0,-(y1-y0))
        for i in range(N):
            m=gold if i%2==0 else white; x=-3.45+wd*(i+.5); s=box(wd*.985,ln,.07,(x,(y0+y1)/2,(z0+z1)/2),m,.02); s.rotation_euler=(-an,0,0); P.append(s); fl=box(wd*.985,.06,.22,(x,y1,z1-.09),m,.02); P.append(fl); P.append(cyl(wd*.4925,.06,(x,y1,z1-.20),m,(math.pi/2,0,0),.01))
        # sign
        sg=slab(rrect(6.75,1.34,.20),.30,.05,ink,None,ink); sg.location=(0,-.78,1.86); P.append(sg); r1=slab(rrect(6.95,1.54,.26),.16,.05,goldm,None,goldm); r1.location=(0,-.70,1.86); P.append(r1)
        t=text("A-MIXUZ",1.66,mat("#ffd451",.18,.25,.9,emis=.62),.085,.018,(0,-1.02,1.86),"Black"); P.append(t)
        for x in (-2.6,0,2.6): P.append(cyl(.035,.62,(x,-1.02,2.82),goldm,(math.radians(62),0,0),0)); P.append(cyl(.17,.20,(x,-1.32,2.70),ink,(math.radians(-24),0,0),.02,.08)); P.append(sphere(.085,(x,-1.36,2.62),mat("#fff1c9",.4,emis=6.)))
        # plants
        for x in (-3.35,3.35):
            P.append(cyl(.24,.42,(x,-1.25,-1.62),white,(0,0,0),.03,.30)); 
            for a,b,c_,r in ((0,0,.0,.34),(.16,.05,.24,.27),(-.15,-.06,.27,.26),(.02,-.05,.48,.22)): P.append(sphere(r,(x+a,-1.25+b,-1.20+c_),mat("#1fae6d",.6),(1,1,1)))
        # red ribbon + bow
        bm=bmesh.new(); R=[]
        for i in range(61): u=i/60*2-1; x=3.42*u; z=-.62-.16*(1-u*u); y=-1.02-.28*(1-u*u); R.append((bm.verts.new((x,y,z-.17)),bm.verts.new((x,y,z+.17))))
        for a,b in zip(R[:-1],R[1:]): q=bm.faces.new((a[0],b[0],b[1],a[1])); q.smooth=True
        me=bpy.data.meshes.new("rib"); bm.to_mesh(me); bm.free(); rb=link(bpy.data.objects.new("rib",me)); me.materials.append(red); s=rb.modifiers.new("s","SOLIDIFY"); s.thickness=.05; P.append(rb)
        bg_=mat("#ffc21a",.20,.35,1.); B=[ribbon_loop(1,bg_),ribbon_loop(-1,bg_),sphere(.21,(0,-.06,0),bg_,(1,.8,1.05))]
        for sd in (1,-1):
            tl=slab([(0,.10),(-.17,.02),(-.30,-.95),(-.10,-.80),(.10,-.98),(.13,.04)][::-1],.06,.02,bg_,bg_,bg_); tl.location=(sd*.10,.05,-.10); tl.rotation_euler=(0,math.radians(-24*sd),0); tl.scale=(1,1,1); B.append(tl)
        A_shop.b=empty(B); A_shop.b.location=(0,-1.52,-.74); A_shop.e=empty(P); A_shop.b.parent=A_shop.e; A_shop.e.location=(0,0,-.32)
    t=f/max(1,n-1); A_shop.e.rotation_euler.z=math.radians(-11-46*(1-ease5(min(1,t*1.25)))); k=max(0,min(1,(t-.34)/.34)); s=0 if k<=0 else (1.18*ease(k/.62) if k<.62 else 1.18-.18*smooth((k-.62)/.38)); A_shop.b.scale=(max(s,.001)*1.12,)*3


def A_kid2(f, n):
    reset(620, 860, 85, 12.6, (0,0,.02), 6, bg=.62); skin=mat("#f3bf95",.42,0,.25); hair=mat("#3a2318",.45,0,.35); top=mat("#22C782",.34,0,.6); top2=mat("#ffffff",.4,0,.4); jeans=mat("#3d63c9",.5,0,.2); shoe=mat("#ffc928",.3,0,.7); dk=mat("#1a1410",.2,0,.8); pink=mat("#f29a86",.55); P=[]
    P.append(sphere(.70,(0,0,1.18),skin,(1,.96,.98)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=96,radius=.755,location=(0,.02,1.22)); h=bpy.context.object; bm=bmesh.new(); bm.from_mesh(h.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<(.27+.20*v.co.x*v.co.x+.10*v.co.x if v.co.y<-.12 else -.16 if v.co.y>.1 else .30-(v.co.y+.12)*2.1)],context="VERTS"); bm.to_mesh(h.data); bm.free()
    for p in h.data.polygons: p.use_smooth=True
    s=h.modifiers.new("s","SOLIDIFY"); s.thickness=.09; h.data.materials.append(hair); P.append(h); P+=[sphere(.13,(.06,-.05,1.98),hair,(1.25,1.,.75)),sphere(.09,(.20,-.06,2.06),hair,(1.3,.9,.7))]
    P+=[sphere(.15,(sx*.70,.04,1.12),skin,(.55,.8,1)) for sx in (1,-1)]; P+=[sphere(.088,(sx*.245,-.645,1.17),dk,(1,.55,1.2)) for sx in (1,-1)]; P+=[sphere(.026,(sx*.245+.03,-.70,1.215),top2) for sx in (1,-1)]; P+=[sphere(.11,(sx*.40,-.56,.98),pink,(1,.35,.7)) for sx in (1,-1)]
    a=[(.21*math.cos(math.radians(d)),.17*math.sin(math.radians(d))) for d in range(205,336,13)]
    for p,q in zip(a[:-1],a[1:]): P+=capsule((p[0],-.665,1.02+p[1]),(q[0],-.665,1.02+q[1]),.024,dk)
    P+=[cyl(.50,.98,(0,0,.06),top,(0,0,0),.20,.40)]; P+=capsule((-.40,-.02,.34),(-.78,-.12,-.16),.145,top); P+=capsule((.40,-.02,.34),(.86,-.14,.74),.145,top); P+=[sphere(.165,(-.84,-.15,-.27),skin),sphere(.165,(.95,-.17,.86),skin)]
    P+=[cyl(.47,.34,(0,0,-.52),jeans,(0,0,0),.10)]; P+=capsule((-.22,0,-.62),(-.24,-.02,-1.24),.20,jeans); P+=capsule((.22,0,-.62),(.24,-.02,-1.24),.20,jeans); P+=[sphere(.25,(sx*.26,-.12,-1.48),shoe,(.95,1.45,.72)) for sx in (1,-1)]
    e=empty(P); e.rotation_euler=(0,0,math.radians(-14))


FRV=dict(shop=30)
if __name__=="__main__":
    for a in ARGV:
        p=a.split(":"); nm=p[0]; n=FRV.get(nm,1); fr=list(range(n))
        if len(p)>1: x,y=p[1].split("-"); fr=fr[int(x):int(y)+1:int(p[2]) if len(p)>2 else 1]
        os.makedirs(OUT+nm,exist_ok=True); fn=globals()["A_"+nm]; t0=time.time(); fn(0,n)
        for f in fr:
            if n>1 and f: fn(f,n)
            bpy.context.scene.render.filepath=f"{OUT}{nm}/{f:03d}.png"; bpy.ops.render.render(write_still=True)
        print("ASSET",nm,len(fr),"frames",round((time.time()-t0)/len(fr),2),"s/frame",flush=True)
