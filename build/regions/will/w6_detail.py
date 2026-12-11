"""Will a/ detail shards (compact format): land AV only where the Treasurer record is known; no characteristics."""
import base64,gzip,json,glob,os,duckdb
S='/tmp/appeal_will/site'
c=duckdb.connect('/tmp/appeal_will/work.duckdb',read_only=True)
land=dict(c.execute("select pin,tr_land from tr where tr_land is not null").fetchall())
load=lambda p:json.loads(gzip.decompress(base64.b64decode(open(p,'rb').read())))
n=h=0
for f in sorted(glob.glob(S+'/d/t*.txt')):
    j=load(f);ip=j['cols'].index('pin')
    L=[]
    for r in j['rows']:
        v=land.get(r[ip]);n+=1
        if v is not None: h+=1;v=int(round(v))
        L.append(v)
    out={'cols':None,'n':len(L),'land':L,'dict':{}}
    g=f.replace('/d/','/a/');os.makedirs(os.path.dirname(g),exist_ok=True)
    open(g,'wb').write(base64.b64encode(gzip.compress(json.dumps(out,separators=(',',':')).encode(),9)))
print(n,h)
