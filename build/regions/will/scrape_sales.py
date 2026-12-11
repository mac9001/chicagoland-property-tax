import re,time,html,json,os,datetime
from pb import s,form
u='https://www.willcountysoa.com/SalesSearch'
OUT='/home/user/raw/will/sales'
def rows(t):
    i=t.find('id="MainContent_GridView1"'); t=t[i:]
    out=[]
    for tr in re.findall(r'(?s)<tr[^>]*>(.*?)</tr>',t):
        tds=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',x))).strip() for x in re.findall(r'(?s)<td[^>]*>(.*?)</td>',tr)]
        if len(tds)>=6 and re.match(r'\d\d-\d\d-\d\d-\d\d\d-\d\d\d-\d\d\d\d',tds[0]): out.append(tds)
    return out
def month(y,m):
    fn=f'{OUT}/{y}-{m:02d}.json'
    if os.path.exists(fn): return
    a=datetime.date(y,m,1); b=(a.replace(day=28)+datetime.timedelta(days=4)).replace(day=1)-datetime.timedelta(days=1)
    r=s.get(u); d=form(r.text)
    d.update({'ctl00$MainContent$mSdate':a.isoformat(),'ctl00$MainContent$mEdate':b.isoformat(),'ctl00$MainContent$mSalesS':'10000','ctl00$MainContent$bc':'1','ctl00$MainContent$BtnSearch':'Search'})
    r2=s.post(u,data=d); t=r2.text; allr=rows(t); pg=1
    while True:
        if f"Page${pg+1}" not in t: break
        d=form(t); d['__EVENTTARGET']='ctl00$MainContent$GridView1'; d['__EVENTARGUMENT']=f'Page${pg+1}'
        for k in range(4):
            try: t=s.post(r2.url,data=d,timeout=60).text; break
            except Exception: time.sleep(5)
        pg+=1; allr+=rows(t)
    json.dump(allr,open(fn,'w')); print(y,m,pg,len(allr),flush=True)
for y in range(2026,2018,-1):
    for m in range(12,0,-1):
        if datetime.date(y,m,1)>datetime.date.today(): continue
        month(y,m)
