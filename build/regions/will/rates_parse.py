import pdfplumber,re,json
out={}
cur=None
with pdfplumber.open('/home/user/raw/will/rates/all2025.pdf') as p:
    for pg in p.pages:
        for l in (pg.extract_text() or '').split('\n'):
            m=re.match(r'TAX CODE (\d{4}) TOTAL RATE ([\d.]+)',l)
            if m: cur=m.group(1); out[cur]={'rate':float(m.group(2)),'bodies':[]}; continue
            m=re.match(r'(\d{3}) (\d{4}) (.+?) ([\d.]+) ([\d.]+)$',l)
            if m and cur: out[cur]['bodies'].append(m.group(3).strip())
json.dump(out,open('/home/user/raw/will/rates/rates2025.json','w'))
print(len(out)); import itertools
for k in list(out)[:3]: print(k,out[k])
