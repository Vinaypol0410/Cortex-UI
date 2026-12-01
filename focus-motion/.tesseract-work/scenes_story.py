import random, math
from lib import *
from scenes_bg import effect, prop_anim, DUR
from scenes_text import group, text, bar, word_animator, style_anim, fx_anim, rel, GS

S3, S3_END = 7300, 11050
S4, S4_END = 10000, 12800
S5, S5_END = 12700, 16000

PW, PH = 560, 1140          # phone size
SW0, SW1 = 1.25, 2.15       # dissolve sweep (layer seconds)

def rect(b, lid, parent, name, start, end, cx, cy, w, h, round_=0, fill=None, paint=None, stroke=None, sw=0, op=100):
    r = {"size":[w,h],"fillColor":fill or [0,0,0,0],"roundness":round_}
    if paint: r["fillPaint"]=paint
    if stroke: r.update({"strokeEnabled":True,"strokeColor":stroke,"strokeWidth":sw})
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":lid,"parentLayerId":parent,"name":name,"insertIndex":0,
           "activeRange":rel(parent,start,end),"transform":tf(cx,cy,w/2,h/2,100,100,0,op),"rect":r})

# ---------------- Scene 3: phone icon -> particles ----------------
def scene3(b):
    g=3000; group(b,g,"Scene 3 - Phone dissolves",S3,S3_END)
    rnd=random.Random(11)
    # --- particles (behind phone) ---
    pg=3002; group(b,pg,"Particles",S3,S3_END,parent=g)
    xmin,xmax=CX-PW/2,CX+PW/2; ymin,ymax=CY-PH/2,CY+PH/2
    N=240
    for i in range(N):
        lid=3100+i
        if rnd.random()<0.55:      # outline of the rounded body
            side=rnd.random()*2*(PW+PH-2*96)+0
            per=2*(PW-192)+2*(PH-192)+2*math.pi*96
            t=rnd.random()*per
            if t<PW-192: x,y=xmin+96+t,ymin
            elif t<PW-192+math.pi*48: a=(t-(PW-192))/96; x,y=xmax-96+96*math.sin(a),ymin+96-96*math.cos(a)
            elif t<PW-192+math.pi*48+PH-192: x,y=xmax,ymin+96+(t-(PW-192)-math.pi*48)
            elif t<2*(PW-192)+PH-192+math.pi*96-math.pi*48+0: x,y=xmax-rnd.random()*PW*0.9,ymax
            else: x,y=xmin,ymin+96+rnd.random()*(PH-192)
        else:
            x=xmin+40+rnd.random()*(PW-80); y=ymin+60+rnd.random()*(PH-120)
        x=min(max(x,xmin+4),xmax-4)
        bokeh = (i%5==0)
        d = rnd.uniform(15,28) if bokeh else rnd.uniform(6,17)
        col = GOLD if rnd.random()<0.14 else (SILVER if rnd.random()<0.4 else OFFWHITE)
        base_op = rnd.uniform(60,100) if not bokeh else rnd.uniform(18,38)
        ts = SW0 + (x-(xmin-100))/(PW+200)*(SW1-SW0)
        life = rnd.uniform(1.1,1.6)
        vx = rnd.uniform(160,620); vy = -rnd.uniform(40,300)+rnd.uniform(-60,60)
        k  = rnd.uniform(1.0,1.8); amp=rnd.uniform(8,40); ph=rnd.uniform(0,6.28); fr=rnd.uniform(2.0,4.0)
        rect(b,lid,pg,f"Particle {i+1}",S3,S3_END,x,y,d,d,d/2,col)
        u=f"const u=T-{ts:.3f};"
        prop_anim(b,lid,"positionX",u+f"const e=u<0?0:(1-Math.exp(-{k:.3f}*u))/{k:.3f};return {x:.1f}+{vx:.1f}*e+Math.sin({fr:.2f}*u+{ph:.2f})*{amp:.1f}*cl(u,0,1);")
        prop_anim(b,lid,"positionY",u+f"const e=u<0?0:(1-Math.exp(-{k:.3f}*u))/{k:.3f};return {y:.1f}+{vy:.1f}*e+Math.cos({fr*0.8:.2f}*u+{ph:.2f})*{amp*0.7:.1f}*cl(u,0,1);")
        prop_anim(b,lid,"opacity",u+f"if(u<0)return 0;const f=nz(u,0,0.07);const o=nz(u,{life*0.35:.3f},{life:.3f});return {base_op:.1f}*f*(1-o*o*(3-2*o));")
        sc=f"const u=T-{ts:.3f};const g=u<0?1:mix(1,0.15,nz(u,0,{life:.3f}));return 100*g;"
        prop_anim(b,lid,"scaleX",sc); prop_anim(b,lid,"scaleY",sc)
        if bokeh: effect(b,lid,"gaussianBlur",{"blurriness":rnd.uniform(5,11)})
    # --- phone icon ---
    pid=3001; group(b,pid,"Phone icon",S3,S3_END,parent=g)
    rect(b,3010,pid,"Phone body",S3,S3_END,CX,CY,PW,PH,96,None,
         {"type":"gradient","gradientType":"linear","start":[0,0],"end":[0,PH],
          "stops":[{"offset":0,"color":[0.17,0.19,0.23,1]},{"offset":1,"color":[0.075,0.08,0.095,1]}]},SILVER,7)
    rect(b,3011,pid,"Screen glow",S3,S3_END,CX,CY-60,PW-70,PH-120,64,None,
         {"type":"gradient","gradientType":"radial","start":[(PW-70)/2,160],"end":[(PW-70)/2+520,160],
          "stops":[{"offset":0,"color":[0.45,0.55,0.72,0.34]},{"offset":1,"color":[0.3,0.38,0.5,0]}]})
    rect(b,3012,pid,"Dynamic island",S3,S3_END,CX,CY-PH/2+62,170,40,20,SILVER)
    rect(b,3013,pid,"Home indicator",S3,S3_END,CX,CY+PH/2-46,190,10,5,SILVER,op=80)
    # entrance: scale up from 80%, blur to sharp, settle with overshoot
    sc="return 100*mix(0.80,1,eob(nz(T,0.1,1.05),1.3))*(1+0.02*nz(T,1,3.0));"
    prop_anim(b,pid,"scaleX",sc); prop_anim(b,pid,"scaleY",sc)
    prop_anim(b,pid,"opacity","return 100*nz(T,0.1,0.55);")
    bl=b.nid(); effect(b,pid,"gaussianBlur",{"blurriness":0},bl)
    fx_anim(b,pid,bl,"blurriness","return 46*Math.pow(1-nz(T,0.1,0.95),2);")
    # dissolve sweep matte (visible where matte alpha=1 => right of the edge)
    m=3900; L0=xmin-200; L1=xmax+4
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":m,"parentLayerId":g,"name":"Dissolve matte","insertIndex":0,
           "activeRange":rel(g,S3,S3_END),"transform":tf(L0,0,0,0),
           "rect":{"size":[PW+900,H],"fillColor":[0,0,0,0],
                   "fillPaint":{"type":"gradient","gradientType":"linear","start":[0,0],"end":[200,0],
                                "stops":[{"offset":0,"color":[1,1,1,0]},{"offset":1,"color":[1,1,1,1]}]}}})
    # gradient only spans 200px; beyond that the last stop colour extends (opaque)
    prop_anim(b,m,"positionX",f"return {L0}+({L1}-({L0}))*nz(T,{SW0},{SW1});")
    b.add({"type":"setFxLayerTrackMatte","compositionId":"main","layerId":pid,"matteLayerId":m,"mode":"alpha"})
    prop_anim(b,g,"opacity",f"return 100*(1-nz(T,3.45,3.75));")

