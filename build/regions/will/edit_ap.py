P='/home/user/repo/build/appeal_gen/ap_src.js';s=open(P).read()
def rep(a,b,cnt=1):
    global s
    n=s.count(a); assert n==cnt,(a,n); s=s.replace(a,b)
rep("function county(){return X.RG==='lake'?'lake':X.RG==='dup'?'dup':'cook'}",
    "function county(){return X.RG==='lake'?'lake':X.RG==='dup'?'dup':X.RG==='will'?'will':'cook'}\nconst FPR=()=>X.RG==='dup'||X.RG==='will'; // sizes are building footprints, not living area")
rep("const DLd=()=>DLv&&{cook:DLv.cook,lake:DLv.lake,dup:DLv.dup};","const DLd=()=>DLv&&{cook:DLv.cook,lake:DLv.lake,dup:DLv.dup,will:DLv.will||{}};")
rep("function twpName(h){const d=DLd(),c=county(),k=twpKey(h);","function twpName(h){if(county()==='will')return X.T[h.twp]||'';const d=DLd(),c=county(),k=twpKey(h);")
rep("function maxComps(){return county()==='dup'?3:","function maxComps(){return county()==='dup'?3:county()==='will'?4:")
# Will: land AV is unknown for most homes, so equity uses total AV per footprint sq ft
rep("r.iasf=r.bldg_av!=null&&r.bldg_sf?r.bldg_av/r.bldg_sf:null;r.tasf=r.av&&r.bldg_sf?r.av/r.bldg_sf:null;",
    "r.iasf=r.bldg_av!=null&&r.bldg_sf?r.bldg_av/r.bldg_sf:null;r.tasf=r.av&&r.bldg_sf?r.av/r.bldg_sf:null;if(X.RG==='will')r.iasf=r.tasf;")
rep("calc(sel){const m=med(sel.map(o=>o.iasf));if(m==null)return null;const req=Math.round((h.land_av||0)+m*h.bldg_sf);return{req,why:",
    "calc(sel){const m=med(sel.map(o=>o.iasf));if(m==null)return null;if(X.RG==='will'){const req=Math.round(m*h.bldg_sf);return{req,why:`Similar homes nearby are assessed at a median ${usd2(m)} of total assessed value per square foot of building footprint; this home is at ${usd2(h.iasf)}. At the comparables' median its assessed value would be ${X.usd(req)}. (Will County does not publish land and building values separately for most homes, so this compares total value; get the land and building split from the Supervisor of Assessments property record before you file.)`,nearMed:med(near.map(o=>o.iasf))}}const req=Math.round((h.land_av||0)+m*h.bldg_sf);return{req,why:")
rep("per square foot of living area${sel.length?","per square foot of ${FPR()?'building footprint':'living area'}${sel.length?")
rep("  else{const r=d.dup[k]||{};out.push({id:'dbor'",
    "  else if(county()==='will'){const r=d.will.all||{};out.push({id:'wbor',name:'Will County Board of Review',open:r.pub,close:r.bor&&r.bor[1],state:state(r.pub,r.bor&&r.bor[1]),when:'Opens when the township’s new values are published; 30 days to file.',url:'https://borcomplaints.willcountysoa.com/'})}\n  else{const r=d.dup[k]||{};out.push({id:'dbor'")
