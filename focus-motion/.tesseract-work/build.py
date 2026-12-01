import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import scenes_bg as B, scenes_text as S, scenes_story as ST

def build(path=DOC, scenes=("1","2","3","4","5")):
    if os.path.exists(path): os.remove(path)
    run("project","create","--project",path,"--width",str(W),"--height",str(H))
    run("project","import-font","--project",path,"--file",ROOT+"/Fonts/InterTight-VF.ttf")
    b=Build(); b.add({"type":"updateFxComposition","compositionId":"main","startTimeMs":0,"durationMs":B.DUR})
    B.backdrop(b); B.bokeh(b)
    if "1" in scenes: S.scene1(b)
    if "2" in scenes: S.scene2(b); S.wipe(b)
    if "3" in scenes: ST.scene3(b)
    if "4" in scenes: ST.scene4(b)
    if "5" in scenes: ST.scene5(b)
    ST.finale(b); B.grade(b)
    r=run("project","apply","--project",path,"--actions",b.flush("build"))
    return r
if __name__=="__main__":
    path=sys.argv[1] if len(sys.argv)>1 else DOC
    build(path); print("built",path)