# ---------------- Scene 4: One task. One timer. ----------------
def scene4(b):
    g=4000; group(b,g,"Scene 4 - One task. One timer.",S4,S4_END)
    y1,y2=CY-180,CY+180          # visual centres of the two lines
    R=950
    # timer ring (behind text): draws after "One timer." lands
    ring=4010
    b.add({"type":"createFxShapeLayer","compositionId":"main","layerId":ring,"parentLayerId":g,"name":"Timer ring","insertIndex":0,
           "activeRange":rel(g,S4,S4_END),"transform":tf(CX,CY,0,0),
           "shape":{"ellipse":{"size":[2*R,2*R],"position":[0,0]},"fills":[],
                    "strokes":[{"paint":{"type":"solid","color":SILVER},"width":4,"cap":"round","join":"round","miterLimit":4,
                                "blendMode":"normal","opacity":55}],
                    "trim":{"start":0,"end":0,"mode":"simultaneously","offset":0},"path":{"commands":[]}}})
    prop_anim(b,ring,"trimEnd","const x=nz(T,0.85,2.2);return 100*(x*x*(3-2*x));")
    prop_anim(b,ring,"opacity","return 100*nz(T,0.8,1.2);")
    dot=4011
    rect(b,dot,g,"Timer dot",S4,S4_END,CX,CY-R,26,26,13,GOLD)
    ang="const x=nz(T,0.85,2.2);const a=2*Math.PI*(x*x*(3-2*x));"
    prop_anim(b,dot,"positionX",ang+f"return {CX}+{R}*Math.sin(a);")
    prop_anim(b,dot,"positionY",ang+f"return {CY}-{R}*Math.cos(a);")
    prop_anim(b,dot,"opacity","return 100*nz(T,0.8,1.1);")
    # soft light pulses behind the type, one per punch (replaces hard rings: less clutter)
    for n_,(t0,yc) in enumerate([(0.15,y1),(0.75,y2)]):
        pid_=4020+n_
        w_,h_=2600,2600
        b.add({"type":"createFxRectLayer","compositionId":"main","layerId":pid_,"parentLayerId":g,"name":f"Impact light {n_+1}","insertIndex":0,
               "activeRange":rel(g,S4,S4_END),"transform":tf(CX,yc,w_/2,h_/2,100,100,0,0),
               "rect":{"size":[w_,h_],"fillColor":[0,0,0,0],
                       "fillPaint":{"type":"gradient","gradientType":"radial","start":[w_/2,h_/2],"end":[w_/2+1300,h_/2],
                                    "stops":[{"offset":0,"color":[0.62,0.72,0.95,1]},{"offset":1,"color":[0.4,0.5,0.8,0]}]}}})
        b.add({"type":"updateRectLayer","compositionId":"main","layerId":pid_,"values":{"blendMode":"screen"}})
        prop_anim(b,pid_,"opacity",f"const u=T-{t0};return u<0?0:26*Math.exp(-5.5*u)*nz(u,0,0.03);")
    # the two lines, each in its own group so it punches about its own centre
    for n_,(label,yc,t0) in enumerate([("One task.",y1,0.15),("One timer.",y2,0.75)]):
        lg=4100+n_*100
        group(b,lg,f"Line {n_+1}",S4,S4_END,anchor=(CX,yc),parent=g)
        tid=lg+1
        text(b,tid,lg,label,label,S4,S4_END,CX,yc+117,320,WHITE,-7)
        b.add({"type":"updateTextLayer","compositionId":"main","layerId":tid,"values":
               {"dropShadowEnabled":True,"dropShadowColor":[0,0,0,0.62],"dropShadowOffset":[0,46],"dropShadowBlurRadius":110,"dropShadowSpreadRadius":0}})
        prop_anim(b,tid,"dropShadowBlurRadius",f"return mix(190,95,eo3(nz(T,{t0},{t0+0.7})));")
        s=f"const x=nz(T,{t0},{t0+0.34});return 100*(1+0.75*Math.pow(1-x,3)-0.025*Math.sin(Math.PI*nz(T,{t0+0.28},{t0+0.7})));"
        prop_anim(b,lg,"scaleX",s); prop_anim(b,lg,"scaleY",s)
        prop_anim(b,lg,"opacity",f"return 100*nz(T,{t0},{t0+0.09});")
        bl=b.nid(); effect(b,lg,"gaussianBlur",{"blurriness":0},bl)
        fx_anim(b,lg,bl,"blurriness",f"return 70*Math.pow(1-nz(T,{t0},{t0+0.32}),2);")
    # whole-scene micro jolt on each impact, soft exit
    jolt="const j=(t0)=>{const u=T-t0;return u<0?0:Math.exp(-11*u)*Math.sin(48*u)};"
    prop_anim(b,g,"positionX",jolt+f"return {CX}+7*(j(0.15)+j(0.75));")
    prop_anim(b,g,"positionY",jolt+f"return {CY}+9*(j(0.17)+j(0.77));")
    prop_anim(b,g,"opacity","return 100*(1-eo3(nz(T,2.3,2.7)));")

