"""Helpers for generating the Focus motion graphic as Tesseract action batches."""
import json, subprocess, os, sys

TSRCT = os.path.expanduser("~/.local/share/Tesseract/bin/tsrct")
ROOT = "/home/user/Cortex-UI/focus-motion"
WORK = ROOT + "/.tesseract-work"
DOC = ROOT + "/Focus.tsrct"
W, H = 3840, 2160
CX, CY = W // 2, H // 2
FPS = 60

# palette (extended sRGB, 0..1)
CHARCOAL = [0.062, 0.066, 0.075, 1]
WHITE = [1.0, 1.0, 1.0, 1]
OFFWHITE = [0.93, 0.94, 0.955, 1]
GOLD = [0.86, 0.72, 0.46, 1]
SILVER = [0.74, 0.79, 0.86, 1]

FONT_FAMILY = "Inter Tight"
FONT_STYLE = "Bold"

# JS helper prelude shared by every script animator (pure functions of time)
PRE = (
    "const cl=(x,a,b)=>Math.min(b,Math.max(a,x));"
    "const nz=(t,a,b)=>cl((t-a)/(b-a),0,1);"
    "const eo4=x=>1-Math.pow(1-x,4);"
    "const eo3=x=>1-Math.pow(1-x,3);"
    "const eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;"
    "const eob=(x,k)=>{const c1=k===undefined?1.4:k,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2)};"
    "const mix=(a,b,x)=>a+(b-a)*x;"
    "const T=input.time.seconds;"
)


def js(body):
    return PRE + body


class Build:
    def __init__(self):
        self.acts = []
        self.next_id = 20000

    def nid(self):
        self.next_id += 50
        return self.next_id

    def add(self, a):
        self.acts.append(a)
        return a

    def flush(self, name):
        p = f"{WORK}/{name}.json"
        json.dump(self.acts, open(p, "w"))
        self.acts = []
        return p


def tf(x=0, y=0, ax=0, ay=0, sx=100, sy=100, rot=0, op=100):
    return {"anchorPoint": [ax, ay], "position": [x, y], "scale": [sx, sy], "rotation": rot, "opacity": op}


def run(*args, check=True):
    r = subprocess.run([TSRCT, *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        print("CMD FAIL:", " ".join(args)[:200])
        print(r.stdout[-1500:])
        print(r.stderr[-2500:])
        sys.exit(1)
    return r
