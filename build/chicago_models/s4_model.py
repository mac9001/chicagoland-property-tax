# Appeal-success models (Board of Review and Assessor stage), validated on the latest year, then scored for 2026
import duckdb, numpy as np, pandas as pd, lightgbm as lgb, json
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.isotonic import IsotonicRegression
c=duckdb.connect('/tmp/appeal_chi/work.duckdb'); c.sql("set threads=4; set memory_limit='10GB'")
def stage_sql(stage):
    V = "coalesce(av_cert,av_mailed)" if stage=='bor' else "av_mailed"
    extra = "coalesce(av_cert,av_mailed)/nullif(av_mailed,0)-1 ccao_red," if stage=='bor' else "0.0 ccao_red,"
    return f"""
    with x as (select *, {V} v, (class='299') is_condo from feat where {V}>0 and emv>0),
    y as (select *, v*10/emv r, v/nullif(bldg_sf,0) avsf, v/nullif(prev_av_bor,0) yoy from x)
    select pin, yr, class, twp, nbhd, v, emv, {extra}
      ln(r) lr, ln(r/median(r) over g) rel_r, ln(avsf/median(avsf) over g) rel_avsf,
      percent_rank() over (partition by nbhd, yr, is_condo order by avsf) pct_avsf,
      percent_rank() over (partition by nbhd, yr, is_condo order by r) pct_r,
      ln(yoy) lyoy, ln(median(yoy) over g) nbhd_lyoy, ln(v*10/ls_price) l_sale_r,
      n_bor_prior, n_bor_win_prior, yrs_since_bor, last_bor_win, n_ccao_prior, n_ccao_win_prior,
      ln(emv) lemv, bldg_sf, land_sf, yr-yrblt age, beds, is_condo::int is_condo, count(*) over g nbhd_n
    from y window g as (partition by nbhd, yr, is_condo)"""
FEAT=['ccao_red','lr','rel_r','rel_avsf','pct_avsf','pct_r','lyoy','nbhd_lyoy','l_sale_r','n_bor_prior','n_bor_win_prior',
      'yrs_since_bor','last_bor_win','n_ccao_prior','n_ccao_win_prior','lemv','bldg_sf','land_sf','age','beds','is_condo','nbhd_n','twp','cls']
P=dict(objective='binary',learning_rate=0.05,num_leaves=63,min_data_in_leaf=200,feature_fraction=0.8,bagging_fraction=0.8,
       bagging_freq=1,verbose=-1,num_threads=4,cat_smooth=50)
report={}
for stage,lab,ty in [('bor','bor_win',2025),('ccao','ccao_win',2026)]:
    c.sql(f"create or replace table f_{stage} as {stage_sql(stage)}")
    T=c.sql(f"""select f.*, coalesce(l.{lab},0) y from f_{stage} f join {stage} l using(pin,yr)""").df()
    # township-year base rate (board/assessor leniency swings a lot year to year): model learns odds relative to it
    R=T.groupby(['twp','is_condo','yr']).y.mean().rename('rate').reset_index()
    R['fc']=R.groupby(['twp','is_condo']).rate.transform(lambda s: s.shift(1).rolling(3,min_periods=1).mean())
    T=T.merge(R,on=['twp','is_condo','yr'])
    lg=lambda p: np.log(np.clip(p,.02,.98)/(1-np.clip(p,.02,.98)))
    T['cls']=T['class']
    for k in ['twp','cls']: T[k]=pd.Categorical(T[k])
    cats={k:T[k].cat.categories for k in ['twp','cls']}
    tr=T.yr<ty; te=T.yr==ty
    m=lgb.train(P,lgb.Dataset(T.loc[tr,FEAT],T.y[tr],init_score=lg(T.rate[tr])),800)
    sig=lambda z: 1/(1+np.exp(-z))
    raw=m.predict(T.loc[te,FEAT],raw_score=True); yt=T.y[te].values
    p_or=sig(raw+lg(T.rate[te].values)); p=sig(raw+lg(T.fc[te].values))
    print(stage,'oracle-rate AUC',roc_auc_score(yt,p_or),'brier',brier_score_loss(yt,p_or))
    base=yt.mean()
    # calibration check by decile
    d=pd.DataFrame({'p':p,'y':yt}); d['b']=pd.qcut(d.p,10,labels=False,duplicates='drop')
    cal=d.groupby('b').agg(pred=('p','mean'),actual=('y','mean'),n=('y','size')).round(3)
    rep=dict(n_train=int(tr.sum()),n_test=int(te.sum()),test_year=ty,base_rate=round(float(base),3),
             auc=round(roc_auc_score(yt,p),3),brier=round(brier_score_loss(yt,p),4),brier_base=round(float(base*(1-base)),4),
             calib=cal.to_dict('records'))
    for ic in (0,1):
        mk=(T.is_condo[te].values==ic); print(' condo' if ic else ' house','AUC',round(roc_auc_score(yt[mk],p[mk]),3),'pred',round(p[mk].mean(),3),'actual',round(yt[mk].mean(),3))
    print(stage,json.dumps({k:v for k,v in rep.items() if k!='calib'})); print(cal)
    imp=pd.Series(m.feature_importance('gain'),index=FEAT).sort_values(ascending=False); print(imp.head(12))
    rep['importance']={k:round(float(v/imp.sum()),3) for k,v in imp.head(10).items()}
    # recalibrate: isotonic on the held-out year, then refit on all years
    m2=lgb.train(P,lgb.Dataset(T[FEAT],T.y,init_score=lg(T.rate)),800)
    fc26=R[R.yr>=R.yr.max()-2].groupby(['twp','is_condo']).rate.mean()
    rep['twp_rate_2026']={f'{k[0]}_{k[1]}':round(float(v),3) for k,v in fc26.items()}
    report[stage]=rep
    Sx=c.sql(f"select * from f_{stage} where yr=2026").df(); Sx['cls']=Sx['class']
    for k in ['twp','cls']: Sx[k]=pd.Categorical(Sx[k],categories=cats[k])
    Sx['p_'+stage]=sig(m2.predict(Sx[FEAT],raw_score=True)+lg((Sx.twp.astype(str)+'_'+Sx.is_condo.astype(str)).map(rep['twp_rate_2026']).fillna(T.y.mean()).values))
    c.register('sx',Sx[['pin','p_'+stage]]); c.sql(f"create or replace table score_{stage} as select * from sx")
    print(stage,'2026 score dist',Sx['p_'+stage].describe())
json.dump(report,open('/tmp/appeal_chi/model_report.json','w'),indent=1)
