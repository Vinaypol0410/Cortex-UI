import sys; sys.path.insert(0,'.')
from lib import *
import os
P=WORK+"/scratch/t1.tsrct"
if os.path.exists(P): os.remove(P)
run("project","create","--project",P,"--width",str(W),"--height",str(H))
r=run("project","import-font","--project",P,"--file",ROOT+"/Fonts/InterTight-VF.ttf")
b=Build()
D=4000
b.add({"type":"updateFxComposition","compositionId":"main","startTimeMs":0,"durationMs":D})
b.add({"type":"createFxRectLayer","compositionId":"main","layerId":1,"name":"bg","activeRange":{"start":0,"duration":D},"transform":tf(),"rect":{"size":[W,H],"fillColor":CHARCOAL}})
b.add({"type":"createFxTextLayer","compositionId":"main","layerId":2,"name":"Headline","insertIndex":0,"activeRange":{"start":0,"duration":D},
 "transform":tf(CX,CY),
 "sourceText":{"text":"Focus is not willpower","fontFamily":FONT_FAMILY,"fontStyle":FONT_STYLE,"fontSize":230,"fillColor":WHITE,"justification":"center","tracking":-4},
 "animators":[{"id":201,"name":"Assemble","opacity":0,"scale":[80,80],"blur":[40,40],"tracking":30,"position":[0,40],
   "selectors":[{"id":202,"start":0,"end":100,"units":"percentage","basedOn":"characters","mode":"add","amount":100,"shape":"rampUp","offset":0}]}]})
p=b.flush("t1a")
print(run("project","apply","--project",P,"--actions",p).stdout[-300:])
# animate selector offset via jsScript
b.add({"type":"setFxLayerStyleAnimator","compositionId":"main","layerId":2,"itemId":202,"propertyName":"offset","dependencies":[],
 "animator":{"type":"jsScript","layerTimeJsCode":js("return mix(0,-100,eio(nz(T,0.2,2.2)));")}})
p=b.flush("t1b")
print(run("project","apply","--project",P,"--actions",p).stdout[-300:])
r=run("filmstrip","--project",P,"--timestamps-ms","0,500,900,1300,1700,2100,2500,3500","--items-per-row","4","--tile-width","480","--tile-height","270","--output",WORK+"/scratch/t1.png")
print(r.stdout[-200:])
