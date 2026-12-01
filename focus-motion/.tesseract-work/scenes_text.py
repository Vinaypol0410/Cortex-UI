from lib import *
from scenes_bg import effect, prop_anim

# ---- timeline (ms) ----
S1, S1_END = 0, 4300
S2, S2_END = 3500, 7600
WIPE = (3480, 4180)           # soft wipe that clears scene 1 and lands scene 2

GS = {}   # group id -> absolute start (child ranges are relative to the parent group)
def rel(parent, start, end):
    o = GS.get(parent, 0)
    return {"start": start - o, "duration": end - start}

def group(b, gid, name, start, end, anchor=(CX, CY), parent=None):
    GS[gid] = start
    a = {"type":"createFxGroupLayer","compositionId":"main","layerId":gid,"name":name,"insertIndex":0,
         "activeRange":rel(parent,start,end),"transform":tf(anchor[0],anchor[1],anchor[0],anchor[1])}
    if parent is not None: a["parentLayerId"]=parent
    b.add(a)

def text(b, lid, parent, name, s, start, end, x, y, size, color=WHITE, tracking=-4, animators=None, just="center"):
    a = {"type":"createFxTextLayer","compositionId":"main","layerId":lid,"parentLayerId":parent,"name":name,"insertIndex":0,
         "activeRange":rel(parent,start,end),"transform":tf(x,y),
         "sourceText":{"text":s,"fontFamily":FONT_FAMILY,"fontStyle":FONT_STYLE,"fontSize":size,"fillColor":color,
                       "justification":just,"tracking":tracking}}
    if animators: a["animators"]=animators
    b.add(a)

def bar(b, lid, parent, name, start, end, cx, cy, w, h, color, op=100, round_=0, ax=None, ay=None):
    """Rect centred on (cx,cy) by default; ax/ay override anchor (layer-local px)."""
    ax = w/2 if ax is None else ax; ay = h/2 if ay is None else ay
    a = {"type":"createFxRectLayer","compositionId":"main","layerId":lid,"parentLayerId":parent,"name":name,"insertIndex":0,
         "activeRange":rel(parent,start,end),"transform":tf(cx-w/2+ax, cy-h/2+ay, ax, ay, 100,100,0,op),
         "rect":{"size":[w,h],"fillColor":color,"roundness":round_}}
    b.add(a)

def word_animator(b, aid, sid, based="characters", offset=-100, WIDTH=38):
    return {"id":aid,"name":"Focus pull","opacity":0,"scale":[80,80],"blur":[46,46],"tracking":26,"position":[0,46],
            "selectors":[{"id":sid,"start":0,"end":WIDTH,"units":"percentage","basedOn":based,"mode":"add","amount":100,
                          "shape":"rampUp","offset":offset}]}

def style_anim(b, lid, item, prop, code):
    b.add({"type":"setFxLayerStyleAnimator","compositionId":"main","layerId":lid,"itemId":item,"propertyName":prop,
           "dependencies":[],"animator":{"type":"jsScript","layerTimeJsCode":js(code)}})

def fx_anim(b, lid, eid, param, code):
    b.add({"type":"setFxLayerEffectParamAnimator","compositionId":"main","layerId":lid,"effectId":eid,"paramName":param,
           "dependencies":[],"animator":{"type":"jsScript","layerTimeJsCode":js(code)}})

# ---------------- Scene 1 ----------------
def scene1(b):
    g=1000; group(b,g,"Scene 1 - Focus is not willpower",S1,S1_END)
    # accents first (behind text): long silver hairline below, short gold hairline above
    bar(b,1003,g,"Silver hairline",S1,S1_END,CX,CY+210,1900,3,SILVER,60)
    bar(b,1002,g,"Gold hairline",S1,S1_END,CX,CY-300,560,6,GOLD,100)
    aid,sid=b.nid(),b.nid()
    text(b,1001,g,"Headline",S1_TEXT:="Focus is not willpower",S1,S1_END,CX,CY+80,230,WHITE,-4,[word_animator(b,aid,sid)])
    style_anim(b,1001,sid,"offset","const x=nz(T,0.15,1.9);return mix(-38,100,x*x*(3-2*x));")
    # whole-line settle with slight overshoot from 92% -> 100%
    prop_anim(b,1001,"scaleX","return 100*(mix(0.90,1,eob(nz(T,0.2,1.3),1.1))*(1+0.012*nz(T,1.2,4.3)));")
    prop_anim(b,1001,"scaleY","return 100*(mix(0.90,1,eob(nz(T,0.2,1.3),1.1))*(1+0.012*nz(T,1.2,4.3)));")
    # soft glow while the letters assemble, easing down to a whisper
    gid_=b.nid()
    effect(b,1001,"glow",{"glowThreshold":0.6,"glowRadius":110,"glowIntensity":0.3},gid_)
    fx_anim(b,1001,gid_,"glowIntensity","const k=Math.sin(Math.PI*nz(T,0.15,2.1));return 0.10+0.26*k*k;")
    # accent sync: hairlines grow with the first letters
    prop_anim(b,1002,"scaleX","return 100*eo4(nz(T,0.15,1.15));")
    prop_anim(b,1003,"scaleX","return 100*eo4(nz(T,0.35,1.9));")
    prop_anim(b,1002,"opacity","return 100*nz(T,0.15,0.6);")
    prop_anim(b,1003,"opacity","return 55*nz(T,0.35,1.0);")
    # exit handled by wipe matte (scene 1 hidden by inverted matte)

