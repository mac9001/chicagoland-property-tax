import json, time, urllib.request, urllib.parse, concurrent.futures as cf
B="https://services.arcgis.com/neJvtQ4PXvnQ86MJ/ArcGIS/rest/services/Building_Footprints/FeatureServer/0/query"
def get(off):
    q=dict(where="1=1",outFields="YEAR_BUILT,BldgType,SubType,Shape__Area",returnGeometry="false",returnCentroid="true",outSR=4326,
           resultOffset=off,resultRecordCount=2000,orderByFields="OBJECTID",f="json")
    for i in range(6):
        try: return json.load(urllib.request.urlopen(B+"?"+urllib.parse.urlencode(q),timeout=120))["features"]
        except Exception: time.sleep(5*(i+1))
    raise RuntimeError(off)
with cf.ThreadPoolExecutor(4) as ex, open('/tmp/dupage/bldg.jsonl','w') as f:
    for feats in ex.map(get, range(0,243607,2000)):
        for ft in feats:
            a=ft['attributes']; c=ft.get('centroid') or {}; a['x']=c.get('x'); a['y']=c.get('y'); f.write(json.dumps(a)+'\n')
print('done')
