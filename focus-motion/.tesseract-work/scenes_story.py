import random, math
from lib import *
from scenes_bg import effect, prop_anim, DUR
from scenes_text import (S2_B1, group, text, bar, word_animator, style_anim, fx_anim, rel, GS, rules,
                         HEAD, TRACK, Y_BASE, Y_RULE_TOP, Y_RULE_BOT)

S3, S3_END = 6500, 10300
S4, S4_END = 9500, 12100
S5, S5_END = 11500, 16000

PW, PH = 560, 1140          # phone size
SW0, SW1 = 1.25, 2.2        # dissolve sweep (layer seconds), symmetric: both long edges first, centre last
MATTE_W = PW + 400          # width of the dissolve matte at 100% scale
EDGE_K = 0.82 * (MATTE_W / 2) * 0.75   # soft-edge centre distance from the centre at the start of the sweep

def rect(b, lid, parent, name, start, end, cx, cy, w, h, round_=0, fill=None, paint=None, stroke=None, sw=0, op=100):
    r = {"size":[w,h],"fillColor":fill or [0,0,0,0],"roundness":round_}
    if paint: r["fillPaint"]=paint
    if stroke: r.update({"strokeEnabled":True,"strokeColor":stroke,"strokeWidth":sw})
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":lid,"parentLayerId":parent,"name":name,"insertIndex":0,
           "activeRange":rel(parent,start,end),"transform":tf(cx,cy,w/2,h/2,100,100,0,op),"rect":r})

