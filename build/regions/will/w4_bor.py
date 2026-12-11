import duckdb,numpy as np,pandas as pd,lightgbm as lgb,json
from sklearn.metrics import roc_auc_score
c=duckdb.connect('/tmp/appeal_will/work.duckdb')
B=pd.DataFrame(json.load(open('/home/user/raw/will/bor/bor_rows.json')))
B['ar_tot']=B.ar.map(lambda a:a[4] if len(a)>=5 else None); B['br_tot']=B.br.map(lambda a:a[4] if len(a)>=5 else None)
B['ar_imp']=B.ar.map(lambda a:a[1] if len(a)>=5 else None); B['br_imp']=B.br.map(lambda a:a[1] if len(a)>=5 else None)
B['ar_farm']=B.ar.map(lambda a:a[2]+a[3] if len(a)>=5 else None)
B=B[['year','pin','ar_tot','br_tot','ar_imp','br_imp','ar_farm']].dropna()
c.register('bdf',B)
c.sql("""create or replace table bor as select b.year yr, b.pin, b.ar_tot pre_av, b.br_tot post_av, (b.br_tot<b.ar_tot)::int win
 from bdf b join home h using(pin) where ar_tot>5000 and ar_imp>0 and ar_farm=0 and br_tot<=ar_tot""")
print(c.sql("select yr,count(*),avg(win) from bor group by 1 order by 1").fetchall())
print('all rows incl increases', c.sql("select year,count(*),avg((br_tot<ar_tot)::int),avg((br_tot>ar_tot)::int) from bdf group by 1 order by 1").fetchall())
D=c.sql("""select b.*, h.is_unit::int is_unit, h.fp_sf, h.land_sf, h.twp, h.lon, h.lat,
  case b.yr when 2017 then e.emv2017 when 2018 then e.emv2018 when 2019 then e.emv2019 when 2020 then e.emv2020 when 2021 then e.emv2021
   when 2022 then e.emv2022 when 2023 then e.emv2023 when 2024 then e.emv2024 else e.emv2025 end emv_y,
  (select count(*) from bor b2 where b2.pin=b.pin and b2.yr<b.yr) n_prior, (select coalesce(sum(win),0) from bor b2 where b2.pin=b.pin and b2.yr<b.yr) w_prior
 from bor b join home h using(pin) join emv e using(pin)""").df()
D['ratio']=D.pre_av*3/D.emv_y; D['lav']=np.log(D.pre_av)
# township-year base rate (leave-one-out not needed: used as offset like Lake)
tr=D.groupby(['twp','yr']).win.agg(['sum','count']).reset_index()
D=D.merge(tr,on=['twp','yr']); D['base']=(D['sum']-D.win+1)/(D['count']-1+2)
lg=lambda p:np.log(np.clip(p,1e-3,1-1e-3)/(1-np.clip(p,1e-3,1-1e-3)))
F=['ratio','lav','is_unit','fp_sf','land_sf','n_prior','w_prior','lon','lat']
P=dict(objective='binary',learning_rate=0.03,num_leaves=15,min_data_in_leaf=60,feature_fraction=0.8,bagging_fraction=0.8,bagging_freq=1,verbose=-1)
trn=D.yr<2025; tst=D.yr==2025
m=lgb.train(P,lgb.Dataset(D.loc[trn,F],D.win[trn],init_score=lg(D.base[trn])),400)
# for test use township avg rate of 2022-2024 as base (unknown at forecast time)
rb=D[(D.yr>=2022)&(D.yr<=2024)].groupby('twp').win.mean(); allb=D[(D.yr>=2022)&(D.yr<=2024)].win.mean()
bt=D.loc[tst,'twp'].map(rb).fillna(allb)
pt=1/(1+np.exp(-(m.predict(D.loc[tst,F],raw_score=True)+lg(bt))))
auc=roc_auc_score(D.win[tst],pt); print('test 2025 AUC',round(auc,3),'pred',round(pt.mean(),3),'actual',round(D.win[tst].mean(),3), 'n',tst.sum())
pr=1/(1+np.exp(-(m.predict(D.loc[tst,F],raw_score=True)+lg(D.base[tst]))))
print('AUC with true base',round(roc_auc_score(D.win[tst],pr),3))
imp=dict(zip(F,m.feature_importance('gain').round())); print(imp)
# final: train all years, score homes with base = 2023-25 township avg
m2=lgb.train(P,lgb.Dataset(D[F],D.win,init_score=lg(D.base)),400)
rb3=D[D.yr>=2023].groupby('twp').win.mean(); all3=D[D.yr>=2023].win.mean()
H=c.sql("""select h.pin, h.is_unit::int is_unit, h.fp_sf, h.land_sf, h.twp, h.lon, h.lat, h.av25, e.emv2025,
  (select count(*) from bor b where b.pin=h.pin) n_prior, (select coalesce(sum(win),0) from bor b where b.pin=h.pin) w_prior from home h join emv e using(pin)""").df()
H['ratio']=H.av25*3/H.emv2025; H['lav']=np.log(H.av25)
H['p_bor']=1/(1+np.exp(-(m2.predict(H[F],raw_score=True)+lg(H.twp.map(rb3).fillna(all3)))))
c.register('sc',H[['pin','p_bor']]); c.sql("create or replace table score_bor as select * from sc")
print(H.p_bor.describe())
rep=json.load(open('/tmp/appeal_will/model_report.json')); rep.update(bor_n=int(len(D)),bor_auc_2025=float(auc),bor_pred=float(pt.mean()),bor_act=float(D.win[tst].mean()),bor_years='2017-2025')
json.dump(rep,open('/tmp/appeal_will/model_report.json','w'),indent=1)