# ---------------- Wipe (matte drives scene 1 exit; gold edge line rides it) ----------------
def wipe(b):
    t0,t1=WIPE; MW=W+500; d0=(t0-S1)/1000; d1=(t1-S1)/1000
    p0=-MW; p1=W-0.86*MW+12          # matte rect left: all visible -> all hidden
    m=1910
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":m,"name":"Wipe matte (S1 exit)","insertIndex":0,
           "activeRange":{"start":S1,"duration":S1_END-S1},"transform":tf(p0,0,0,0),
           "rect":{"size":[MW,H],"fillColor":[0,0,0,0],
                   "fillPaint":{"type":"gradient","gradientType":"linear","start":[0,0],"end":[MW,0],
                                "stops":[{"offset":0,"color":[1,1,1,1]},{"offset":0.86,"color":[1,1,1,1]},{"offset":1,"color":[1,1,1,0]}]}}})
    prop_anim(b,m,"positionX",f"return {p0}+({p1}-({p0}))*eio(nz(T,{d0},{d1}));")
    b.add({"type":"setFxLayerTrackMatte","compositionId":"main","layerId":1000,"matteLayerId":m,"mode":"alphaInverted"})
    # travelling gold edge rides the centre of the soft edge
    e=1911
    bar(b,e,None,"Wipe edge",t0-80,t1+80,0,CY,6,H+200,GOLD,95)
    code=f"const x={p0}+({p1}-({p0}))*eio(nz(T,0.08,{(t1-t0)/1000+0.08}));return x+{0.93*MW};"
    prop_anim(b,e,"positionX",code)
    prop_anim(b,e,"opacity",f"return 95*Math.sin(Math.PI*nz(T,0.08,{(t1-t0)/1000+0.08}));")

# ---------------- Scene 2 ----------------
def scene2(b):
    g=2000; group(b,g,"Scene 2 - Removing options",S2,S2_END)
    bar(b,2003,g,"Silver hairline",S2,S2_END,CX,CY-330,1500,3,SILVER,60)
    bar(b,2002,g,"Gold hairline",S2,S2_END,CX,CY+215,640,6,GOLD,100)
    aid,sid=b.nid(),b.nid()
    text(b,2001,g,"Headline","It’s about removing options",S2,S2_END,CX,CY+80,230,WHITE,-4,[word_animator(b,aid,sid,"words",WIDTH=45)])
    # words land right behind the wipe edge
    style_anim(b,2001,sid,"offset","const x=nz(T,0.3,1.75);return mix(-45,100,x*x*(3-2*x));")
    prop_anim(b,2001,"scaleX","return 100*(mix(0.92,1,eob(nz(T,0.5,1.5),1.2))*(1+0.010*nz(T,1.4,4.1)));")
    prop_anim(b,2001,"scaleY","return 100*(mix(0.92,1,eob(nz(T,0.5,1.5),1.2))*(1+0.010*nz(T,1.4,4.1)));")
    # accents slide + fade, synced with the words
    prop_anim(b,2002,"positionX",f"return {CX-320+320}+mix(380,0,eo4(nz(T,0.6,1.5)));")
    prop_anim(b,2002,"opacity","return 100*nz(T,0.6,1.0);")
    prop_anim(b,2003,"positionX",f"return {CX-750+750}-mix(380,0,eo4(nz(T,0.5,1.4)));")
    prop_anim(b,2003,"opacity","return 55*nz(T,0.5,0.95);")
    # exit: soft blur + drift + fade
    prop_anim(b,g,"opacity","return 100*(1-eo3(nz(T,3.55,4.1)));")