# ---------------- Scene 3: minimal phone icon -> particles ----------------
def scene3(b):
    g=3000; group(b,g,"Scene 3 - Phone dissolves",S3,S3_END)
    rnd=random.Random(11)
    pg=3002; group(b,pg,"Particles",S3,S3_END,parent=g)
    xmin,xmax=CX-PW/2,CX+PW/2; ymin,ymax=CY-PH/2,CY+PH/2
    # app tiles (the "options") on the screen: 3 columns x 4 rows, a few carry a gold notification dot
    TS,GAP=92,34; gx0=CX-(3*TS+2*GAP)/2; gy0=CY-330
    tiles=[(gx0+c*(TS+GAP)+TS/2, gy0+r*(TS+GAP)+TS/2) for r in range(4) for c in range(3)]
    badges={1,4,6,9,10}
    N=300
    for i in range(N):
        lid=3100+i
        if rnd.random()<0.5:       # released from an app tile
            tx,ty=rnd.choice(tiles); x=tx+rnd.uniform(-TS/2,TS/2); y=ty+rnd.uniform(-TS/2,TS/2)
        elif rnd.random()<0.5:       # along the outline of the rounded body
            per=2*(PW-192)+2*(PH-192)+2*math.pi*96; t=rnd.random()*per
            if t<PW-192: x,y=xmin+96+t,ymin
            elif t<PW-192+math.pi*48: a=(t-(PW-192))/96; x,y=xmax-96+96*math.sin(a),ymin+96-96*math.cos(a)
            elif t<PW-192+math.pi*48+PH-192: x,y=xmax,ymin+96+(t-(PW-192)-math.pi*48)
            elif t<2*(PW-192)+PH-192+math.pi*48: x,y=xmax-rnd.random()*PW*0.9,ymax
            else: x,y=xmin,ymin+96+rnd.random()*(PH-192)
        else:
            x=xmin+40+rnd.random()*(PW-80); y=ymin+60+rnd.random()*(PH-120)
        x=min(max(x,xmin+4),xmax-4)
        bokeh=(i%5==0)
        d=rnd.uniform(16,30) if bokeh else rnd.uniform(5,17)
        col=GOLD if rnd.random()<0.12 else (SILVER if rnd.random()<0.4 else OFFWHITE)
        base_op=rnd.uniform(60,100) if not bokeh else rnd.uniform(18,38)
        # symmetric dissolve: a particle is released when the closing matte edge passes its distance from the centre
        u = 1 - min(abs(x-CX)/EDGE_K, 0.97)
        ts = SW0 + u*(SW1-SW0)
        life=rnd.uniform(1.1,1.7)
        side = 1 if x>=CX else -1
        vx = side*rnd.uniform(60,380) + rnd.uniform(-60,60)
        vy = -rnd.uniform(90,380)
        k=rnd.uniform(1.0,1.8); amp=rnd.uniform(8,40); ph=rnd.uniform(0,6.28); fr=rnd.uniform(2.0,4.0)
        rect(b,lid,pg,f"Particle {i+1}",S3,S3_END,x,y,d,d,d/2,col)
        uu=f"const u=T-{ts:.3f};"
        prop_anim(b,lid,"positionX",uu+f"const e=u<0?0:(1-Math.exp(-{k:.3f}*u))/{k:.3f};return {x:.1f}+{vx:.1f}*e+Math.sin({fr:.2f}*u+{ph:.2f})*{amp:.1f}*cl(u,0,1);")
        prop_anim(b,lid,"positionY",uu+f"const e=u<0?0:(1-Math.exp(-{k:.3f}*u))/{k:.3f};return {y:.1f}+{vy:.1f}*e+Math.cos({fr*0.8:.2f}*u+{ph:.2f})*{amp*0.7:.1f}*cl(u,0,1);")
        prop_anim(b,lid,"opacity",uu+f"if(u<0)return 0;const f=nz(u,0,0.07);const o=nz(u,{life*0.35:.3f},{life:.3f});return {base_op:.1f}*f*(1-o*o*(3-2*o));")
        sc=f"const u=T-{ts:.3f};const g=u<0?1:mix(1,0.15,nz(u,0,{life:.3f}));return 100*g;"
        prop_anim(b,lid,"scaleX",sc); prop_anim(b,lid,"scaleY",sc)
        if bokeh: effect(b,lid,"gaussianBlur",{"blurriness":rnd.uniform(5,11)})
    # --- minimal phone icon: plain rounded body, soft screen glow, a single speaker slot (no notch, no home bar) ---
    pid=3001; group(b,pid,"Phone icon",S3,S3_END,parent=g)
    rect(b,3010,pid,"Phone body",S3,S3_END,CX,CY,PW,PH,96,None,
         {"type":"gradient","gradientType":"linear","start":[0,0],"end":[0,PH],
          "stops":[{"offset":0,"color":[0.17,0.19,0.23,1]},{"offset":1,"color":[0.075,0.08,0.095,1]}]},SILVER,7)
    rect(b,3011,pid,"Screen glow",S3,S3_END,CX,CY-60,PW-70,PH-120,64,None,
         {"type":"gradient","gradientType":"radial","start":[(PW-70)/2,160],"end":[(PW-70)/2+520,160],
          "stops":[{"offset":0,"color":[0.45,0.55,0.72,0.34]},{"offset":1,"color":[0.3,0.38,0.5,0]}]})
    rect(b,3012,pid,"Speaker slot",S3,S3_END,CX,CY-PH/2+58,120,8,4,SILVER,op=85)
    for n_,(tx,ty) in enumerate(tiles):
        rect(b,3500+n_,pid,f"App tile {n_+1}",S3,S3_END,tx,ty,TS,TS,24,[0.55,0.62,0.74,1],op=30)
        if n_ in badges:
            rect(b,3530+n_,pid,f"Notification dot {n_+1}",S3,S3_END,tx+TS/2-6,ty-TS/2+6,26,26,13,GOLD,op=95)
    sc="return 100*mix(0.80,1,eob(nz(T,0.1,1.05),1.3))*(1+0.02*nz(T,1,3.0));"
    prop_anim(b,pid,"scaleX",sc); prop_anim(b,pid,"scaleY",sc)
    prop_anim(b,pid,"opacity",f"return 100*nz(T,0.1,0.55)*(1-nz(T,{SW0+0.35*(SW1-SW0):.3f},{SW1+0.05:.3f}));")
    bl=b.nid(); effect(b,pid,"gaussianBlur",{"blurriness":0},bl)
    fx_anim(b,pid,bl,"blurriness","return 46*Math.pow(1-nz(T,0.1,0.95),2);")
    # symmetric dissolve matte: a soft-edged centre band that narrows to nothing (visible where alpha = 1)
    m=3900
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":m,"parentLayerId":g,"name":"Dissolve matte","insertIndex":0,
           "activeRange":rel(g,S3,S3_END),"transform":tf(CX,CY,MATTE_W/2,H/2),
           "rect":{"size":[MATTE_W,H],"fillColor":[0,0,0,0],
                   "fillPaint":{"type":"gradient","gradientType":"linear","start":[0,0],"end":[MATTE_W,0],
                                "stops":[{"offset":0,"color":[1,1,1,0]},{"offset":0.18,"color":[1,1,1,1]},
                                         {"offset":0.82,"color":[1,1,1,1]},{"offset":1,"color":[1,1,1,0]}]}}})
    ms=f"return Math.max(0.4,75*(1-nz(T,{SW0},{SW1})));"
    prop_anim(b,m,"scaleX",ms)
    b.add({"type":"setFxLayerTrackMatte","compositionId":"main","layerId":pid,"matteLayerId":m,"mode":"alpha"})
    prop_anim(b,g,"opacity","return 100*(1-nz(T,3.45,3.8));")

