import requests,re,json,os,sys,time,threading,html,concurrent.futures as cf
OUT='/home/user/raw/will/tr'
A=json.load(open('/home/user/raw/will/gis_attrs.json'))
allp=sorted({a['PIN'] for a in A if a.get('PIN') and len(a['PIN'])==16})
res=[p for p in allp if any(True for _ in [0])]
R={a['PIN'] for a in A if a.get('Property_Class')=='R'}
pins=sorted(allp,key=lambda p:(p not in R,p))  # residential first, then everything else
done=set()
for f in os.listdir(OUT):
    if f.endswith('.jsonl'):
        for l in open(os.path.join(OUT,f)):
            try: done.add(json.loads(l)['pin'])
            except: pass
todo=[p for p in pins if p not in done]
print('total',len(pins),'done',len(done),'todo',len(todo),flush=True)
def clean(t): return re.sub(r'(&nbsp;|&#160;|\s)+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'(?s)<(style|script).*?</\1>','',t)))).strip()
def parse(p,t):
    tx=clean(t); d={'pin':p}
    m=re.search(r'Previous PIN (\S+) (\d{4}(?: \d{4})*) LAND/LOT',tx)
    m2=re.search(r'Township Previous PIN (.*?) (\d{4}(?: \d{4})*) LAND/LOT',tx)
    if not m2: d['missing']=1; return d
    head=m2.group(1); yrs=[int(y) for y in m2.group(2).split()]
    d['twp_prev']=head
    def row(lbl,nxt):
        mm=re.search(re.escape(lbl)+r' (.*?) '+re.escape(nxt),tx)
        return mm.group(1).split() if mm else None
    d['yrs']=yrs
    for lbl,nxt,k in [('LAND/LOT','BUILDING','land'),('BUILDING','FARMLAND','bldg'),('FARMLAND','FARM BLD','fland'),('FARM BLD','EQ-TOTAL','fbldg'),('EQ-TOTAL','OPEN SPC','tot'),('OPEN SPC','EXEMPTNS','osp'),('EXEMPTNS','NET EAV','exe'),('NET EAV','TAX RATE','net'),('TAX RATE','TAX CODE','rate'),('TAX CODE','R E TAX','tc'),('R E TAX','TAX BILLED','tax')]:
        d[k]=row(lbl,nxt)
    return d
lock=threading.Lock()
fo=open(os.path.join(OUT,f'part_{int(time.time())}.jsonl'),'a')
loc=threading.local()
stats={'n':0,'err':0,'t':time.time()}
def work(p):
    if not hasattr(loc,'s'): loc.s=requests.Session(); loc.s.headers['User-Agent']='Mozilla/5.0'
    for k in range(5):
        try:
            r=loc.s.get('https://willtax.willcounty.gov/maintax/CCALM11?'+p,timeout=60)
            if r.status_code==200: d=parse(p,r.text); break
        except Exception: pass
        time.sleep(3*(k+1))
    else:
        with lock: stats['err']+=1
        return
    with lock:
        fo.write(json.dumps(d)+'\n'); stats['n']+=1
        if stats['n']%5000==0:
            fo.flush(); el=time.time()-stats['t']; print(stats['n'],'err',stats['err'],round(stats['n']/el,2),'/s',flush=True)
W=int(sys.argv[1]) if len(sys.argv)>1 else 4
with cf.ThreadPoolExecutor(W) as ex: list(ex.map(work,todo))
fo.close(); print('finished',stats,flush=True)
