from lib import *
import math

DUR = 16000

def effect(b, lid, eff, params, eid=None):
    eid = eid or b.nid()
    e = dict(params); e["type"] = eff
    b.add({"type":"addFxLayerEffect","compositionId":"main","layerId":lid,"effectId":eid,"effect":e})
    return eid

def prop_anim(b, lid, ptype, code):
    b.add({"type":"setFxPropertyAnimator","compositionId":"main","property":{"layerId":lid,"propertyType":ptype},
           "animator":{"type":"jsScript","layerTimeJsCode":js(code)}, "dependencies":[]})

def backdrop(b):
    AR = {"start":0,"duration":DUR}
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":1,"name":"Charcoal base","insertIndex":0,
           "activeRange":AR,"transform":tf(),"rect":{"size":[W,H],"fillColor":CHARCOAL}})
    # soft radial gradient glow (cool, off-centre top)
    b.add({"type":"createFxRectLayer","compositionId":"main","layerId":2,"name":"Soft gradient","insertIndex":0,
           "activeRange":AR,"transform":tf(),
           "rect":{"size":[W,H],"fillColor":[0,0,0,0],
                   "fillPaint":{"type":"gradient","gradientType":"radial","start":[CX,CY-260],"end":[CX+2300,CY-260],
                                "stops":[{"offset":0,"color":[0.20,0.225,0.27,1]},{"offset":0.55,"color":[0.11,0.12,0.145,0.55]},{"offset":1,"color":[0.06,0.065,0.075,0]}]}}})
    # volumetric rays
    gid = 3
    b.add({"type":"createFxGroupLayer","compositionId":"main","layerId":gid,"name":"Light rays","insertIndex":0,
           "activeRange":AR,"transform":tf()})
    rays = [(-300,0.0,0.040,300),(500,1.7,0.030,220),(1350,3.1,0.048,380),(2300,4.4,0.030,240),(3150,5.6,0.038,320)]
    for i,(x0,ph,op,wd) in enumerate(rays):
        lid = 10+i
        b.add({"type":"createFxRectLayer","compositionId":"main","layerId":lid,"parentLayerId":gid,"name":f"Ray {i+1}","insertIndex":0,
               "activeRange":AR,"transform":tf(x0,-300,wd/2,0,100,100,-27,op*100),
               "rect":{"size":[wd,3600],"fillColor":[0.70,0.80,1.0,1],"fillPaint":{"type":"gradient","gradientType":"linear",
                      "start":[0,0],"end":[wd,0],"stops":[{"offset":0,"color":[0.7,0.8,1,0]},{"offset":0.5,"color":[0.78,0.86,1,1]},{"offset":1,"color":[0.7,0.8,1,0]}]}}})
        prop_anim(b, lid, "positionX", f"return {x0}+Math.sin(T*0.22+{ph})*170;")
        prop_anim(b, lid, "opacity", f"return {op*100}*(0.7+0.3*Math.sin(T*0.31+{ph*1.7}));")
    effect(b, gid, "gaussianBlur", {"blurriness":70})
    b.add({"type":"updateGroupLayer","compositionId":"main","layerId":gid,"values":{"blendMode":"screen"}})

def bokeh(b):
    """Out-of-focus dust motes: a shallow depth-of-field layer drifting behind the type."""
    import random
    rnd=random.Random(5)
    gid=4
    b.add({"type":"createFxGroupLayer","compositionId":"main","layerId":gid,"name":"Bokeh (depth of field)","insertIndex":0,
           "activeRange":{"start":0,"duration":DUR},"transform":tf()})
    for i in range(16):
        lid=30+i; d=rnd.uniform(46,130); x=rnd.uniform(0,W); y=rnd.uniform(0,H)
        col=[0.80,0.86,1.0,1] if rnd.random()<0.8 else [0.95,0.82,0.55,1]
        op=rnd.uniform(5,13)
        b.add({"type":"createFxRectLayer","compositionId":"main","layerId":lid,"parentLayerId":gid,"name":f"Mote {i+1}","insertIndex":0,
               "activeRange":{"start":0,"duration":DUR},"transform":tf(x,y,d/2,d/2,100,100,0,op),
               "rect":{"size":[d,d],"fillColor":col,"roundness":d/2}})
        vx=rnd.uniform(-26,26); vy=-rnd.uniform(10,40); ph=rnd.uniform(0,6.28)
        prop_anim(b,lid,"positionX",f"return {x:.0f}+{vx:.1f}*T+Math.sin(T*0.4+{ph:.2f})*50;")
        prop_anim(b,lid,"positionY",f"return {y:.0f}+{vy:.1f}*T;")
        prop_anim(b,lid,"opacity",f"return {op:.1f}*(0.65+0.35*Math.sin(T*0.5+{ph:.2f}));")
    effect(b,gid,"gaussianBlur",{"blurriness":16})
    b.add({"type":"updateGroupLayer","compositionId":"main","layerId":gid,"values":{"blendMode":"screen"}})

def grade(b):
    gid = 900
    b.add({"type":"createFxAdjustmentLayer","compositionId":"main","layerId":gid,"name":"Grade + bloom","insertIndex":0,
           "activeRange":{"start":0,"duration":DUR},"transform":tf()})
    effect(b, gid, "halation", {"threshold":0.72,"radius":38,"intensity":0.55,"tintRed":0.85,"tintGreen":0.9,"tintBlue":1.0})
    effect(b, gid, "primaryGrade", {"semanticVersion":1,"temperature":-0.12,"tint":0,"exposure":0,"contrast":0.10,"highlights":-0.05,"shadows":0.02,"whites":0,"blacks":0.02,"saturation":-0.22,"vibrance":0})
    effect(b, gid, "vignette", {"amount":-0.45,"feather":0.8,"radius":0.9})
    effect(b, gid, "grain", {"amount":0.025,"size":1.6,"softness":0.5,"seed":3})