rep("${county()==='dup'?'the DuPage grid holds 3':","${county()==='dup'?'the DuPage grid holds 3':county()==='will'?'the Will complaint form has room for 4':")
rep("${X.RG==='dup'?'Footprint sq ft':'Sq ft'}","${FPR()?'Footprint sq ft':'Sq ft'}")
rep("${eq?'Building AV':'Sale'}</th><th class=\"n\">${eq?'Bldg AV / sq ft':'$ / sq ft'}","${eq?(X.RG==='will'?'Total AV':'Building AV'):'Sale'}</th><th class=\"n\">${eq?(X.RG==='will'?'AV / sq ft':'Bldg AV / sq ft'):'$ / sq ft'}")
rep("${eq?X.usd(o.bldg_av):o.last_sale?","${eq?X.usd(X.RG==='will'?o.av:o.bldg_av):o.last_sale?")
rep("  }else{\n    out.push(blk('DuPage County Board of Review (Smartfile)'",
    "  }else if(c==='will'){\n    out.push(blk('Will County Board of Review (online complaint)','https://borcomplaints.willcountysoa.com/',[kv('Complaint type','Residential assessment complaint'),kv('PIN',X.dpin(h.pin)),kv('Township',twpName(h)),kv('Basis',{equity:'Assessment Equity',sales:'Comparable Sales',sale:'Recent Sale'}[ST.basis]||'Assessment Equity'),kv('Your claim: total assessed value',String(Math.round(req))),...pins.slice(0,4).map((p,i)=>kv('Comparable '+(i+1),X.dpin(p)))],\n      `<p class=\"small mut\">Upload the filled Residential Assessment Complaint form below with the evidence sheet${ST.basis==='sale'?', plus the closing statement and PTAX-203 for the purchase':''}. Lines 1 and 2 of the form need the assessor's land and improvement split: copy it from your assessment notice or the property record at willcountysoa.com. Sign page 3 before uploading.</p>`));\n  }else{\n    out.push(blk('DuPage County Board of Review (Smartfile)'")
rep("   ${c==='dup'?`<div><b>DuPage Residential Comparison Grid</b>",
    "   ${c==='will'?`<div><b>Will County Residential Assessment Complaint</b><p class=\"small\">The Board of Review's own fillable form (6 pages), with your claim, this home and up to 4 comparables filled in. Add the land and improvement split from your assessment notice, then sign page 3.</p><button class=\"apbtn\" data-dl=\"will\">Download filled complaint</button><a class=\"small\" href=\"https://www.willcountysoa.com/BoardOfReview\" target=\"_blank\" rel=\"noopener\">Blank form</a></div>`:''}\n   ${c==='dup'?`<div><b>DuPage Residential Comparison Grid</b>")
rep("['Living area sq ft'+(X.RG==='dup'?' (footprint)':'')","['Living area sq ft'+(FPR()?' (footprint)':'')")
rep("['Building AV / sq ft',o=>usd2(o.iasf)]","[X.RG==='will'?'Total AV / footprint sq ft':'Building AV / sq ft',o=>usd2(o.iasf)]")
rep("${X.RG==='lake'?'Lake County Chief County Assessment Office data extract':X.RG==='dup'?","${X.RG==='lake'?'Lake County Chief County Assessment Office data extract':X.RG==='will'?'Will County GIS parcels and building footprints, Supervisor of Assessments sales and Board of Review decisions':X.RG==='dup'?")
rep("const src=`Sources: ${X.RG==='lake'?'Lake County Chief County Assessment Office data extract (assessed values, characteristics, sales).':",
    "const src=`Sources: ${X.RG==='lake'?'Lake County Chief County Assessment Office data extract (assessed values, characteristics, sales).':X.RG==='will'?'Will County GIS tax parcels (2025 values) and building footprints; Will County Supervisor of Assessments sales. Square footage is building footprint, not living area. Where the Treasurer record was not available, the assessed value before exemptions assumes an $8,000 homestead exemption.':")
