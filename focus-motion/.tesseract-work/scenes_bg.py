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
    rays = [(-300,0.0,0.040,520),(500,1.7,0.030,420),(1350,3.1,0.048,640),(2300,4.4,0.030,440),(3150,5.6,0.038,560)]
    for i,(x0,ph,op,wd) in enumerate(rays):
        lid = 10+i
        b.add({"type":"createFxRectLayer","compositionId":"main","layerId":lid,"parentLayerId":gid,"name":f"Ray {i+1}","insertIndex":0,
               "activeRange":AR,"transform":tf(x0,-300,wd/2,0,100,100,-27,op*100),
               "rect":{"size":[wd,3600],"fillColor":[0.70,0.80,1.0,1],"fillPaint":{"type":"gradient","gradientType":"linear",
                      "start":[0,0],"end":[wd,0],"stops":[{"offset":0,"color":[0.7,0.8,1,0]},{"offset":0.5,"color":[0.78,0.86,1,1]},{"offset":1,"color":[0.7,0.8,1,0]}]}}})
        prop_anim(b, lid, "positionX", f"return {x0}+Math.sin(T*0.22+{ph})*170;")
        prop_anim(b, lid, "opacity", f"return {op*100}*(0.7+0.3*Math.sin(T*0.31+{ph*1.7}));")
    effect(b, gid, "gaussianBlur", {"blurriness":150})
    b.add({"type":"updateGroupLayer","compositionId":"main","layerId":gid,"values":{"blendMode":"screen"}})

def bokeh(b):
    """Two out-of-focus mote layers of different depth: far (small, soft) and near (large, very soft)."""
    import random
    rnd=random.Random(5)
    layers=[(4,"Bokeh far (depth of field)",18,(30,70),(5,11),9,0),(5,"Bokeh near (depth of field)",14,(110,230),(3,7),38,100)]
    lid=30
    for gid,name,count,(d0,d1),(o0,o1),blur,_ in layers:
        b.add({"type":"createFxGroupLayer","compositionId":"main","layerId":gid,"name":name,"insertIndex":0,
               "activeRange":{"start":0,"duration":DUR},"transform":tf()})
        for i in range(count):
            lid+=1; d=rnd.uniform(d0,d1); x=rnd.uniform(0,W); y=rnd.uniform(0,H)
            col=[0.80,0.86,1.0,1] if rnd.random()<0.8 else [0.95,0.82,0.55,1]
            op=rnd.uniform(o0,o1)
            b.add({"type":"createFxRectLayer","compositionId":"main","layerId":lid,"parentLayerId":gid,"name":f"Mote {lid}","insertIndex":0,
                   "activeRange":{"start":0,"duration":DUR},"transform":tf(x,y,d/2,d/2,100,100,0,op),
                   "rect":{"size":[d,d],"fillColor":col,"roundness":d/2}})
            vx=rnd.uniform(-26,26)*(1.6 if d>100 else 1); vy=-rnd.uniform(10,40); ph=rnd.uniform(0,6.28)
            prop_anim(b,lid,"positionX",f"return {x:.0f}+{vx:.1f}*T+Math.sin(T*0.4+{ph:.2f})*50;")
            prop_anim(b,lid,"positionY",f"return {y:.0f}+{vy:.1f}*T;")
            prop_anim(b,lid,"opacity",f"return {op:.1f}*(0.65+0.35*Math.sin(T*0.5+{ph:.2f}));")
        effect(b,gid,"gaussianBlur",{"blurriness":blur})
        b.add({"type":"updateGroupLayer","compositionId":"main","layerId":gid,"values":{"blendMode":"screen"}})

def grade(b):
    gid = 900
    b.add({"type":"createFxAdjustmentLayer","compositionId":"main","layerId":gid,"name":"Grade + bloom","insertIndex":0,
           "activeRange":{"start":0,"duration":DUR},"transform":tf()})
    effect(b, gid, "halation", {"threshold":0.84,"radius":64,"intensity":0.34,"tintRed":0.85,"tintGreen":0.9,"tintBlue":1.0})
    effect(b, gid, "primaryGrade", {"semanticVersion":1,"temperature":-0.12,"tint":0,"exposure":0,"contrast":0.10,"highlights":-0.05,"shadows":0.02,"whites":0,"blacks":0.02,"saturation":-0.22,"vibrance":0})
    effect(b, gid, "vignette", {"amount":-0.45,"feather":0.8,"radius":0.9})
    effect(b, gid, "grain", {"amount":0.025,"size":1.6,"softness":0.5,"seed":3})
