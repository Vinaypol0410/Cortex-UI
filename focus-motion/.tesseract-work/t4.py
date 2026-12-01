import sys; sys.path.insert(0,'.')
from lib import *
import os
P=WORK+"/scratch/t4.tsrct"
if os.path.exists(P): os.remove(P)
run("project","create","--project",P,"--width",str(W),"--height",str(H))
run("project","import-font","--project",P,"--file",ROOT+"/Fonts/InterTight-VF.ttf")
b=Build(); b.add({"type":"updateFxComposition","compositionId":"main","startTimeMs":0,"durationMs":2000})
b.add({"type":"createFxRectLayer","compositionId":"main","layerId":1,"name":"bg","activeRange":{"start":0,"duration":2000},"transform":tf(),"rect":{"size":[W,H],"fillColor":CHARCOAL}})
vals=[-0.5,0,0.5,1.0,1.5,2.0,2.5]
for i,v in enumerate(vals):
    aid,sid=500+i*2,501+i*2
    b.add({"type":"createFxTextLayer","compositionId":"main","layerId":10+i,"name":f"off{v}","insertIndex":0,"activeRange":{"start":0,"duration":2000},
      "transform":tf(CX,250+i*290),
      "sourceText":{"text":"Focus is not willpower","fontFamily":FONT_FAMILY,"fontStyle":FONT_STYLE,"fontSize":150,"fillColor":WHITE,"justification":"center","tracking":7},
      "animators":[{"id":aid,"name":"A","opacity":0,"scale":[80,80],"blur":[46,46],"tracking":26,"position":[0,46],
        "selectors":[{"id":sid,"start":0,"end":24,"units":"percentage","basedOn":"characters","mode":"add","amount":100,"shape":"rampUp","offset":v}]}]})
print(run("project","apply","--project",P,"--actions",b.flush("t4")).stdout[-120:])
print(run("preview","--project",P,"--time","0.5","--output",WORK+"/scratch/t4.png").stdout)
