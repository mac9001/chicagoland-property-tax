import duckdb,numpy as np,pandas as pd,lightgbm as lgb,json
from sklearn.model_selection import GroupKFold
c=duckdb.connect('/tmp/appeal_will/work.duckdb')
H=c.sql("select h.*, s.subdiv from home h left join subdiv s using(pin)").df()
H['tc_c']=H.tc.astype('category'); H['twp_c']=H.twp.astype('category'); H['muni_c']=H.muni.astype('category')
sd=H.subdiv.fillna(''); vc=sd.value_counts(); H['sub_c']=sd.where(sd.map(vc)>=15,'').astype('category')
H['is_unit']=H.is_unit.astype(int)
F=['lon','lat','land_sf','fp_sf','fp_max','n_bldg','is_unit','tc_c','twp_c','muni_c','sub_c','t']
S=c.sql("select pin,d,price from sale").df().merge(H,on='pin')
S['t']=(pd.to_datetime(S.d)-pd.Timestamp('2019-01-01')).dt.days/30.44
S=S.reset_index(drop=True)
y=np.log(S.price.values)
P=dict(objective='regression_l1',learning_rate=0.05,num_leaves=127,min_data_in_leaf=20,feature_fraction=0.8,bagging_fraction=0.8,bagging_freq=1,verbose=-1,cat_smooth=10)
oof=np.zeros(len(S))
for tr,te in GroupKFold(5).split(S,groups=S.pin):
    m=lgb.train(P,lgb.Dataset(S.loc[tr,F],y[tr]),1500)
    oof[te]=m.predict(S.loc[te,F])
ape=np.abs(np.exp(oof)/S.price-1)
print('sales',len(S),'MdAPE',np.median(ape).round(4),'within10',(ape<.1).mean().round(3))
for u in [0,1]: print(' unit',u,np.median(ape[S.is_unit==u]).round(4),(S.is_unit==u).sum())
m=lgb.train(P,lgb.Dataset(S[F],y),1500)
out={}
for yr in range(2017,2027):
    H['t']=(pd.Timestamp(f'{yr}-01-01')-pd.Timestamp('2019-01-01')).days/30.44
    out[yr]=np.exp(m.predict(H[F]))
E=pd.DataFrame({'pin':H.pin,**{f'emv{yr}':out[yr] for yr in out}})
c.register('edf',E); c.sql("create or replace table emv as select * from edf")
S['emv_oof']=np.exp(oof); c.register('sdf2',S[['pin','d','price','emv_oof']]); c.sql("create or replace table sale_oof as select * from sdf2")
json.dump({'n_sales':int(len(S)),'mdape':float(np.median(ape)),'mdape_house':float(np.median(ape[S.is_unit==0])),'mdape_unit':float(np.median(ape[S.is_unit==1]))},open('/tmp/appeal_will/model_report.json','w'))
print(c.sql("select median(emv2025), median(emv2026) from emv").fetchall())
# assessment ratio check on sold homes 2024 sales vs av25*3
print(c.sql("select median(h.av25*3/s.price), median(h.av25*3/s.emv_oof) from sale_oof s join home h using(pin) where s.d between '2024-01-01' and '2024-12-31'").fetchall())
