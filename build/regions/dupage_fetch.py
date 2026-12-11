import json, sys, time, urllib.request, urllib.parse, concurrent.futures as cf, os
BASE="https://services.arcgis.com/neJvtQ4PXvnQ86MJ/ArcGIS/rest/services/AssessmentParcels{y}_RealEstateFile{y}/FeatureServer/{lid}/query"
ATTR="PIN,PROPCLASS,TAXCODE,FCVLAND,FCVIMP,FCVTOTAL,BILLVALUE,TAXRATE,TAXAMOUNT,MUNICIPALITY,EXEMPTCODE,ACREAGE,PROPSTNUM,PROPSTDIR,PROPSTNAME,PROPAPT,PROPCITY,PROPZIP,PARCELSTAT,MULTIPIN_PRIMARYPIN"
def get(url, tries=6):
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(url, timeout=120))
        except Exception as e:
            time.sleep(5*(i+1))
    raise RuntimeError(url)
def year(y, geom):
    out=f"/tmp/dupage/{y}{'_geom' if geom else ''}.jsonl"
    if os.path.exists(out+'.done'): return
    n=get(BASE.format(y=y,lid=2025-y)+"?where=1%3D1&returnCountOnly=true&f=json")["count"]
    f=open(out,'w'); off=0
    flds = ATTR if not geom else "PIN"
    while off<n:
        q={"where":"1=1","outFields":flds,"resultOffset":off,"resultRecordCount":2000,"orderByFields":"OBJECTID","f":"json","outSR":4326,
           "returnGeometry":"true" if geom else "false"}
        if geom: q["maxAllowableOffset"]=0.00002; q["geometryPrecision"]=6
        d=get(BASE.format(y=y,lid=2025-y)+"?"+urllib.parse.urlencode(q))
        for ft in d.get("features",[]):
            r=ft["attributes"]
            if geom: r["rings"]=ft.get("geometry",{}).get("rings")
            f.write(json.dumps(r)+"\n")
        off+=2000
    f.close(); open(out+'.done','w').write(str(n)); print(y,geom,n,flush=True)
jobs=[(y,False) for y in range(2020,2026)]+[(2025,True)]
with cf.ThreadPoolExecutor(4) as ex:
    for fu in [ex.submit(year,*j) for j in jobs]:
        try: fu.result()
        except Exception as e: print("FAIL",e,flush=True)
