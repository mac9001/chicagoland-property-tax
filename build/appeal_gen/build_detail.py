"""Build per-shard appeal detail files a/t<grp>.txt (gzip+base64 JSON) next to each region's d/ shards.
Columns: pin, land_av, bldg_av (bldg = shown AV - land), ext, bsmt, bfin, air, frpl, gar, fb, hb, sty, nb (assessor nbhd label)."""
import base64, gzip, json, sys, os, glob
import duckdb
SITE='/mnt/project-files/chicagoland/maps/appeal_finder/site'
CH='/mnt/project-files/chicagoland'
RAW='/home/user/work/raw'
c=duckdb.connect()
def load(path):
    return json.loads(gzip.decompress(base64.b64decode(open(path,'rb').read())))
def save(path,obj):
    os.makedirs(os.path.dirname(path),exist_ok=True)
    s=base64.b64encode(gzip.compress(json.dumps(obj,separators=(',',':')).encode(),9))
    open(path,'wb').write(s)
cook_chars="""SELECT pin, any_value(char_ext_wall ORDER BY card) ext, any_value(char_bsmt ORDER BY card) bsmt,
 any_value(char_bsmt_fin ORDER BY card) bfin, any_value(char_air ORDER BY card) air, sum(TRY_CAST(char_frpl AS DOUBLE)) frpl,
 any_value(char_gar1_size ORDER BY card) gar, sum(TRY_CAST(char_fbath AS DOUBLE)) fb, sum(TRY_CAST(char_hbath AS DOUBLE)) hb,
 any_value(char_type_resd ORDER BY card) sty FROM {src} GROUP BY pin"""
SRC={
 'sub': f"""WITH a AS (SELECT pin, max(CASE WHEN stage='assessor_certified' THEN land_av END) lc, max(CASE WHEN stage='mailed' THEN land_av END) lm
        FROM '{CH}/parcels/fact.parcel_assessment.parquet' WHERE tax_year=2026 GROUP BY pin),
   ch AS ({cook_chars.format(src=f"(SELECT * FROM '{CH}/parcels/fact.parcel_res_characteristics.parquet' WHERE year=2026)")})
   SELECT a.pin, coalesce(lc,lm) land, ch.* EXCLUDE(pin) FROM a LEFT JOIN ch USING(pin)""",
 'chi': f"""WITH v AS (SELECT pin, coalesce(TRY_CAST(certified_land AS DOUBLE),TRY_CAST(mailed_land AS DOUBLE)) land FROM read_csv('{RAW}/chi_vals.csv',all_varchar=true)),
   ch AS ({cook_chars.format(src=f"read_csv('{RAW}/chi_chars.csv',all_varchar=true)")})
   SELECT v.pin, land, ch.* EXCLUDE(pin) FROM v LEFT JOIN ch USING(pin)""",
 'lake': f"""SELECT replace(PIN,'-','') pin, TRY_CAST(val_land AS DOUBLE) land, nullif(const_type,'') ext,
   CASE WHEN TRY_CAST(bsmt_sq_ft AS DOUBLE)>0 THEN 'Basement '||CAST(TRY_CAST(bsmt_sq_ft AS DOUBLE) AS INT)||' sq ft' END bsmt,
   CASE WHEN TRY_CAST(bsmt_sq_ft_fin AS DOUBLE)>0 THEN CAST(TRY_CAST(bsmt_sq_ft_fin AS DOUBLE) AS INT)||' sq ft finished' WHEN TRY_CAST(bsmt_sq_ft AS DOUBLE)>0 THEN 'Unfinished' END bfin,
   CASE central_air WHEN 'Y' THEN 'Central A/C' WHEN 'N' THEN 'No central A/C' END air,
   coalesce(TRY_CAST(wbfp AS DOUBLE),0)+coalesce(TRY_CAST(prefab_fireplace AS DOUBLE),0) frpl,
   CASE WHEN TRY_CAST(garage_size AS DOUBLE)>0 THEN CAST(TRY_CAST(garage_size AS DOUBLE) AS INT)||' sq ft' END gar,
   TRY_CAST(full_baths AS DOUBLE) fb, TRY_CAST(half_baths AS DOUBLE) hb,
   trim(coalesce(nullif(style_desc,''),'')||CASE WHEN nullif(stories,'') IS NOT NULL THEN ', '||lower(stories) ELSE '' END,', ') sty
   FROM '{CH}/raw/lake/extract_2025.parquet' QUALIFY row_number() OVER (PARTITION BY PIN ORDER BY TRY_CAST(card AS INT) NULLS LAST)=1""",
 'dup': f"""SELECT PIN pin, CASE WHEN FCVTOTAL>0 THEN FCVLAND*1.0/FCVTOTAL END lshare, NULL ext,NULL bsmt,NULL bfin,NULL air,NULL frpl,NULL gar,NULL fb,NULL hb,NULL sty
   FROM '{CH}/raw/dupage/parcels_2025.parquet'""",
}
COLS=['pin','land_av','bldg_av','ext','bsmt','bfin','air','frpl','gar','fb','hb','sty']
for r in (sys.argv[1:] or ['sub','chi','lake','dup']):
    base=SITE if r=='sub' else f'{SITE}/r/{r}'
    df=c.sql(SRC[r]).df().drop_duplicates('pin').set_index('pin')
    n=hit=0
    for f in sorted(glob.glob(f'{base}/d/t*.txt')):
        j=load(f);C=j['cols'];ip=C.index('pin');ic=C.index('av_cert');im=C.index('av_mailed')
        rows=[]
        for a in j['rows']:
            pin=a[ip];av=a[ic] if a[ic] is not None else a[im];n+=1
            if pin not in df.index: rows.append([pin]+[None]*11);continue
            d=df.loc[pin];hit+=1
            if r=='dup': land=round(av*d['lshare']) if av and d['lshare']==d['lshare'] and d['lshare'] is not None else None
            else: land=d['land'] if d['land']==d['land'] else None
            if land is not None and av is not None: land=min(round(land),round(av))
            bldg=round(av-land) if land is not None and av is not None else None
            def cl(x):
                if x is None: return None
                if isinstance(x,float): return None if x!=x else (int(x) if x==int(x) else x)
                return x or None
            rows.append([pin,land,bldg]+[cl(d[k]) for k in ['ext','bsmt','bfin','air','frpl','gar','fb','hb','sty']])
        save(f.replace('/d/','/a/'),{'cols':COLS,'rows':rows})
    print(r,'homes',n,'matched',hit,flush=True)