# ---------------- Scene 4: One task. One timer. ----------------
def scene4(b):
    g=4000; group(b,g,"Scene 4 - One task. One timer.",S4,S4_END)
    size=330
    y1,y2=CY-165,CY+165
    R=980
    # timer dial: draws in step with "One timer." and closes
    ring=4010
    b.add({"type":"createFxShapeLayer","compositionId":"main","layerId":ring,"parentLayerId":g,"name":"Timer dial","insertIndex":0,
           "activeRange":rel(g,S4,S4_END),"transform":tf(CX,CY,0,0),
           "shape":{"ellipse":{"size":[2*R,2*R],"position":[0,0]},"fills":[],
                    "strokes":[{"paint":{"type":"solid","color":SILVER},"width":5,"cap":"round","join":"round","miterLimit":4,
                                "blendMode":"normal","opacity":70}],
                    "trim":{"start":0,"end":0,"mode":"simultaneously","offset":0},"path":{"commands":[]}}})
    draw="const x=nz(T,0.75,2.05);const p=x*x*(3-2*x);"
    prop_anim(b,ring,"trimEnd",draw+"return 100*p;")
    prop_anim(b,ring,"opacity","return 100*nz(T,0.75,1.0);")
    glow=4012; dot=4011
    rect(b,glow,g,"Timer dot glow",S4,S4_END,CX,CY-R,86,86,43,GOLD,op=0)
    effect(b,glow,"gaussianBlur",{"blurriness":22})
    rect(b,dot,g,"Timer dot",S4,S4_END,CX,CY-R,34,34,17,GOLD)
    ang=draw+"const a=2*Math.PI*p;"
    for lid in (dot,glow):
        prop_anim(b,lid,"positionX",ang+f"return {CX}+{R}*Math.sin(a);")
        prop_anim(b,lid,"positionY",ang+f"return {CY}-{R}*Math.cos(a);")
    prop_anim(b,dot,"opacity","return 100*nz(T,0.75,1.0);")
    prop_anim(b,glow,"opacity","return 55*nz(T,0.75,1.0);")
    # soft light pulses behind the type, one per punch
    for n_,(t0,yc) in enumerate([(0.15,y1),(0.75,y2)]):
        pid_=4020+n_; w_=h_=2600
        b.add({"type":"createFxRectLayer","compositionId":"main","layerId":pid_,"parentLayerId":g,"name":f"Impact light {n_+1}","insertIndex":0,
               "activeRange":rel(g,S4,S4_END),"transform":tf(CX,yc,w_/2,h_/2,100,100,0,0),
               "rect":{"size":[w_,h_],"fillColor":[0,0,0,0],
                       "fillPaint":{"type":"gradient","gradientType":"radial","start":[w_/2,h_/2],"end":[w_/2+1300,h_/2],
                                    "stops":[{"offset":0,"color":[0.62,0.72,0.95,1]},{"offset":1,"color":[0.4,0.5,0.8,0]}]}}})
        b.add({"type":"updateRectLayer","compositionId":"main","layerId":pid_,"values":{"blendMode":"screen"}})
        prop_anim(b,pid_,"opacity",f"const u=T-{t0};return u<0?0:40*Math.exp(-5.5*u)*nz(u,0,0.03);")
    for n_,(label,yc,t0) in enumerate([("One task.",y1,0.15),("One timer.",y2,0.75)]):
        lg=4100+n_*100
        group(b,lg,f"Line {n_+1}",S4,S4_END,anchor=(CX,yc),parent=g)
        tid=lg+1
        text(b,tid,lg,label,label,S4,S4_END,CX,yc+120,size,WHITE,TRACK-6)
        b.add({"type":"updateTextLayer","compositionId":"main","layerId":tid,"values":
               {"dropShadowEnabled":True,"dropShadowColor":[0,0,0,0.85],"dropShadowOffset":[0,64],"dropShadowBlurRadius":130,"dropShadowSpreadRadius":0}})
        prop_anim(b,tid,"dropShadowBlurRadius",f"return mix(240,120,eo3(nz(T,{t0},{t0+0.7})));")
        s=f"const x=nz(T,{t0},{t0+0.34});return 100*(1+1.2*Math.pow(1-x,3)-0.04*Math.sin(Math.PI*nz(T,{t0+0.28},{t0+0.7})));"
        prop_anim(b,lg,"scaleX",s); prop_anim(b,lg,"scaleY",s)
        prop_anim(b,lg,"opacity",f"return 100*nz(T,{t0},{t0+0.09});")
        bl=b.nid(); effect(b,lg,"gaussianBlur",{"blurriness":0},bl)
        fx_anim(b,lg,bl,"blurriness",f"return 80*Math.pow(1-nz(T,{t0},{t0+0.32}),2);")
        effect(b,tid,"glow",{"glowThreshold":0.7,"glowRadius":120,"glowIntensity":0.12})
    jolt="const j=(t0)=>{const u=T-t0;return u<0?0:Math.exp(-11*u)*Math.sin(48*u)};"
    prop_anim(b,g,"positionX",jolt+f"return {CX}+7*(j(0.15)+j(0.75));")
    prop_anim(b,g,"positionY",jolt+f"return {CY}+9*(j(0.17)+j(0.77));")
    # clean exit: a quick push-in with blur, not a grey fade
    ex="const x=eo3(nz(T,2.0,2.45));"
    prop_anim(b,g,"scaleX",ex+"return 100*(1+0.07*x);"); prop_anim(b,g,"scaleY",ex+"return 100*(1+0.07*x);")
    prop_anim(b,g,"opacity",ex+"return 100*(1-x);")
    gb=b.nid(); effect(b,g,"gaussianBlur",{"blurriness":0},gb)
    fx_anim(b,g,gb,"blurriness",ex+"return 50*x;")

