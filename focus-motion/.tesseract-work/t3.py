import sys; sys.path.insert(0,'.')
from lib import *; import scenes_bg as B, scenes_text as S, os
P=WORK+"/scratch/t3.tsrct"
if os.path.exists(P): os.remove(P)
run("project","create","--project",P,"--width",str(W),"--height",str(H))
run("project","import-font","--project",P,"--file",ROOT+"/Fonts/InterTight-VF.ttf")
b=Build(); b.add({"type":"updateFxComposition","compositionId":"main","startTimeMs":0,"durationMs":B.DUR})
B.backdrop(b); S.scene1(b); S.scene2(b); S.wipe(b); B.grade(b)
r=run("project","apply","--project",P,"--actions",b.flush("t3")); print(r.stdout[-160:])
r=run("filmstrip","--project",P,"--timestamps-ms","150,500,800,1100,1600,3300,3600,3800,3950,4100,4300,4700,5200,6800","--items-per-row","4","--tile-width","640","--tile-height","360","--output",WORK+"/scratch/t3.png"); print(r.stdout[-160:])
