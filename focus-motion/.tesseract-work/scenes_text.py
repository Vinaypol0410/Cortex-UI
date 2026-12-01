from lib import *
from scenes_bg import effect, prop_anim

# ---- timeline (ms) ----
S1, S1_END = 0, 3900
S2, S2_END = 3000, 7100
WIPE = (3000, 3900)           # soft wipe that clears scene 1 and lands scene 2
HEAD = 300                    # one headline size for scenes 1, 2 and 5
TRACK = 7                     # looser, more elegant tracking
Y_BASE = CY + 110              # baseline of the headline
Y_RULE_TOP = CY - 225         # silver rule above the headline
Y_RULE_BOT = CY + 270         # gold rule below the headline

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

def text(b, lid, parent, name, s, start, end, x, y, size, color=WHITE, tracking=TRACK, animators=None, just="center"):
    a = {"type":"createFxTextLayer","compositionId":"main","layerId":lid,"parentLayerId":parent,"name":name,"insertIndex":0,
         "activeRange":rel(parent,start,end),"transform":tf(x,y),
         "sourceText":{"text":s,"fontFamily":FONT_FAMILY,"fontStyle":FONT_STYLE,"fontSize":size,"fillColor":color,
                       "justification":just,"tracking":tracking}}
    if animators: a["animators"]=animators
    b.add(a)

def bar(b, lid, parent, name, start, end, cx, cy, w, h, color, op=100, round_=0, ax=None, ay=None):
    ax = w/2 if ax is None else ax; ay = h/2 if ay is None else ay
    a = {"type":"createFxRectLayer","compositionId":"main","layerId":lid,"parentLayerId":parent,"name":name,"insertIndex":0,
         "activeRange":rel(parent,start,end),"transform":tf(cx-w/2+ax, cy-h/2+ay, ax, ay, 100,100,0,op),
         "rect":{"size":[w,h],"fillColor":color,"roundness":round_}}
    b.add(a)

def word_animator(b, aid, sid, based="characters", WIDTH=24):
    return {"id":aid,"name":"Focus pull","opacity":0,"scale":[80,80],"blur":[46,46],"position":[0,46],
            "selectors":[{"id":sid,"start":0,"end":WIDTH,"units":"percentage","basedOn":based,"mode":"add","amount":100,
                          "shape":"rampUp","offset":-100}]}

def style_anim(b, lid, item, prop, code):
    b.add({"type":"setFxLayerStyleAnimator","compositionId":"main","layerId":lid,"itemId":item,"propertyName":prop,
           "dependencies":[],"animator":{"type":"jsScript","layerTimeJsCode":js(code)}})

def fx_anim(b, lid, eid, param, code):
    b.add({"type":"setFxLayerEffectParamAnimator","compositionId":"main","layerId":lid,"effectId":eid,"paramName":param,
           "dependencies":[],"animator":{"type":"jsScript","layerTimeJsCode":js(code)}})

def rules(b, g, base, start, end, top_w=760, bot_w=520, ytop=None, ybot=None):
    """The one accent system: silver rule above (framing), gold rule below (the point)."""
    bar(b,base+3,g,"Silver rule",start,end,CX,ytop if ytop is not None else Y_RULE_TOP,top_w,3,SILVER,60)
    bar(b,base+2,g,"Gold rule",start,end,CX,ybot if ybot is not None else Y_RULE_BOT,bot_w,6,GOLD,100)

# ---------------- Scene 1 ----------------
def scene1(b):
    g=1000; group(b,g,"Scene 1 - Focus is not willpower",S1,S1_END)
    rules(b,g,1000,S1,S1_END)
    aid,sid=b.nid(),b.nid()
    text(b,1001,g,"Headline","Focus is not willpower",S1,S1_END,CX,Y_BASE,HEAD,WHITE,TRACK,[word_animator(b,aid,sid,"characters",24)])
    # letters assemble one after another: each scales up from 80% and pulls into focus
    style_anim(b,1001,sid,"offset","const x=nz(T,0.25,1.85);return mix(-0.24,1,x*x*(3-2*x));")
    sc="return 100*(mix(0.94,1,eob(nz(T,0.3,1.6),1.1))*(1+0.012*nz(T,1.2,3.9)));"
    prop_anim(b,1001,"scaleX",sc); prop_anim(b,1001,"scaleY",sc)
    gid_=b.nid()
    effect(b,1001,"glow",{"glowThreshold":0.7,"glowRadius":120,"glowIntensity":0.2},gid_)
    fx_anim(b,1001,gid_,"glowIntensity","const k=Math.sin(Math.PI*nz(T,0.2,2.2));return 0.06+0.2*k*k;")
    prop_anim(b,1002,"scaleX","return 100*eo4(nz(T,0.2,1.2));")
    prop_anim(b,1003,"scaleX","return 100*eo4(nz(T,0.15,1.3));")
    prop_anim(b,1002,"opacity","return 100*(100*eo4(nz(T,0.2,1.2))>4?1:0)*nz(T,0.2,0.6);")
    prop_anim(b,1003,"opacity","return 60*(100*eo4(nz(T,0.15,1.3))>4?1:0)*nz(T,0.15,0.6);")

