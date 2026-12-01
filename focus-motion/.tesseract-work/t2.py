import sys; sys.path.insert(0,'.')
from lib import *; import scenes_bg as S, os
P=WORK+"/scratch/t2.tsrct"
if os.path.exists(P): os.remove(P)
run("project","create","--project",P,"--width",str(W),"--height",str(H))
b=Build(); b.add({"type":"updateFxComposition","compositionId":"main","startTimeMs":0,"durationMs":S.DUR})
S.backdrop(b); S.grade(b)
r=run("project","apply","--project",P,"--actions",b.flush("t2"))
print(r.stdout[-200:])
r=run("preview","--project",P,"--time","3","--output",WORK+"/scratch/t2.png"); print(r.stdout)
