import duckdb, numpy as np, pandas as pd, lightgbm as lgb, json
from sklearn.metrics import roc_auc_score, brier_score_loss
c=duckdb.connect('/tmp/appeal_lake/work.duckdb'); c.sql("set threads=4; set memory_limit='10GB'")
X={2025:'/tmp/lake/xl/1zfpsafm9VhWJOK_ZhseYrHC3CICpUnXD.parquet',2024:'/tmp/lake/xl/16o88ks9TuUg3MXOHSzuoT4xqZYuywc4w.parquet'}
n=lambda col: f"try_cast(nullif(nullif(nullif({col},''),'nan'),'None') as double)"
s=lambda col: f"nullif(nullif(nullif(trim({col}),''),'nan'),'None')"
for y,f in X.items():
    c.sql(f"""create or replace table x{y} as select regexp_replace(PIN,'[^0-9]','','g') pin, {s('township')} twp_name, {s('nghbr_num')} nbhd, {s('nghbr_desc')} nbhd_desc,
      {s('land_use_code')} luc, {s('style_desc')} style, {s('condition')} cond, {s('qual_grade')} qgrade, {s('central_air')} air,
      coalesce({n('total_sfla')},{n('sfla_r')},{n('liv_sq_ft')}) bldg_sf, coalesce({n('lot_area_sf')},{n('deeded_acres')}*43560) land_sf_x,
      {n('improve_year_built')} yrblt, {n('bedroom_count')} beds, {n('full_baths')} fbath, {n('half_baths')} hbath,
      {n('bsmt_sq_ft')} bsmt_sf, {n('bsmt_sq_ft_fin')} bsmt_fin, {n('garage_size')} garage, {n('fireplace_stk_open')} frpl,
      {n('assess_total_assyr')} av_y, {n('blue_totl')} av_blue, {n('assess_total_taxyr')} av_prev_final, {n('mkt_total_assyr')} mkt_y,
      {n('tax_rate')} rate, {n('real_estate_tax')} bill, {n('ex_amt_ltb')} exe_amt, {n('eq_val_ltb')} eav_ltb,
      {s('situs_addr_line_1')} addr, {s('situs_addr_city')} city, {s('tax_code')} tax_code,
      {n('sale_amt1')} p1, try_cast({s('sale_date1')} as date) d1, {s('transtype1')} tt1, {n('sale_amt2')} p2, try_cast({s('sale_date2')} as date) d2, {s('transtype2')} tt2
      from '{f}' where rec_typ='p'""")
c.sql("""create or replace table home as
select x.*, g.lon, g.lat, coalesce(x.land_sf_x, g.sqft) land_sf, upper(coalesce(x.style,'')) like '%CONDO%' is_condo,
  left(x.twp_name,0)||replace(x.twp_name,'TOWNSHIP OF ','') twp
from x2025 x left join geo2 g using(pin) where x.luc like '40%'""")
print(c.sql("select count(*), count(lon), count(bldg_sf), avg(is_condo::int), median(av_y), median(mkt_y/av_y) from home").fetchall())
# sales
c.sql("""create or replace table sale as
with s as (select pin, p1 price, d1 d, tt1 tt from x2025 union all select pin,p2,d2,tt2 from x2025 union all select pin,p1,d1,tt1 from x2024 union all select pin,p2,d2,tt2 from x2024)
select distinct pin, price, d from s where price between 30000 and 15000000 and year(d) between 2014 and 2026
  and (tt is null or tt ilike '%WARRANTY%' or tt ilike '%TRUST%')""")
print(c.sql("select count(*), count(distinct pin) from sale").fetchall())
CAT=['twp','nbhd','style','cond','qgrade','air']; NUM=['lon','lat','bldg_sf','land_sf','yrblt','beds','fbath','hbath','bsmt_sf','bsmt_fin','garage','frpl']
S=c.sql("select s.pin, s.price, s.d, year(s.d)+(dayofyear(s.d)-1)/365.0 t, h.* exclude(pin) from sale s join home h using(pin)").df()
H=c.sql("select * from home").df()
cats={k:pd.Index(sorted(H[k].dropna().astype(str).unique())) for k in CAT}
def prep(D,t):
    Z=pd.DataFrame({k:pd.Categorical(D[k].astype('string'),categories=cats[k]) for k in CAT})
    for k in NUM: Z[k]=pd.to_numeric(D[k],errors='coerce').astype('float32')
    Z['age']=(np.asarray(t)-Z['yrblt']).astype('float32'); Z['t']=np.asarray(t,dtype='float32'); return Z
fold=lambda p:(pd.util.hash_pandas_object(p,index=False).values%5).astype(int)
S['f']=fold(S.pin); XS=prep(S,S.t); y=np.log(S.price.values)
med=S.groupby('nbhd').price.transform('median'); keep=(np.abs(np.log(S.price/med))<1.6).values
P=dict(objective='huber',alpha=0.6,learning_rate=0.05,num_leaves=63,min_data_in_leaf=20,feature_fraction=0.8,bagging_fraction=0.8,bagging_freq=1,cat_smooth=20,verbose=-1,num_threads=4)
oof=np.full(len(S),np.nan); models=[]
for f in range(5):
    tr=(S.f!=f).values&keep; m=lgb.train(P,lgb.Dataset(XS[tr],y[tr]),900); te=(S.f==f).values; oof[te]=m.predict(XS[te]); models.append(m)
e=np.exp(oof-y); print('sales',len(S),'MdAPE',np.median(np.abs(e-1)), 'recent', np.median(np.abs(e[S.t>2022]-1)))
H['f']=fold(H.pin); E=[]
for Y in (2023,2024,2025,2026):
    XH=prep(H,np.full(len(H),float(Y))); v=np.full(len(H),np.nan)
    for f in range(5): th=(H.f==f).values; v[th]=np.exp(models[f].predict(XH[th]))
    E.append(pd.DataFrame({'pin':H.pin,'yr':Y,'emv':v})); print(Y,np.median(v))
c.register('e',pd.concat(E)); c.sql("create or replace table emv as select * from e")
c.register('so',pd.DataFrame({'pin':S.pin,'d':S.d,'price':S.price,'emv_oof':np.exp(oof)})); c.sql("create or replace table sale_oof as select * from so")
json.dump({'n_sales':int(len(S)),'mdape':float(np.median(np.abs(e-1)))},open('/tmp/appeal_lake/avm.json','w'))
