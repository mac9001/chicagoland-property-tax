import duckdb, numpy as np, pandas as pd, lightgbm as lgb, json
c=duckdb.connect('/home/user/work/dup.duckdb'); c.sql("set threads=4")
H0='/mnt/project-files/chicagoland/maps/appeal_finder/regions/models/dup/homes_site.parquet'
R='/mnt/project-files/chicagoland/raw/dupage/'
c.sql(f"create or replace table home as select h.*, coalesce(nullif(p.MULTIPIN_PRIMARYPIN,''),h.pin) bldg from '{H0}' h left join '{R}parcels_2025.parquet' p on p.PIN=h.pin qualify row_number() over (partition by h.pin order by h.av_now desc nulls last)=1")
# county monthly index (median log price by month) for indexing prior sales
c.sql("create or replace table sale_h as select s.*, year(d)+(dayofyear(d)-1)/365.0 t from sale s join home h using(pin)")
print(c.sql("select count(*), count(distinct pin) from sale_h").fetchall())
S=c.sql("""select s.pin, s.d, s.t, s.price, h.* exclude(pin),
  (select arg_max(p.price, p.d) from sale_h p where p.pin=s.pin and p.d < s.d - interval 180 day) prev_p,
  (select max(p.t) from sale_h p where p.pin=s.pin and p.d < s.d - interval 180 day) prev_t
 from sale_h s join home h using(pin)""").df()
H=c.sql("""select h.*, (select arg_max(p.price,p.d) from sale_h p where p.pin=h.pin) prev_p, (select max(p.t) from sale_h p where p.pin=h.pin) prev_t from home h""").df()
# time index: median log price by quarter, smoothed
S['q']=np.floor(S.t*4)/4; idx=S.groupby('q').price.apply(lambda v: np.median(np.log(v))); idx=idx.rolling(3,center=True,min_periods=1).mean()
qi=lambda t: np.interp(t, idx.index.values+0.125, idx.values)
for D,tt in ((S,S.t.values),):
    D['prev_idx']=np.where(D.prev_p.notna(), np.log(D.prev_p.astype(float))+qi(tt)-qi(D.prev_t.fillna(2020).values), np.nan)
CAT=['twp_name','nbhd']; NUM=['lon','lat','land_sf','bldg_sf','is_condo_i','prev_idx','prev_age']
cats={k:pd.Index(sorted(H[k].dropna().astype(str).unique())) for k in CAT}
def prep(D,t):
    Z=pd.DataFrame({k:pd.Categorical(D[k].astype('string'),categories=cats[k]) for k in CAT})
    Z['lon']=D.lon.values; Z['lat']=D.lat.values; Z['land_sf']=D.land_sf.values; Z['bldg_sf']=D.bldg_sf.values
    Z['is_condo_i']=D.is_condo.astype(float).values
    Z['prev_idx']=D.prev_idx.values; Z['prev_age']=(np.asarray(t)-D.prev_t.values)
    Z['t']=np.asarray(t,dtype=float); return Z.astype({k:'float32' for k in NUM+['t']})
fold=lambda p:(pd.util.hash_pandas_object(p,index=False).values%5).astype(int)
S['f']=fold(S.pin); XS=prep(S,S.t); y=np.log(S.price.values)
med=S.groupby('nbhd').price.transform('median'); keep=(np.abs(np.log(S.price/med))<1.6).values
P=dict(objective='huber',alpha=0.6,learning_rate=0.05,num_leaves=127,min_data_in_leaf=15,feature_fraction=0.9,bagging_fraction=0.8,bagging_freq=1,cat_smooth=20,verbose=-1,num_threads=4)
oof=np.full(len(S),np.nan); models=[]
for f in range(5):
    tr=(S.f!=f).values&keep; m=lgb.train(P,lgb.Dataset(XS[tr],y[tr]),1200); te=(S.f==f).values; oof[te]=m.predict(XS[te]); models.append(m)
e=np.exp(oof-y); ae=np.abs(e-1)
rep={'n_sales':int(len(S)),'mdape':float(np.median(ae)),'mdape_recent':float(np.median(ae[S.t>2023])),
     'mdape_house':float(np.median(ae[(~S.is_condo).values])),'mdape_condo':float(np.median(ae[S.is_condo.values])),
     'mdape_prev':float(np.median(ae[S.prev_p.notna().values])),'mdape_noprev':float(np.median(ae[S.prev_p.isna().values]))}
print(rep)
print(pd.Series(models[0].feature_importance('gain'),index=XS.columns).sort_values(ascending=False))
H['f']=fold(H.pin); E=[]
for Y in range(2020,2027):
    H['prev_idx']=np.where(H.prev_p.notna(), np.log(H.prev_p.astype(float))+qi(np.full(len(H),float(Y)))-qi(H.prev_t.fillna(2020).values), np.nan)
    XH=prep(H,np.full(len(H),float(Y))); v=np.full(len(H),np.nan)
    for f in range(5): th=(H.f==f).values; v[th]=np.exp(models[f].predict(XH[th]))
    E.append(pd.DataFrame({'pin':H.pin,'yr':Y,'emv':v})); print(Y,np.median(v))
c.register('e',pd.concat(E)); c.sql("create or replace table emv as select * from e")
c.register('so',pd.DataFrame({'pin':S.pin,'d':S.d,'price':S.price,'emv_oof':np.exp(oof)})); c.sql("create or replace table sale_oof as select * from so")
json.dump(rep,open('/home/user/work/avm.json','w'),indent=1)
