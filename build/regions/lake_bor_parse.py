import re, sys, glob, pandas as pd
rows=[]
num=lambda s: 0 if s.strip() in('-','') else (-1 if '(' in s else 1)*int(re.sub(r'[^\d]','',s))
pat=re.compile(r'^(T\d\d[A-Z]{3})\s+(\d{10})\s+(\d{8})\s+(.*?)\s+([BC])\s+([\d,()-]+)\s+([\d,()-]+)\s+([\d,()-]+)\s+(\d+)\s*$')
for f in sorted(glob.glob('/tmp/lake/bor/*.txt')):
    yr=int(re.search(r'(20\d\d)_BOR',f).group(1)); bad=0
    for L in open(f):
        if not re.match(r'^T\d\d[A-Z]',L): continue
        m=pat.match(L.rstrip())
        if not m: bad+=1; continue
        t,pin,case,mid,typ,pre,chg,post,luc=m.groups()
        # appellant/agent split on 2+ spaces
        parts=re.split(r'\s{2,}',mid.strip()); appl=parts[0] if parts else ''; agent=parts[1] if len(parts)>1 else ''
        rows.append(dict(tax_year=yr,twp=t,pin=pin,case_no=case,appellant=appl,agent=agent,appeal_type=typ,
                         pre_av=num(pre),change=num(chg),post_av=num(post),luc=int(luc)))
    print(f,yr,'bad',bad)
D=pd.DataFrame(rows); D.to_parquet('/tmp/lake/bor_decisions.parquet')
print(D.groupby('tax_year').agg(n=('pin','size'),win=('change',lambda s:(s<0).mean())))
r=D[D.luc.isin([40,42])]; print('residential',r.groupby('tax_year').agg(n=('pin','size'),win=('change',lambda s:(s<0).mean()),atty=('agent',lambda s:(s!='').mean())))
print(r.groupby(['tax_year','twp']).change.apply(lambda s:(s<0).mean()).unstack(0).round(2))