# ---------------- Scene 5: Protect your attention. ----------------
UL_W = 3174   # measured ink width of the rendered closer (tsrct evaluate fx.text-layout)
def scene5(b):
    g=5000; group(b,g,"Scene 5 - Protect your attention",S5,S5_END)
    yul=Y_BASE+125
    bar(b,5002,g,"Gold underline",S5,S5_END,CX,yul,UL_W,7,GOLD,100,ax=0)
    # the gold dot from the timer dial returns here and rides the underline to its end
    rect(b,5004,g,"Dot glow",S5,S5_END,CX,yul,90,90,45,GOLD,op=0)
    effect(b,5004,"gaussianBlur",{"blurriness":24})
    rect(b,5005,g,"Dot",S5,S5_END,CX,yul,34,34,17,GOLD,op=0)
    aid,sid=b.nid(),b.nid()
    text(b,5001,g,"Headline","Protect your attention.",S5,S5_END,CX,Y_BASE,HEAD,WHITE,TRACK,[word_animator(b,aid,sid,"words",30)])
    style_anim(b,5001,sid,"offset","const x=nz(T,0.1,1.5);return mix(-0.30,1,x*x*(3-2*x));")
    sc="return 100*mix(0.93,1,eob(nz(T,0.1,1.4),1.0));"
    prop_anim(b,5001,"scaleX",sc); prop_anim(b,5001,"scaleY",sc)
    gl=b.nid(); effect(b,5001,"glow",{"glowThreshold":0.7,"glowRadius":120,"glowIntensity":0.2},gl)
    fx_anim(b,5001,gl,"glowIntensity","const k=Math.sin(Math.PI*nz(T,0.1,2.0));return 0.08+0.18*k*k;")
    ul="const x=eio(nz(T,1.0,1.9));"
    prop_anim(b,5002,"scaleX",ul+"return 100*x;")
    prop_anim(b,5002,"positionX",f"return {CX-UL_W/2};")
    prop_anim(b,5002,"opacity",ul+"return x>0.03?100:0;")
    dx=ul+f"return {CX-UL_W/2}+{UL_W}*x;"
    prop_anim(b,5005,"positionX",dx); prop_anim(b,5004,"positionX",dx)
    prop_anim(b,5005,"opacity","return 100*nz(T,1.0,1.15);")
    prop_anim(b,5004,"opacity","return 55*nz(T,1.0,1.15);")
    # slow push-in across the hold
    push="return 100*(1+0.035*nz(T,0.8,4.5));"
    prop_anim(b,g,"scaleX",push); prop_anim(b,g,"scaleY",push)

def finale(b):
    """Soft fade to black over the last 900 ms (below the grade layer)."""
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":8000,"name":"Fade to black","insertIndex":0,
           "activeRange":{"start":0,"duration":DUR},"transform":tf(),"rect":{"size":[W,H],"fillColor":[0.02,0.022,0.027,1]}})
    prop_anim(b,8000,"opacity","const x=nz(T,15.1,16.0);return 100*x*x*(3-2*x);")
