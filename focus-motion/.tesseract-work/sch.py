import json,sys
A=json.load(open('action.schema.json'))['$defs']; D=json.load(open('doc.schema.json'))['$defs']
def res(r):
    n=r.split('/')[-1]; return (A.get(n) or D.get(n)),n
def comp(s,depth=0,maxd=3):
    if not isinstance(s,dict): return s
    if '$ref' in s:
        t,n=res(s['$ref'])
        return n if depth>=maxd else {'<'+n+'>':comp(t,depth+1,maxd)}
    out={}
    for k,v in s.items():
        if k in('title','description','additionalProperties'): continue
        if k=='properties': out['P']={pk:comp(pv,depth,maxd) for pk,pv in v.items()}
        elif k in('anyOf','oneOf'): out[k]=[comp(x,depth,maxd) for x in v]
        elif k=='items': out[k]=comp(v,depth,maxd)
        elif k=='prefixItems': out[k]=[comp(x,depth,maxd) for x in v]
        else: out[k]=v
    return out
if __name__=='__main__':
    name=sys.argv[1]; md=int(sys.argv[2]) if len(sys.argv)>2 else 1
    src=A if name in A else D
    print(json.dumps(comp(src[name],0,md),separators=(',',':')))
