import json,re
P='/home/user/repo/site/index.html';s=open(P).read()
def rep(a,b,cnt=1):
    global s
    n=s.count(a); assert n==cnt,(a,n); s=s.replace(a,b)
i=s.index('window.RCS=');j=s.index('\n',i);d=json.loads(s[i+11:j].rstrip(';'))
meta=json.load(open('/tmp/appeal_will/site/m/meta.json'));meta={k:meta[k] for k in ['n','year','total','med_bill','med_sq']}
T={'01':'Custer','02':'Reed','03':'Wilmington','04':'Channahon','05':'Troy','06':'Plainfield','07':'Wheatland','08':'Wesley','09':'Florence','10':'Jackson','11':'Lockport','12':'DuPage','13':'Wilton','14':'Manhattan','15':'New Lenox','16':'Homer','17':'Peotone','18':'Green Garden','19':'Frankfort','20':'Will','21':'Monee','22':'Washington','23':'Crete','30':'Joliet'}
d['will']={"name":"Will County","long":"Will County","short":"Will County","pinLen":16,"lv":3,"odds":1,"ccao":0,"sales":1,"fp":1,"nbl":"tax code","saleSince":2019,"year":2025,"grp":"township","lvlMuni":"City or village","lvlTwp":"Township","T":T,"meta":meta,
 "histNote":"Will County Board of Review 2017–2025",
 "method":"""<p><b>What Will County publishes.</b> Will County assesses at one third of market value, so the Assessor's market value is assessed value × 3. The county GIS publishes each parcel's 2025 equalized value <i>after</i> exemptions, its tax code and class; the Supervisor of Assessments publishes every recorded sale and the Board of Review's decisions for 2017–2025; the County Clerk publishes tax rates. It does not publish house details (living area, bedrooms, baths, age) in bulk, so sizes here are <b>building footprints</b> from county GIS, not living area.</p>
<p><b>Assessed value and exemptions.</b> For about 7,700 homes we have the Treasurer's exact 2025 record (assessed value, exemptions, bill). For the rest, the assessed value before exemptions is estimated as the GIS net value plus an assumed $8,000 general homestead exemption, the most common case (55% of homes in the Treasurer sample; 17% had none and 16% had $16,000). <b>Check your own bill</b>: if you have no homestead or more exemptions, the assessed value and savings shown are off by that difference. The bill after exemptions uses the GIS net value and the 2025 tax-code rate, so it is close to the actual bill.</p>
<p><b>Market value.</b> A gradient-boosted model trained on 65,243 arm's-length residential sales (Supervisor of Assessments sales search, 2019–2026, warranty and trustee deeds, single parcel, $40k–$5M), using footprint, lot, location, tax code, township, city, subdivision and sale date. Median error on held-out sales: 9% (houses 9.5%, units 6%). Median 2025 assessment ratio: 0.97.</p>
<p><b>Over-assessment.</b> The home's ratio of assessed value × 3 to our market value, against its tax code's median (homes and units separately); and assessed value per footprint square foot against the tax code. "Fair" is the lower benchmark; savings use the 2025 tax-code rate.</p>
<p><b>Appeal odds.</b> One model trained on the Will County Board of Review's published final decisions 2017–2025 (17,872 residential complaints; success = any decrease), with the township's past success rate as a baseline. Tested on 2025 after training on earlier years: AUC 0.73, forecast average 72% against an actual 64%. Will's Board grants some reduction in most complaints (64–80% a year), but many cuts are small.</p>
<p><b>What the odds mean.</b> The chance of some reduction <i>if the owner files</i>. Not legal advice. Data: Will County GIS (tax parcels, building footprints), Will County Supervisor of Assessments (sales, Board of Review decisions), Will County Clerk (2025 tax rates), Will County Treasurer (sample of bills).</p>""",
 "mapNote":"<p>Bills are estimated as each parcel's 2025 equalized value after exemptions (county GIS) × its 2025 tax-code rate, one dot per parcel, sized by parcel area. Condo units without their own parcel polygon are not drawn. Appeal layers use the Board of Review model; there is no Assessor-stage odds layer.</p>"}
s=s[:i+11]+json.dumps(d)+';'+s[j:]
rep("(chi|lake|dup)(?:","(chi|lake|dup|will)(?:",2)
rep('<a href="#dup/map" data-r="dup">DuPage County</a>','<a href="#dup/map" data-r="dup">DuPage County</a><a href="#will/map" data-r="will">Will County</a>')
rep("const LV=RC.lv,","const FP=!RC.sales||!!RC.fp,NBL=RC.nbl||'neighborhood',LK=RG==='lake'||RG==='will',LV=RC.lv,")
rep("const dpin=p=>RC.pinLen===14?","const dpin=p=>RC.pinLen===16?p.replace(/^(\\d\\d)(\\d\\d)(\\d\\d)(\\d{3})(\\d{3})(\\d{4})$/,'$1-$2-$3-$4-$5-$6'):RC.pinLen===14?")
rep("const EXN={total:'Total exemptions',","const EXN={total:'Total exemptions',est_home:'Homestead (assumed; not in public data)',")
rep("RG==='dup'?'tax code':'neighborhood'","NBL",2)
rep("h.is_condo&&RG!=='lake'?","h.is_condo&&!LK?")
rep(":RG==='lake'?'Chance of some reduction",":LK?'Chance of some reduction")
rep("(RC.sales?'':' of footprint')","(FP?' of footprint':'')")
rep("RC.sales?'Living area (sq ft)':'Building footprint (sq ft)'","!FP?'Living area (sq ft)':'Building footprint (sq ft)'")
rep("AV per sq ft${RC.sales?'':' of footprint'}","AV per sq ft${FP?' of footprint':''}")
rep("'None since 2014'","'None since '+(RC.saleSince||2014)")
rep("Closest on ${RC.sales?'living area, age, bedrooms and class':'building footprint and age'}","Closest on ${!FP?'living area, age, bedrooms and class':'building footprint, age and type'}")
rep("${RC.sales?'Living area':'Building footprint'}, sq ft","${!FP?'Living area':'Building footprint'}, sq ft")
rep("No ${RC.sales?'living area':'building footprint'} on file","No ${!FP?'living area':'building footprint'} on file")
rep("String(pins[index]).padStart(10,'0')","String(pins[index]).padStart(RC.pinLen===16?16:10,'0')",2)
rep("const p=pin?pin.replace(","const p=pin&&RC.pinLen===16?dpin(pin):pin?pin.replace(")
rep("const dp=RC.pinLen===14?","const dp=dpin(p14);const _dp=RC.pinLen===14?")
open(P,'w').write(s)
print('ok')