rep("set('County',X.RG==='lake'?'Lake':X.RG==='dup'?'DuPage':'Cook')","set('County',X.RG==='lake'?'Lake':X.RG==='dup'?'DuPage':X.RG==='will'?'Will':'Cook')")
rep("h.bldg_sf&&X.RG!=='dup'?X.num(h.bldg_sf):''","h.bldg_sf&&!FPR()?X.num(h.bldg_sf):''")
rep("o.bldg_sf&&X.RG!=='dup'?X.num(o.bldg_sf):''","o.bldg_sf&&!FPR()?X.num(o.bldg_sf):''")
rep("o.iasf!=null&&X.RG!=='dup'?usd2(o.iasf):''","o.iasf!=null&&!FPR()?usd2(o.iasf):''")
# PTAB grid filler reused for Will's form (same field names)
rep("async function fillPtab(){",
"""async function fillWill(){
  const PL=await pdfLib();const doc=await PL.PDFDocument.load(await gzBytes('ap/willform.txt'));const form=doc.getForm();
  const h=X.hp,me=ST.me,req=reqAV(),sel=chosen().slice(0,4),eq=ST.basis==='equity';
  const set=(n,v,sz)=>{v=pv(v);if(!v)return;try{const t=form.getTextField(n);t.setText(v);if(sz)t.setFontSize(sz)}catch(e){}};const chk=n=>{try{form.getCheckBox(n).check()}catch(e){}};
  set('Real Property Assessment Complaint for the year',String(lienYear()+1));
  set('Complainant',me.nm);set('Street',me.ad);const m=(me.ct||'').match(/^(.*?),?\\s*([A-Za-z]{2})?\\s*(\\d{5})?$/);set('City',m?[m[1],m[2]].filter(Boolean).join(', '):me.ct);set('Zip Code',m&&m[3]);set('Telephone',me.ph);set('Email Address',me.em);
  set('Petition is hereby made for a complaint on the assessment of the',twpName(h));
  set('Permanent Index Number PIN',X.dpin(h.pin));set('Township',twpName(h));set('Address of Property',[h.addr,h.city].filter(Boolean).join(', '));
  if(h.land_av!=null){set('LAND',X.num(h.land_av));set('IMPR',X.num(h.av-h.land_av))}set('TOTAL',X.num(h.av));
  if(h.land_av!=null){const rl=Math.min(h.land_av,req);set('LAND_2',X.num(rl));set('IMPR_2',X.num(req-rl))}set('TOTAL_2',X.num(req));
  chk({sale:'Check Box1',sales:'Check Box2',equity:'Check Box3'}[ST.basis]||'');
  if(ST.basis==='sale'&&h.last_sale){set('Full consideration Sale Price',X.num(h.last_sale));set('Date of Sale',h.last_sale_date)}
  const L=[['Subject your house',h],...sel.map((o,i)=>['Comp '+(i+1),o])];
  for(const[p,o]of L){const g=(k,v)=>set(p+k,v,6.5);g('Property Index Number PIN',X.dpin(o.pin));g('Address',o.addr);g('Neighborhood Code',String(o.nbhd??'').replace(/\\.0$/,''));g('Proximity to subject',o===h?'':(miles(h,o)??0).toFixed(2)+' mi');g('Total Land Sq Ft',o.land_sf?X.num(o.land_sf):'');g('DesignNumber of storiesClass',o.type_resd||o.class||'');g('Number of Dwelling Units in Building','1');
    if(!eq&&o.last_sale){g('Date of sale',o.last_sale_date);g('Sale price',X.usd(o.last_sale))}
    if(eq){if(o.land_av!=null){g('Land assessment',X.usd(o.land_av));g('Improvement assessment',X.usd(o.bldg_av))}g('Total assessment',X.usd(o.av))}}
  return doc.save();
}
async function fillPtab(){""")
rep("const bytes=kind==='ev'?await evPDF():kind==='dup'?await fillDup():await fillPtab();","const bytes=kind==='ev'?await evPDF():kind==='dup'?await fillDup():kind==='will'?await fillWill():await fillPtab();")
rep("(kind==='ev'?'appeal-evidence':kind==='dup'?'dupage-comparison-grid':'PTAB-1A')","(kind==='ev'?'appeal-evidence':kind==='dup'?'dupage-comparison-grid':kind==='will'?'will-bor-complaint':'PTAB-1A')")
open(P,'w').write(s);print('ok')
