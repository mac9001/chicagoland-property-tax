"""Generic site export for a region. Input: a homes parquet with the appeal-finder columns plus
grp (shard key), muni_name, twp_name. Writes idx.txt, t<grp>.txt, summary.json into OUT."""
import duckdb, json, gzip, base64, os, sys
SRC, OUT, LABEL = sys.argv[1], sys.argv[2], sys.argv[3]
TH = float(sys.argv[4]) if len(sys.argv)>4 else .65   # candidate odds threshold
os.makedirs(OUT, exist_ok=True)
c=duckdb.connect(); c.sql("set threads=4")
c.sql(f"create temp table hh as select * from '{SRC}'")
have={r[0] for r in c.sql("describe hh").fetchall()}
PCT=['mv_assessor','avsf','bldg_sf','land_sf','beds','baths','age','bill25','bill_sf','ratio','emv']
cols=['pin','addr','city','class','nbhd','lat','lon','bldg_sf','land_sf','yrblt','beds','baths','type_resd','is_condo',
      'av_mailed','av_cert','emv','ratio','avsf','fair_av','av_over','est_savings','bill25','rate','p_bor','p_ccao',
      'hist','last_sale','last_sale_date','exe','billg','av20']+[f'pc_{m}' for m in PCT]+['pc_billg','pc_billg_sf']
for k in cols:
    if k not in have: c.sql(f"alter table hh add column {k} {'varchar' if k in ('addr','city','class','nbhd','type_resd','hist','exe','last_sale_date') else 'double'}")
for m in PCT+['billg','billg_sf']:
    if f'pc_{m}' in have and m in have: c.sql(f"update hh set pc_{m}=null where {m} is null")
def put(name,obj):
    raw=obj.encode() if isinstance(obj,str) else json.dumps(obj,separators=(',',':')).encode()
    open(os.path.join(OUT,name),'w').write(base64.b64encode(gzip.compress(raw,9)).decode()); return len(raw)
idx=c.sql("select coalesce(addr,'')||'|'||coalesce(city,'')||'|'||pin||'|'||grp from hh order by grp, addr").fetchall()
print('idx raw',put('idx.txt','\n'.join(r[0] for r in idx)))
sel=[]
for k in cols:
    if k in('lat','lon','ratio','p_bor','p_ccao','rate'): sel.append(f'round({k},4)::double')
    elif k in('avsf','baths'): sel.append(f'round({k},2)::double')
    elif k in('emv','fair_av','av_over','est_savings','bill25','billg','av20','av_mailed','av_cert','last_sale','bldg_sf','land_sf','yrblt','beds'): sel.append(f'round({k})::bigint')
    elif k=='is_condo': sel.append('is_condo::int')
    elif k=='last_sale_date': sel.append("strftime(try_cast(last_sale_date as date),'%Y-%m-%d')")
    elif k.startswith('pc_'): sel.append(f'{k}::int')
    else: sel.append(k)
tot=0
for (t,) in c.sql("select distinct grp from hh order by 1").fetchall():
    rows=c.sql(f"select {','.join(sel)} from hh where grp='{t}'").fetchall()
    tot+=put(f't{t}.txt',{'cols':cols,'rows':rows})
print('shards raw',tot)
# town summary
cr=c.sql("select median(ratio) from hh").fetchall()[0][0]
def lvl(key):
    q=f"""select {key} k, count(*) homes, median(mv_assessor) mv_assessor, round(median(emv)) mv_est, round(median(ratio),3) ratio,
      round(median(ratio)/{cr or 1}-1,3) vs_county,
      round(avg((ratio/nullif(nb_ratio,0)>1.1)::int),3) sh_over, round(avg((ratio/nullif(nb_ratio,0)<0.9)::int),3) sh_under,
      sum((p_bor>={TH} and est_savings>=250)::int)::double cand, round(median(p_bor),3) p_bor, round(sum(case when p_bor>={TH} and est_savings>=250 then est_savings end)) sav_total,
      round(median(bill25)) bill, round(median(bill25/nullif(bldg_sf,0)),2) bill_sf, round(median(bldg_sf)) sf, round(median(age)) age,
      round(avg(is_condo::int),3) sh_condo
      from hh where {key} is not null group by 1 order by 1"""
    r=c.sql(q); return {'cols':['k']+r.columns[1:],'rows':[list(x) for x in r.fetchall()]}
nb='nb_ratio' in have
if not nb: c.sql("alter table hh add column nb_ratio double")
S={'muni':lvl('muni_name'),'twp':lvl('twp_name')}
n,cand,sav=c.sql(f"select count(*), sum((p_bor>={TH} and est_savings>=250)::int), sum(case when p_bor>={TH} and est_savings>=250 then est_savings end) from hh").fetchall()[0]
S['county']={'homes':n,'ratio':round(cr,3) if cr else None,'cand':cand or 0,'sav':sav or 0,'label':LABEL}
json.dump(S,open(os.path.join(OUT,'summary.json'),'w'),default=float)
os.system(f"du -sh {OUT}; ls {OUT} | wc -l")
