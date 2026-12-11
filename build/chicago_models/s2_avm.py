# Market value model: LightGBM on clean arm's-length sales; out-of-fold EMV for every PIN-year (Jan 1)
import duckdb, numpy as np, pandas as pd, lightgbm as lgb
c=duckdb.connect('/tmp/appeal_chi/work.duckdb'); c.sql("set threads=4")
W='/tmp/w_chi/'
CAT=['twp','nbhd','class','type_resd','ext_wall','bsmt','bsmt_fin','air','garage','attic','qlty','apts']
NUM=['lon','lat','bldg_sf','land_sf','yrblt','beds','fbath','hbath','rooms','frpl','ncards','bldg_pins','is_parking']
c.sql(f"""create or replace table sale as
select s.pin, s.sale_date, s.sale_price, year(s.sale_date)+ (dayofyear(s.sale_date)-1)/365.0 t, h.*
from '{W}fact.parcel_sale.parquet' s join home h on h.pin=s.pin and h.yr=year(s.sale_date)
where not coalesce(s.is_multisale,false) and coalesce(s.num_parcels_sale,1)=1
  and not s.sale_filter_less_than_10k and not s.sale_filter_deed_type and not s.sale_filter_same_sale_within_365
  and s.sale_price between 30000 and 15000000 and s.class like '2%' and year(s.sale_date) between 2014 and 2026""")
S=c.sql("select * from sale").df()
cats={k:pd.Index([r[0] for r in c.sql(f"select distinct {k}::varchar from home where {k} is not null order by 1").fetchall()]) for k in CAT}
def prep(D,t):
    X=pd.DataFrame({k:pd.Categorical(D[k].astype('string'),categories=cats[k]) for k in CAT})
    for k in NUM: X[k]=pd.to_numeric(D[k],errors='coerce').astype('float32')
    X['age']=(np.asarray(t)-X['yrblt']).astype('float32'); X['t']=np.asarray(t,dtype='float32')
    return X
fold=lambda pins: (pd.util.hash_pandas_object(pins,index=False).values%5).astype(int)
S['f']=fold(S.pin)
XS=prep(S,S.t); y=np.log(S.sale_price.values)
# drop extreme within-nbhd outliers (likely non-market) before training
med=S.groupby(['nbhd','yr']).sale_price.transform('median'); r=np.log(S.sale_price/med)
keep=(r.abs()<1.6).values
print('sales',len(S),'kept',keep.sum())
P=dict(objective='huber',alpha=0.6,learning_rate=0.1,num_leaves=127,min_data_in_leaf=30,feature_fraction=0.8,
       bagging_fraction=0.8,bagging_freq=1,cat_smooth=20,max_cat_to_onehot=8,verbose=-1,num_threads=4)
oof=np.full(len(S),np.nan); models=[]
for f in range(5):
    tr=(S.f!=f).values&keep
    m=lgb.train(P,lgb.Dataset(XS[tr],y[tr]),num_boost_round=600)
    te=(S.f==f).values; oof[te]=m.predict(XS[te])
    models.append(m); m.save_model(f'avm{f}.txt')
    e=oof[te]-y[te]; print(f,'MdAPE',np.median(np.abs(np.expm1(e))),'COD-ish',np.mean(np.abs(e-np.median(e))),flush=True)
    if f==0:
        imp=pd.Series(m.feature_importance('gain'),index=XS.columns).sort_values(ascending=False); print(imp.head(15))
e=np.exp(oof-y); print('overall median ratio',np.median(e),'MdAPE',np.median(np.abs(e-1)))
S['emv_oof']=np.exp(oof)
out=[]
for Y in range(2015,2027):
    H=c.sql(f"select pin, yr, "+",".join(CAT+NUM)+f" from home where yr={Y}").df()
    H['f']=fold(H.pin); XH=prep(H,np.full(len(H),float(Y))); emv=np.full(len(H),np.nan)
    for f in range(5):
        th=(H.f==f).values; emv[th]=np.exp(models[f].predict(XH[th]))
    out.append(pd.DataFrame({'pin':H.pin,'yr':Y,'emv':emv.astype('float32')})); print(Y,np.median(emv),flush=True)
E=pd.concat(out); c.register('h',E); c.sql("create or replace table emv as select * from h")
c.register('s',S[['pin','sale_date','sale_price','emv_oof']]); c.sql("create or replace table sale_oof as select * from s")
