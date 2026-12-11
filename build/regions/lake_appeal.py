import duckdb, numpy as np, pandas as pd, lightgbm as lgb, json
from sklearn.metrics import roc_auc_score, brier_score_loss
c=duckdb.connect('/tmp/appeal_lake/work.duckdb'); c.sql("set threads=4; set memory_limit='10GB'")
c.sql("create or replace table bor as select pin, tax_year yr, max(pre_av) pre_av, min(post_av) post_av, max((change<0)::int) win, max((agent<>'')::int) atty from '/tmp/lake/bor_decisions.parquet' where luc in (40,42) and pre_av>0 group by 1,2")
# AV by year for every home: 2025 pre-BOR (blue/assyr), 2024 pre-BOR, 2023 final(from 2024 extract)
c.sql("""create or replace table av as
 select pin, 2025 yr, coalesce(av_blue,av_y) av from x2025 union all
 select pin, 2024, coalesce(av_blue,av_y) from x2024 union all
 select pin, 2023, av_prev_final from x2024 union all
 select x.pin, 2026, coalesce(b.post_av, coalesce(x.av_blue,x.av_y)) from x2025 x left join bor b on b.pin=x.pin and b.yr=2025""")
c.sql("""create or replace table f as
with a as (select h.pin, a.yr, h.twp, h.nbhd, h.is_condo, h.bldg_sf, h.land_sf, h.yrblt, h.beds, coalesce(b.pre_av,a.av) v, e.emv,
   lag(a.av) over (partition by h.pin order by a.yr) prev_av
  from home h join av a using(pin) join emv e on e.pin=h.pin and e.yr=a.yr left join bor b on b.pin=h.pin and b.yr=a.yr where a.av>0),
r as (select *, v*3/emv r, v/nullif(bldg_sf,0) avsf, v/nullif(prev_av,0) yoy from a),
ls as (select r.pin, r.yr, arg_max(s.price,s.d) lsp from r join sale s on s.pin=r.pin and year(s.d) between r.yr-2 and r.yr-1 group by 1,2),
hist as (select r.pin, r.yr, count(b.yr) n_prior, coalesce(sum(b.win),0) n_win_prior from r left join bor b on b.pin=r.pin and b.yr<r.yr group by 1,2)
select r.*, ln(r) lr, ln(r/median(r) over g) rel_r, ln(avsf/median(avsf) over g) rel_avsf,
  percent_rank() over (partition by nbhd, yr, is_condo order by avsf) pct_avsf, percent_rank() over (partition by nbhd, yr, is_condo order by r) pct_r,
  ln(yoy) lyoy, ln(median(yoy) over g) nbhd_lyoy, ln(v*3/ls.lsp) l_sale_r, hist.n_prior, hist.n_win_prior, ln(emv) lemv, yr-yrblt age,
  is_condo::int is_condo_i, count(*) over g nbhd_n, median(r) over g nb_ratio, median(avsf) over g nb_avsf
from r left join ls using(pin,yr) left join hist using(pin,yr) window g as (partition by nbhd, yr, is_condo)""")
FEAT=['lr','rel_r','rel_avsf','pct_avsf','pct_r','lyoy','nbhd_lyoy','l_sale_r','n_prior','n_win_prior','lemv','bldg_sf','land_sf','age','beds','is_condo_i','nbhd_n','twp']
T=c.sql("select f.*, b.win y from f join bor b using(pin,yr) where f.yr between 2023 and 2025").df()
R=T.groupby(['twp','yr']).y.mean().rename('rate').reset_index(); T=T.merge(R,on=['twp','yr'])
R['fc']=R.groupby('twp').rate.transform(lambda s:s.shift(1).rolling(2,min_periods=1).mean()); T=T.merge(R[['twp','yr','fc']],on=['twp','yr'])
lg=lambda p: np.log(np.clip(p,.02,.98)/(1-np.clip(p,.02,.98))); sig=lambda z:1/(1+np.exp(-z))
T['twp']=pd.Categorical(T.twp); cats=T.twp.cat.categories
P=dict(objective='binary',learning_rate=0.03,num_leaves=15,min_data_in_leaf=100,feature_fraction=0.8,bagging_fraction=0.8,bagging_freq=1,verbose=-1,num_threads=4,lambda_l2=5)
tr=T.yr<2025; te=T.yr==2025
m=lgb.train(P,lgb.Dataset(T.loc[tr,FEAT],T.y[tr],init_score=lg(T.rate[tr])),400)
raw=m.predict(T.loc[te,FEAT],raw_score=True); yt=T.y[te].values
p_or=sig(raw+lg(T.rate[te].values)); p=sig(raw+lg(T.fc[te].values))
rep=dict(n_train=int(tr.sum()),n_test=int(te.sum()),base_rate=round(float(yt.mean()),3),auc_oracle=round(roc_auc_score(yt,p_or),3),auc=round(roc_auc_score(yt,p),3),
         brier=round(brier_score_loss(yt,p),4),brier_base=round(float(yt.mean()*(1-yt.mean())),4),pred_mean=round(float(p.mean()),3))
d=pd.DataFrame({'p':p,'y':yt}); d['b']=pd.qcut(d.p,10,labels=False,duplicates='drop'); rep['calib']=d.groupby('b').agg(pred=('p','mean'),actual=('y','mean')).round(3).to_dict('records')
print(json.dumps({k:v for k,v in rep.items() if k!='calib'})); print(pd.DataFrame(rep['calib']))
imp=pd.Series(m.feature_importance('gain'),index=FEAT).sort_values(ascending=False); print(imp.head(10))
m2=lgb.train(P,lgb.Dataset(T[FEAT],T.y,init_score=lg(T.rate)),400)
r26=R.groupby('twp').rate.mean(); rep['twp_rate_2026']={k:round(float(v),3) for k,v in r26.items()}
Sx=c.sql("select * from f where yr=2026").df(); Sx['twp']=pd.Categorical(Sx.twp,categories=cats)
Sx['p_bor']=sig(m2.predict(Sx[FEAT],raw_score=True)+lg(Sx.twp.astype(str).map(r26).fillna(T.y.mean()).values))
print(Sx.p_bor.describe())
c.register('sx',Sx[['pin','p_bor']]); c.sql("create or replace table score_bor as select * from sx")
json.dump(rep,open('/tmp/appeal_lake/model_report.json','w'),indent=1)
