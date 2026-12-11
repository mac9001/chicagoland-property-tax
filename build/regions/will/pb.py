import requests,re,sys,html
s=requests.Session(); s.headers['User-Agent']='Mozilla/5.0'
def form(t):
    return {m.group(1):html.unescape(m.group(2)) for m in re.finditer(r'<input[^>]*name="(__[A-Z]+)"[^>]*value="([^"]*)"',t)}
def post(url,t,target,extra=None):
    d=form(t); d['__EVENTTARGET']=target; d['__EVENTARGUMENT']=''
    if extra: d.update(extra)
    return s.post(url,data=d,allow_redirects=True)
if __name__=='__main__':
    u='https://www.willcountysoa.com/PropertySearchPortal'
    r=s.get(u)
    for tg in sys.argv[1:]:
        r2=post(u,r.text,tg)
        print('==',tg,r2.url,r2.status_code,r2.headers.get('content-type'),len(r2.content))
        t=r2.text
        print(re.findall(r'href="([^"]+)"',t)[-60:])
        print(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',re.sub(r'(?s)<(style|script).*?</\1>','',t)))[-2500:])
