import requests,json,sys,concurrent.futures as cf
U="https://gis.willcountyillinois.com/portal/sharing/servers/62fe0791de55413c98dd5e5e099c5394/rest/services/Basemap/Parcels_LY_V/MapServer/0/query"
ids=requests.get(U,params={'where':'1=1','returnIdsOnly':'true','f':'json'}).json()['objectIds']; ids.sort(); print(len(ids))
chunks=[ids[i:i+1000] for i in range(0,len(ids),1000)]
def get(ch):
    for k in range(4):
        try:
            r=requests.post(U,data={'objectIds':','.join(map(str,ch)),'outFields':'PIN,Equalized_Value,Valuation_Date,HOUSENUMBE,ADDR_FRACT,PREFIXDIRE,STREETNAME,SUFFIXTYPE,SUFFIXDIRE,CITY,ZIP_CODE,ADDR_OTHER,Tax_Code,Property_Class,Acres,ACT_INACT,Tax_Exempt_Code','returnGeometry':'false','f':'json'},timeout=120).json()
            return [f['attributes'] for f in r['features']]
        except Exception as e: err=e
    raise err
out=[]
with cf.ThreadPoolExecutor(4) as ex:
    for res in ex.map(get,chunks): out+=res
json.dump(out,open('/home/user/raw/will/gis_attrs.json','w')); print(len(out))
