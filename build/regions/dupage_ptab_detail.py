import re,html,time,json,csv,urllib.request,urllib.parse,os
from concurrent.futures import ThreadPoolExecutor
OUT='/home/user/data/ptab/details.jsonl'
done=set()
if os.path.exists(OUT):
    for l in open(OUT): done.add(json.loads(l)['docket'])
UA={'User-Agent':'Mozilla/5.0 (research; property tax study)'}
def get(u):
    for i in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read().decode('latin-1')
        except Exception: time.sleep(5*(i+1))
    return None
def one(r):
    u='https://www.ptab.illinois.gov/asi/PropertyDetails.asp?'+urllib.parse.urlencode(dict(proppin=r['pin'],docketno=r['docket']))
    t=get(u); time.sleep(0.3)
    if t is None: return None
    s=re.sub(r'(?s)<script.*?</script>|<style.*?</style>','',t); s=re.sub(r'<[^>]+>',' | ',s); s=re.sub(r'(\s*\|\s*)+',' | ',html.unescape(s))
    return dict(docket=r['docket'],pin=r['pin'],yr=r['yr'],txt=s[s.find('Docket No'):][:1500])
rows=[r for r in csv.DictReader(open('/home/user/data/ptab/res_dockets.csv')) if r['docket'] not in done]
f=open(OUT,'a'); n=0
with ThreadPoolExecutor(6) as ex:
    for d in ex.map(one,rows):
        if d: f.write(json.dumps(d)+'\n'); n+=1
        if n%200==0: f.flush(); print(n,len(rows),flush=True)
print('done',n)