# ---------------- Scene 5: Protect your attention. ----------------
UL_W = 2640
def scene5(b):
    g=5000; group(b,g,"Scene 5 - Protect your attention",S5,S5_END)
    bar(b,5003,g,"Silver hairline",S5,S5_END,CX,CY-300,760,3,SILVER,60)
    bar(b,5002,g,"Gold underline",S5,S5_END,CX,CY+180,UL_W,6,GOLD,100,ax=0)
    aid,sid=b.nid(),b.nid()
    text(b,5001,g,"Headline","Protect your attention.",S5,S5_END,CX,CY+80,260,WHITE,-5,[word_animator(b,aid,sid,"words",WIDTH=50)])
    style_anim(b,5001,sid,"offset","const x=nz(T,0.12,1.85);return mix(-50,100,x*x*(3-2*x));")
    sc="return 100*(mix(0.93,1,eob(nz(T,0.12,1.6),1.0))*(1+0.016*nz(T,1,3.2)));"
    prop_anim(b,5001,"scaleX",sc); prop_anim(b,5001,"scaleY",sc)
    # thin underline draws left -> right after the line has settled; silver hairline fades in with the words
    prop_anim(b,5002,"scaleX","return 100*eio(nz(T,1.2,2.3));")
    prop_anim(b,5002,"positionX",f"return {CX-UL_W/2};")
    prop_anim(b,5002,"opacity","return 100*nz(T,1.2,1.45);")
    prop_anim(b,5003,"scaleX","return 100*eo4(nz(T,0.4,1.5));")
    prop_anim(b,5003,"opacity","return 60*nz(T,0.4,1.0);")

def finale(b):
    """Soft fade to black over the last 600 ms (below the grade layer)."""
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":8000,"name":"Fade to black","insertIndex":0,
           "activeRange":{"start":0,"duration":DUR},"transform":tf(),"rect":{"size":[W,H],"fillColor":[0.02,0.022,0.027,1]}})
    prop_anim(b,8000,"opacity","const x=nz(T,15.35,16.0);return 100*x*x*(3-2*x);")
