import re,html,time,json,sys,urllib.request,urllib.parse
OUT='/home/user/data/ptab/list.jsonl'
UA={'User-Agent':'Mozilla/5.0 (research; property tax study)'}
def get(u):
    for i in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read().decode('latin-1')
        except Exception as e: time.sleep(5*(i+1))
    raise SystemExit('fail '+u)
f=open(OUT,'a')
for yr in map(int,sys.argv[1:]):
    page=1
    while True:
        q=urllib.parse.urlencode(dict(LName='',FName='',AttyLName='',FirmName='',County='DuPage',Township='',TaxYR=yr,Dockets='C',PIN='Y',offset=(page-1)*50))
        t=get('https://www.ptab.illinois.gov/asi/AdvancedSearch.asp?'+q)
        tot=re.search(r'of (\d+) Records',t); 
        rows=re.findall(r'(?s)<tr[^>]*>(.*?)</tr>',t); n=0
        for r in rows:
            cells=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',c))).strip() for c in re.findall(r'(?s)<td[^>]*>(.*?)</td>',r)]
            if len(cells)>=7 and re.match(r'\d{4}-\d{5}',cells[0]):
                f.write(json.dumps(dict(yr=yr,docket=cells[0],pin=cells[1],name=cells[2],atty=cells[3],county=cells[4],twp=cells[5],close=cells[6]))+'\n'); n+=1
        f.flush(); print(yr,page,n,tot and tot.group(1),flush=True)
        if n==0 or not tot or page*50>=int(tot.group(1)): break
        page+=1; time.sleep(0.4)
