import base64,gzip,json,glob,os
SITE='/mnt/project-files/chicagoland/maps/appeal_finder/site'
tot=0
for f in sorted(glob.glob(SITE+'/a/t*.txt')+glob.glob(SITE+'/r/*/a/t*.txt')):
    j=json.loads(gzip.decompress(base64.b64decode(open(f,'rb').read())))
    C=j['cols'];rows=j['rows']
    out={'cols':C[1:],'n':len(rows),'land':[r[1] for r in rows]}
    # bldg_av derivable from AV - land: skip column 2
    D={}
    for k in range(3,12):
        name=C[k];vals=[r[k] for r in rows]
        if all(v is None for v in vals): continue
        if name in('frpl','fb','hb'): out[name]=vals;continue
        d=sorted({v for v in vals if v is not None});idx={v:i for i,v in enumerate(d)}
        out[name]=[idx[v] if v is not None else -1 for v in vals];D[name]=d
    out['dict']=D;out['cols']=None
    s=base64.b64encode(gzip.compress(json.dumps(out,separators=(',',':')).encode(),9))
    g=f.replace('/a/','/a2/');os.makedirs(os.path.dirname(g),exist_ok=True);open(g,'wb').write(s);tot+=len(s)
print(tot/1e6,'MB')
