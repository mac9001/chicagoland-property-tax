import duckdb, numpy as np, pandas as pd, json
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.linear_model import LogisticRegression
c=duckdb.connect('/home/user/work/dup.duckdb')
def X(D):
    return pd.DataFrame({'rr':D.rel_r.clip(-0.5,0.8).fillna(0),'rr2':D.rel_r.clip(0,0.8).fillna(0),'pw':(D.n_win_prior>0).astype(int),'pl':((D.n_prior>0)&(D.n_win_prior==0)).astype(int),
       'cd':D.is_condo_i,'ls':D.l_sale_r.clip(-0.5,0.8).fillna(0),'hs':D.l_sale_r.notna().astype(int)})
T=c.sql("select f.*, b.win y from f join ptab b using(pin,yr) where f.yr<=2024").df()
rep={}
for hold in (2022,2023,2024):
    tr=T.yr<hold; te=T.yr==hold; m=LogisticRegression(C=1,max_iter=1000).fit(X(T[tr]),T.y[tr]); p=m.predict_proba(X(T[te]))[:,1]; yt=T.y[te].values
    f0=(T.n_prior[te]==0).values
    rep[hold]=dict(n=int(te.sum()),auc=round(roc_auc_score(yt,p),3),auc_first=round(roc_auc_score(yt[f0],p[f0]),3),pred=round(p.mean(),3),actual=round(yt.mean(),3),
       brier=round(brier_score_loss(yt,p),4),brier_base=round(yt.mean()*(1-yt.mean()),4))
    print(hold,rep[hold])
m=LogisticRegression(C=1,max_iter=1000).fit(X(T),T.y); print(dict(zip(X(T).columns,np.round(m.coef_[0],2))),m.intercept_)
S=c.sql("select * from f where yr=2025").df(); S['p_bor']=m.predict_proba(X(S))[:,1]
print(S.p_bor.describe()); print(S.groupby(pd.qcut(S.rel_r,5)).p_bor.mean())
c.register('sx',S[['pin','p_bor']]); c.sql("create or replace table score as select * from sx")
rep.update(n_total=int(len(T)),base=round(float(T.y.mean()),3),first=round(float(T.y[T.n_prior==0].mean()),3),repeat_win=round(float(T.y[T.n_win_prior>0].mean()),3),coef=dict(zip(X(T).columns,np.round(m.coef_[0],3).tolist())))
json.dump(rep,open('/home/user/work/odds.json','w'),indent=1)