# ---------------- Wipe (matte clears scene 1; gold edge rides it) ----------------
def wipe(b):
    t0,t1=WIPE; MW=W+500; d0=(t0-S1)/1000; d1=(t1-S1)/1000
    p0=-MW; p1=W-0.86*MW+12
    m=1910
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":m,"name":"Wipe matte (S1 exit)","insertIndex":0,
           "activeRange":{"start":S1,"duration":S1_END-S1},"transform":tf(p0,0,0,0),
           "rect":{"size":[MW,H],"fillColor":[0,0,0,0],
                   "fillPaint":{"type":"gradient","gradientType":"linear","start":[0,0],"end":[MW,0],
                                "stops":[{"offset":0,"color":[1,1,1,1]},{"offset":0.86,"color":[1,1,1,1]},{"offset":1,"color":[1,1,1,0]}]}}})
    prop_anim(b,m,"positionX",f"return {p0}+({p1}-({p0}))*eio(nz(T,{d0},{d1}));")
    b.add({"type":"setFxLayerTrackMatte","compositionId":"main","layerId":1000,"matteLayerId":m,"mode":"alphaInverted"})
    # travelling gold edge: a thin vertical line that fades out toward top and bottom (a designed shape, not a bare hairline)
    e=1911
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":e,"name":"Wipe edge","insertIndex":0,
           "activeRange":{"start":t0-80,"duration":(t1-t0)+160},"transform":tf(0,CY,4,H*0.4,100,100,0,95),
           "rect":{"size":[8,H*0.8],"fillColor":[0,0,0,0],
                   "fillPaint":{"type":"gradient","gradientType":"linear","start":[0,0],"end":[0,H*0.8],
                                "stops":[{"offset":0,"color":[0.86,0.72,0.46,0]},{"offset":0.5,"color":[0.95,0.8,0.52,1]},{"offset":1,"color":[0.86,0.72,0.46,0]}]}}})
    code=f"const x={p0}+({p1}-({p0}))*eio(nz(T,0.08,{(t1-t0)/1000+0.08}));return x+{0.93*MW};"
    prop_anim(b,e,"positionX",code)
    e2=1912
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":e2,"name":"Wipe edge glow","insertIndex":0,
           "activeRange":{"start":t0-80,"duration":(t1-t0)+160},"transform":tf(0,CY,40,H*0.4,100,100,0,20),
           "rect":{"size":[80,H*0.8],"fillColor":[0.95,0.8,0.52,1]}})
    effect(b,e2,"gaussianBlur",{"blurriness":56})
    prop_anim(b,e2,"positionX",code)
    prop_anim(b,e2,"opacity",f"return 22*Math.sin(Math.PI*nz(T,0.08,{(t1-t0)/1000+0.08}));")
    prop_anim(b,e,"opacity",f"return 95*Math.sin(Math.PI*nz(T,0.08,{(t1-t0)/1000+0.08}));")

# ---------------- Scene 2 (stacked, so it does not repeat scene 1's layout) ----------------
S2_B1 = CY - 30          # first baseline
S2_LEAD = 335
def scene2(b):
    g=2000; group(b,g,"Scene 2 - Removing options",S2,S2_END)
    ytop = S2_B1 - 219 - 110
    ybot = S2_B1 + S2_LEAD + 69 + 100
    rules(b,g,2000,S2,S2_END,top_w=760,bot_w=520,ytop=ytop,ybot=ybot)
    aid,sid=b.nid(),b.nid()
    a = word_animator(b,aid,sid,"words",30)
    text(b,2001,g,"Headline","It\u2019s about\nremoving options",S2,S2_END,CX,S2_B1,HEAD,WHITE,TRACK,[a])
    b.acts[-1]["sourceText"]["leading"]=S2_LEAD
    style_anim(b,2001,sid,"offset","const x=nz(T,0.4,1.7);return mix(-0.30,1,x*x*(3-2*x));")
    sc="return 100*(mix(0.93,1,eob(nz(T,0.45,1.5),1.2))*(1+0.010*nz(T,1.4,4.1)));"
    prop_anim(b,2001,"scaleX",sc); prop_anim(b,2001,"scaleY",sc)
    gid_=b.nid()
    effect(b,2001,"glow",{"glowThreshold":0.7,"glowRadius":120,"glowIntensity":0.12},gid_)
    prop_anim(b,2002,"positionX",f"return {CX}+mix(380,0,eo4(nz(T,0.5,1.4)));")
    prop_anim(b,2002,"opacity","return 100*nz(T,0.5,0.9);")
    prop_anim(b,2003,"positionX",f"return {CX}-mix(380,0,eo4(nz(T,0.4,1.3)));")
    prop_anim(b,2003,"opacity","return 60*nz(T,0.4,0.85);")
    prop_anim(b,g,"opacity","return 100*(1-eo3(nz(T,3.15,3.65)));")
