import duckdb, json, gzip, base64, os
c=duckdb.connect(); O='/tmp/appeal/site/d/'
c.sql("attach '/tmp/appeal/work.duckdb' as w (read_only)")
c.sql("""create temp table hh as select o.* replace (case when b.fb is null then null else o.baths end as baths,
  case when b.fb is null then null else o.pc_baths end as pc_baths) from '/tmp/appeal/homes_2026.parquet' o
  left join (select pin, coalesce(fbath,hbath) fb from w.home where yr=2026) b using(pin)
  where o.class not in ('239','241','290','297')""")
c.sql("""create temp table ex as select pin, string_agg(exemption_type||':'||eav_amount, ',' order by eav_amount desc) exe
  from '/tmp/w/fact.parcel_exemption.parquet' where tax_year=2025 and eav_amount>0 group by 1""")
c.sql("""create temp table tb as select pin, eav eav25 from '/tmp/w/fact.parcel_tax_bill.parquet' where tax_year=2025""")
c.sql("""create temp table hh2 as select hh.*, ex.exe, round(tb.eav25*hh.rate/100) billg, tb.eav25*hh.rate/100/nullif(hh.bldg_sf,0) billg_sf
  from hh left join ex using(pin) left join tb using(pin)""")
c.sql("""create or replace temp table hh as select *, round(100*percent_rank() over (partition by is_condo order by billg))::utinyint pc_billg,
  round(100*percent_rank() over (partition by is_condo order by billg_sf))::utinyint pc_billg_sf from hh2""")
c.sql("update hh set pc_billg=null where billg is null"); c.sql("update hh set pc_billg_sf=null where billg_sf is null")
for m in ['mv_assessor','avsf','bldg_sf','land_sf','beds','age','bill25','bill_sf','ratio','emv']:
    c.sql(f"update hh set pc_{m}=null where {m} is null")
H="hh"
def put(name,obj):
    raw=obj.encode() if isinstance(obj,str) else json.dumps(obj,separators=(',',':')).encode()
    open(O+name,'w').write(base64.b64encode(gzip.compress(raw,9)).decode()); return len(raw)
idx=c.sql(f"select coalesce(addr,'')||'|'||coalesce(city,'')||'|'||pin||'|'||twp from {H} order by twp, addr").fetchall()
print('idx raw',put('idx.txt','\n'.join(r[0] for r in idx)))
PCT=['mv_assessor','avsf','bldg_sf','land_sf','beds','baths','age','bill25','bill_sf','ratio','emv']
cols=['pin','addr','city','class','nbhd','lat','lon','bldg_sf','land_sf','yrblt','beds','baths','type_resd','is_condo',
      'av_mailed','av_cert','emv','ratio','avsf','fair_av','av_over','est_savings','bill25','rate','p_bor','p_ccao',
      'hist','last_sale','last_sale_date','exe','billg']+[f'pc_{m}' for m in PCT]+['pc_billg','pc_billg_sf']
sel=[]
for k in cols:
    if k in('lat','lon'): sel.append(f'round({k},4)::double')
    elif k in('ratio','nb_ratio','p_bor','p_ccao','rate'): sel.append(f'round({k},4)::double')
    elif k in('emv','avsf','nb_avsf','fair_av','av_over','est_savings','bill25','baths','eq'): sel.append(f'round({k},2)::double' if k in('avsf','nb_avsf','baths','eq') else f'round({k})::bigint')
    elif k=='is_condo': sel.append('is_condo::int')
    elif k=='last_sale_date': sel.append("strftime(last_sale_date,'%Y-%m-%d')")
    else: sel.append(k)
tot=0
for (t,) in c.sql(f"select distinct twp from {H} order by 1").fetchall():
    rows=c.sql(f"select {','.join(sel)} from {H} where twp='{t}'").fetchall()
    tot+=put(f't{t}.txt',{'cols':cols,'rows':rows})
print('shards raw',tot)
os.system(f"du -sh {O}; ls -la {O} | head -5")
