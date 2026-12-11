import pdfplumber,re,sys,json,concurrent.futures as cf
def parse(y):
    out=[];twp=None;cur=None
    with pdfplumber.open(f'/home/user/raw/will/bor/bor{y}.pdf') as p:
        for pg in p.pages:
            t=pg.extract_text(layout=True) or ''
            for l in t.split('\n'):
                m=re.match(r'\s*(\d\d)\s+--\s+(.+?)\s*$',l)
                if m: twp=m.group(2).strip(); continue
                m=re.match(r'\s*(\d\d-\d\d-\d\d-\d\d\d-\d\d\d-\d\d\d\d)\s+AR:\s+([\d,\s]+)$',l)
                if m:
                    cur={'year':y,'twp':twp,'pin':m.group(1).replace('-',''),'ar':[int(x.replace(',','')) for x in m.group(2).split()]}; continue
                m=re.search(r'BR:\s+([\d,\s]+)$',l)
                if m and cur:
                    cur['br']=[int(x.replace(',','')) for x in m.group(1).split()]; out.append(cur); cur=None
    return out
with cf.ProcessPoolExecutor(5) as ex:
    allr=[r for rs in ex.map(parse,range(2017,2026)) for r in rs]
json.dump(allr,open('/home/user/raw/will/bor/bor_rows.json','w'))
import collections
c=collections.Counter(r['year'] for r in allr); print(sorted(c.items()))
