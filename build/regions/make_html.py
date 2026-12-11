import json, re
src=open('/tmp/site/index.orig.html').read()
T=json.load(open('/tmp/site/T.json'))
M={r:json.load(open(f'/tmp/appeal_{r}/site/m/meta.json')) for r in ('chi','lake','dup')}
for r in M: M[r].pop('names',None); M[r].pop('bbox',None)
def rep(old,new,count=1):
    global src
    n=src.count(old)
    assert n==count, (n, old[:120])
    src=src.replace(old,new)

CFG={
 'sub':dict(name='Suburban Cook',long='suburban Cook',pinLen=14,lv=10,odds=1,ccao=1,sales=1,year=2026,grp='township',lvlMuni='City or village',lvlTwp='Township'),
 'chi':dict(name='City of Chicago',long='the City of Chicago',short='Chicago',pinLen=14,lv=10,odds=1,ccao=1,sales=1,year=2026,grp='community area',lvlMuni='Community area',lvlTwp='Assessor township',T=T['chi'],meta=M['chi'],
   histNote='Board of Review 2015–2025, Assessor 2021–2026'),
 'lake':dict(name='Lake County',long='Lake County',short='Lake County',pinLen=10,lv=3,odds=1,ccao=0,sales=1,year=2025,grp='township',lvlMuni='City or village (mailing city)',lvlTwp='Township',T=T['lake'],meta=M['lake'],
   histNote='Lake County Board of Review 2023–2025'),
 'dup':dict(name='DuPage County',long='DuPage County',short='DuPage',pinLen=10,lv=3,odds=0,ccao=0,sales=0,year=2025,grp='township',lvlMuni='City or village',lvlTwp='Township',T=T['dup'],meta=M['dup'],
   histNote=''),
}
METHOD={
'chi':"""<p><b>Market value.</b> A gradient-boosted model trained on 348,852 arm's-length sales of City of Chicago residential property (2014–2026; same filters as suburban Cook), using size, land, age, rooms, construction, location, neighborhood and sale date. Each home is valued as of January 1 by a model that never saw that home's own sales. Median error on held-out sales is 17.7%, worse than the suburbs' 12% because the Assessor has no unit size for most Chicago condos.</p>
<p><b>Over-assessment.</b> The Assessor's market value is assessed value × 10. We compare its ratio to our market value against the neighborhood median (houses and condos separately), and compare assessed value per square foot against the neighborhood median. "Fair" assessed value is the lower benchmark; estimated savings apply the cut to the 2025 tax rate and equalizer.</p>
<p><b>Exemptions.</b> Values, ratios and odds use the assessed value before exemptions. Exemptions only reduce the tax bill.</p>
<p><b>Appeal odds.</b> Two models trained on past outcomes: Board of Review decisions 2015–2025 (2.07M residential appeals in the city) and Assessor appeals 2021–2026 (803k). Held out: Board of Review tested on 2025 after training on 2015–2024, AUC 0.80, forecast average 24% against an actual 26%. Assessor stage tested on 2026, AUC 0.81, but the top decile is over-forecast (58% predicted, 37% actual). Condos at the Board of Review use the township condo rate, as in the suburbs.</p>
<p><b>Groups.</b> Homes are grouped by the Assessor's Chicago community area; the eight Assessor townships are also in the Towns table.</p>
<p><b>What the odds mean.</b> The chance of some reduction <i>if the owner files</i>, learned from people who did file. Not the size of the cut, and not legal advice. Data: Cook County Assessor and Board of Review open data, PTAXSIM 2025.0.0.</p>""",
'lake':"""<p><b>Values.</b> Lake County assesses at one third of market value, so the Assessor's market value is assessed value × 3. The assessed value shown is the 2025 value after any 2025 Board of Review change; 2026 values are not yet in the county's public extract (the extract was last updated March 3, 2026).</p>
<p><b>Market value.</b> A gradient-boosted model trained on 128,450 sales recorded in the Chief County Assessment Office's 2024 and 2025 data extracts (the last two sales per parcel, warranty and trustee deeds, $30k–$15M, 2014–2026), using living area, lot, age, rooms, style, condition, location, neighborhood and sale date. Median error on held-out sales: 11%. <b>Six townships (Cuba, Ela, Grant, Libertyville, Shields, Vernon) no longer send house details to the county</b>, so homes there are valued without living area, bedrooms or baths, and their per-square-foot comparisons are blank.</p>
<p><b>Over-assessment.</b> The home's ratio of assessed value × 3 to our market value, against the neighborhood median; and assessed value per square foot against the neighborhood median. "Fair" is the lower benchmark; savings use the 2025 tax rate (Lake County's equalizer is 1.0).</p>
<p><b>Appeal odds.</b> One model, trained on the Lake County Board of Review's published decisions for 2023–2025 (27,475 residential complaints; success = any decrease), with the township's past success rate as a baseline. Tested on 2025 after training on 2023–2024: AUC 0.65 (0.5 is a coin flip), forecast average 27% against an actual 33%. That is much weaker than Cook's models because only three years of decisions are published, so treat the odds as a rough guide. Lake County has no separate Assessor appeal stage in this data.</p>
<p><b>Exemptions.</b> The extract gives the total exemption amount only, not the type.</p>
<p><b>What the odds mean.</b> The chance of some reduction <i>if the owner files</i>. Not legal advice. Data: Lake County Chief County Assessment Office data extracts (2024, 2025), Board of Review final decisions 2023–2025, Lake County GIS tax parcels.</p>""",
'dup':"""<p><b>What DuPage publishes.</b> DuPage County's GIS publishes every parcel with its assessed value, class, tax rate and bill for each year 2020–2025, plus building footprints. It does not publish sales, house details (living area, bedrooms, baths) or Board of Review decisions in bulk, so this section has <b>no sales-based market value and no appeal odds</b>.</p>
<p><b>Values.</b> DuPage assesses at one third of market value, so the Assessor's market value is assessed value × 3. Values are the final 2025 values.</p>
<p><b>Neighbor comparison.</b> In place of a sales check, each home's assessed value per square foot of building footprint is compared with the median for homes in the same tax code (houses and condos separately; at least 20 homes). Footprint is the ground area of the buildings on the lot, not living area, so a two-storey house has about half its living area as footprint. A home well above its neighbors on this measure may be worth checking against recent sales of similar homes, but this is a screen, not evidence for an appeal. Condo units have no footprint of their own.</p>
<p><b>Change since 2020.</b> The home's assessed value now against 2020, beside the median change for its tax code.</p>
<p>Data: DuPage County GIS assessment parcels 2020–2025 and building footprints.</p>""",
}
MAPNOTE={
'chi':"<p>Bills are PTAXSIM 2025.0.0 tax bills for tax year 2025, summed over all PINs that share a parcel polygon. Land area is the polygon's area. Appeal layers come from the Chicago appeal model (2026 assessments, houses and condos). Lots are labelled by community area.</p>",
'lake':"<p>Bills are the 2025 real estate tax in the Lake County assessment data extract (tax year 2024, payable 2025, as the county labels it), one dot per parcel at its centroid, sized by parcel area from Lake County GIS. Town names are the property's mailing city. Appeal layers use the Board of Review model; there is no Assessor-stage odds layer.</p>",
'dup':"<p>Bills are the 2025 tax amounts on DuPage County's assessment parcels, one dot per parcel, sized by parcel area. Condo units without their own parcel polygon are not drawn. There are no appeal odds or savings layers for DuPage; \"Above neighbors\" shows how far a home's assessed value per square foot of building footprint sits above the median in its tax code.</p>",
}
for r in METHOD: CFG[r]['method']=METHOD[r]; CFG[r]['mapNote']=MAPNOTE[r]

boot="""<script>
window.RCS=%s;
(function(){const m=location.hash.match(/^#(chi|lake|dup)(?:\\/|$)/);window.RG=m?m[1]:'sub';window.RC=RCS[RG];
 window.RB=RG==='sub'?'':'r/'+RG+'/';
 window.H=v=>RG==='sub'?'#'+v:'#'+RG+'/'+v;
 window.VH=()=>{const h=location.hash.slice(1);return RG==='sub'?h:h.replace(/^[a-z]+\\/?/,'')};
 addEventListener('hashchange',e=>{const m=location.hash.match(/^#(chi|lake|dup)(?:\\/|$)/);const r=m?m[1]:'sub';if(r!==RG){e.stopImmediatePropagation();location.reload()}});
})();
</script>"""%json.dumps(CFG,ensure_ascii=False)
rep('</style><script>new MutationObserver', '</style>'+boot+'<script>new MutationObserver')
rep('<title>Suburban Cook property tax and appeals</title>','<title>Suburban Cook property tax and appeals</title>')
# CSS for region tier
rep('.topbar .prog{','.rnav{display:flex;gap:4px;flex-wrap:wrap}.rnav a{padding:6px 12px;border-radius:20px;border:1.5px solid var(--line);color:var(--ink);text-decoration:none;font-weight:600;font-size:14px;min-height:36px;display:inline-flex;align-items:center}.rnav a.on{border-color:var(--acc);background:var(--acc);color:#fff}\n.tb2{padding-top:0}.rnote{background:var(--card);border-radius:10px;padding:12px 14px;margin:14px 0}\n.topbar .prog{')
# header
rep('''<a class="brand" href="#map">Suburban Cook property tax</a>
<nav><a href="#map" id="nm">Map</a><a href="#lookup" id="nl">Look up a home</a><a href="#candidates" id="nc">Appeal candidates</a><a href="#towns" id="nt">Towns</a></nav>
<div class="sbox">''','''<a class="brand" href="#map">Chicagoland property tax</a>
<nav class="rnav" id="rnav" aria-label="Region"><a href="#map" data-r="sub">Suburban Cook</a><a href="#chi/map" data-r="chi">City of Chicago</a><a href="#lake/map" data-r="lake">Lake County</a><a href="#dup/map" data-r="dup">DuPage County</a></nav>
</div><div class="tb tb2">
<nav aria-label="Page"><a href="#map" id="nm">Map</a><a href="#lookup" id="nl">Look up a home</a><a href="#candidates" id="nc">Appeal candidates</a><a href="#towns" id="nt">Towns</a></nav>
<div class="sbox">''')
rep('<div class="mhead"><h1>','<div class="mhead"><h1 id="mh1">')
rep('<p class="mut" style="margin:0">Colour every lot','<p class="mut" style="margin:0" id="mlede">Colour every lot')
rep('<div><b>$10.87B</b><span>billed, all classes</span></div><div><b>811,838</b><span>lots mapped</span></div>','<div><b id="fTot">$10.87B</b><span>billed, all classes</span></div><div><b id="fN">811,838</b><span>lots mapped</span></div>')
rep('<div class="mnotes"><details><summary>How the map is built</summary>','<div class="mnotes"><details id="mdet"><summary>How the map is built</summary>')
rep('<h1 style="margin-top:8px">Is this home fairly assessed, and would an appeal win?</h1>\n<div class="mut">','<h1 style="margin-top:8px" id="lh1">Is this home fairly assessed, and would an appeal win?</h1>\n<div class="mut" id="llede">')
rep('<h2 style="margin-top:8px">Top appeal candidates by township</h2>','<h2 style="margin-top:8px" id="ch2">Top appeal candidates by township</h2>')
rep('<div><label for="ctw">Township</label>','<div><label for="ctw" id="ctwl">Township</label>')
rep('<h2>How each town compares across suburban Cook</h2>','<h2 id="th2">How each town compares across suburban Cook</h2>')
rep('<p class="small mut">Over/under vs suburban median:','<p class="small mut" id="tnote">Over/under vs suburban median:')
rep('<select id="tlev"><option value="muni">City or village</option><option value="twp">Township</option></select>','<select id="tlev"><option value="muni" id="tlm">City or village</option><option value="twp" id="tlt">Township</option></select>')

# ---------- main script
rep("""const T={10:'Barrington',""","""let T={10:'Barrington',""")
rep("const SHARE='https://claude.ai/artifact/Seu4GapGMNmedaHR7cCFV6';","""const SHARE='https://claude.ai/artifact/Seu4GapGMNmedaHR7cCFV6';
if(RC.T)T=RC.T;
const LV=RC.lv,RN=RC.long,PINRE=new RegExp('^p\\\\d{'+RC.pinLen+'}$');
document.querySelectorAll('#rnav a').forEach(a=>a.classList.toggle('on',a.dataset.r===RG));
document.querySelector('.brand').href=H('map');
[['nm','map'],['nl','lookup'],['nc','candidates'],['nt','towns']].forEach(([i,v])=>$(i).href=H(v));
if(!RC.odds)$('nc').hidden=true;
if(RG!=='sub'){
  document.title=RC.name+' property tax'+(RC.odds?' and appeals':'');
  $('lh1').textContent=RC.odds?'Is this home fairly assessed, and would an appeal win?':'How does this home’s assessment compare with its neighbors?';
  $('llede').textContent=RC.name+' houses and condos, '+RC.year+' assessments. Search an address or PIN in the bar above.';
  $('ch2').textContent='Top appeal candidates by '+RC.grp;$('ctwl').textContent=RC.grp[0].toUpperCase()+RC.grp.slice(1);
  $('th2').textContent='How each town compares across '+RC.long;
  $('tlm').textContent=RC.lvlMuni;$('tlt').textContent=RC.lvlTwp;
  $('tnote').textContent=RC.sales?`Over/under vs ${RC.short} median: the town's median ratio of the Assessor's market value (assessed value × ${LV}) to our sales-based value, compared with the ${RC.short} median. Positive means homes there are assessed higher relative to what they sell for. "Over-assessed vs neighbors" is the share of homes assessed 10%+ above their own neighborhood's ratio; "under" is 10%+ below. Candidates: Board odds 65%+ and estimated savings $250+ a year.`:'Medians of 2025 assessed values and tax bills. DuPage publishes no sales, so there is no sales-based comparison here.';
  const fd=$('fdet');fd.innerHTML='<summary>How the numbers are made, and how far to trust them</summary>'+RC.method;
  const md=$('mdet');md.innerHTML='<summary>How the map is built</summary>'+RC.mapNote;
}
const dpin=p=>RC.pinLen===14?p.replace(/^(\\d\\d)(\\d\\d)(\\d{3})(\\d{3})(\\d{4})$/,'$1-$2-$3-$4-$5'):p.replace(/^(\\d\\d)(\\d\\d)(\\d{3})(\\d{3})$/,'$1-$2-$3-$4');""")
rep("const dpin=p=>p.replace(/^(\\d\\d)(\\d\\d)(\\d{3})(\\d{3})(\\d{4})$/,'$1-$2-$3-$4-$5');\n","")
rep("EXN={homeowner:'Homeowner',","EXN={total:'Total exemptions',homeowner:'Homeowner',")
rep("fetch('d/t'+t+'.txt')","fetch(RB+'d/t'+t+'.txt')")
rep("o.mv=o.av*10;","o.mv=o.av*LV;")
rep("fetch('d/idx.txt')","fetch(RB+'d/idx.txt')")
rep("if(/^#p\\d{14}$/.test(location.hash))route();","if(PINRE.test(VH()))route();")
rep("location.hash='p'+a[2]","location.hash=H('p'+a[2])")
rep("That PIN is not in this list of suburban homes.","That PIN is not in this list of '+esc(RC.name)+' homes.")
rep("'<div class=\"empty\">Loading '+esc(T[e[3]]||'')+' township…</div>'","'<div class=\"empty\">Loading '+esc(T[e[3]]||'')+' '+RC.grp+'…</div>'")
rep("That township’s data did not load.","That area’s data did not load.")
rep("No 2026 record for that PIN.","No '+RC.year+' record for that PIN.")
# verdict
rep("const verdict=over?","const verdict=!RC.sales?(relS==null?`<p class=\"verdict\">No building footprint on file, so there is no per-square-foot comparison.</p>`:relS>0.1?`<p class=\"verdict over\">Assessed ${pct(relS)} above similar ${kind} in its tax code, per square foot of building footprint.</p>`:relS<-0.1?`<p class=\"verdict fair\">Assessed ${pct(-relS)} below similar ${kind} in its tax code, per square foot of building footprint.</p>`:`<p class=\"verdict fair\">Assessed in line with similar ${kind} in its tax code.</p>`):over?")
# odds block + dl
old_odds='''    <div class="odds">
      <div class="odd"><span class="small mut">If appealed at the Board of Review</span><b>${pct(h.p_bor)}</b><div class="meter"><i style="width:${(h.p_bor||0)*100}%"></i></div><div class="small mut">${h.is_condo?'Township condo rate, 2023–25 (condos are decided building by building)':'Chance of some reduction'}</div></div>
      <div class="odd"><span class="small mut">If appealed at the Assessor</span><b>${pct(h.p_ccao)}</b><div class="meter"><i style="width:${(h.p_ccao||0)*100}%"></i></div><div class="small mut">On the 2026 mailed value</div></div>
    </div>'''
new_odds='''    ${!RC.odds?`<div class="rnote small">DuPage County does not publish sales or Board of Review decisions in bulk, so there are no appeal odds or sales-based market value here. See “How the numbers are made” below.</div>`:`<div class="odds"${RC.ccao?'':' style="grid-template-columns:minmax(0,1fr)"'}>
      <div class="odd"><span class="small mut">If appealed at the Board of Review</span><b>${pct(h.p_bor)}</b><div class="meter"><i style="width:${(h.p_bor||0)*100}%"></i></div><div class="small mut">${h.is_condo&&RG!=='lake'?'Township condo rate, 2023–25 (condos are decided building by building)':RG==='lake'?'Chance of some reduction, based on '+RC.year+' values. A rough guide: see below.':'Chance of some reduction'}</div></div>
      ${RC.ccao?`<div class="odd"><span class="small mut">If appealed at the Assessor</span><b>${pct(h.p_ccao)}</b><div class="meter"><i style="width:${(h.p_ccao||0)*100}%"></i></div><div class="small mut">On the 2026 mailed value</div></div>`:''}
    </div>`}'''
rep(old_odds,new_odds)
old_dl='''      <dt>Assessed value, 2026, before exemptions ${h.av_cert!=null?'(Assessor certified)':'(mailed)'}</dt><dd>${usd(h.av)}</dd>
      <dt>Assessor’s market value (AV × 10)</dt><dd>${usd(h.mv)}</dd>
      <dt>Our sales-based market value</dt><dd>${usd(h.emv)}</dd>
      <dt>Ratio: this home / neighborhood median</dt><dd>${num(h.ratio,3)} / ${num(g.medRatio,3)}</dd>
      <dt>AV per sq ft: this home / neighborhood / 10 comps</dt><dd>${h.avsf?'$'+num(h.avsf,2):'–'} / $${num(g.medAvsf,2)} / ${cAvsf?'$'+num(cAvsf,2):'–'}</dd>
      <dt>Fair assessed value (lower benchmark)</dt><dd>${usd(h.fair_av)}</dd>
      <dt>Estimated yearly savings if cut to fair</dt><dd><b>${usd(h.est_savings)}</b></dd>'''
new_dl='''      <dt>Assessed value, ${RC.year}, before exemptions ${RG==='sub'||RG==='chi'?(h.av_cert!=null?'(Assessor certified)':'(mailed)'):'(final)'}</dt><dd>${usd(h.av)}</dd>
      <dt>Assessor’s market value (AV × ${LV})</dt><dd>${usd(h.mv)}</dd>
      ${RC.sales?`<dt>Our sales-based market value</dt><dd>${usd(h.emv)}</dd>
      <dt>Ratio: this home / neighborhood median</dt><dd>${num(h.ratio,3)} / ${num(g.medRatio,3)}</dd>`:`<dt>Assessed value in 2020</dt><dd>${usd(h.av20)}</dd>
      <dt>Change since 2020: this home / tax code median</dt><dd>${h.av20?pct(h.av/h.av20-1):'–'} / ${pct(g.medG5!=null?g.medG5-1:null)}</dd>`}
      <dt>AV per sq ft${RC.sales?'':' of footprint'}: this home / neighborhood / 10 comps</dt><dd>${h.avsf?'$'+num(h.avsf,2):'–'} / ${g.medAvsf?'$'+num(g.medAvsf,2):'–'} / ${cAvsf?'$'+num(cAvsf,2):'–'}</dd>
      <dt>${RC.sales?'Fair assessed value (lower benchmark)':'Assessed value at the neighbor median per sq ft'}</dt><dd>${usd(h.fair_av)}</dd>
      ${RC.sales?`<dt>Estimated yearly savings if cut to fair</dt><dd><b>${usd(h.est_savings)}</b></dd>`:''}'''
rep(old_dl,new_dl)
rep("<dt>2025 tax bill before exemptions</dt><dd>${usd(h.billg)}</dd>","<dt>2025 tax bill before exemptions${RG==='sub'||RG==='chi'?'':' (estimated)'}</dt><dd>${usd(h.billg)}</dd>")
rep("<dt>Exemptions on the 2025 bill</dt><dd>${h.exe?h.exe.split(',').map(x=>{const[t,a]=x.split(':');return esc(EXN[t]||t)+' '+usd(a*h.rate/100)}).join('<br>'):'None'}</dd>",
    "<dt>Exemptions on the 2025 bill</dt><dd>${h.exe?h.exe.split(',').map(x=>{const[t,a]=x.split(':');return esc(EXN[t]||t)+' '+usd(a*h.rate/100)}).join('<br>'):'None'}</dd>")
rep("<dt>Last recorded sale</dt><dd>${h.last_sale?usd(h.last_sale)+' ('+esc(h.last_sale_date)+')':'None since 2014'}</dd>",
    "${RC.sales?`<dt>Last recorded sale</dt><dd>${h.last_sale?usd(h.last_sale)+' ('+esc(h.last_sale_date)+')':'None since 2014'}</dd>`:''}")
# share link + header line
rep('value="${SHARE}#p${esc(h.pin)}"','value="${SHARE}${H(\'p\'+esc(h.pin))}"')
rep("· ${esc(T[h.twp])} township · neighborhood ${esc(h.nbhd)}","· ${esc(T[h.twp])} ${RC.grp} · ${RG==='dup'?'tax code':'neighborhood'} ${esc(h.nbhd)}")
# metrics table
rep("const M=[['Assessor market value','mv',usd],['Assessed value per sq ft','avsf',v=>'$'+num(v,2)],['Living area (sq ft)','bldg_sf',num],",
    "const M=[['Assessor market value','mv',usd],['Assessed value per sq ft'+(RC.sales?'':' of footprint'),'avsf',v=>'$'+num(v,2)],[RC.sales?'Living area (sq ft)':'Building footprint (sq ft)','bldg_sf',num],")
rep("['Assessment-to-value ratio','ratio',v=>num(v,3)],['Our market value','emv',usd]];","['Assessment-to-value ratio','ratio',v=>num(v,3)],['Our market value','emv',usd]].filter(([,k])=>RC.sales||!['beds','baths','ratio','emv'].includes(k));")
rep("<th>In suburban Cook</th>","<th>In ${esc(RC.short||'suburban Cook')}</th>")
# scatter/minimap labels
rep('<span>Line: neighborhood median value per sq ft</span></div>','<span>Line: neighborhood median value per sq ft</span></div>')
rep('<h2 style="margin-top:22px">Nearby homes</h2><div class="small mut">Homes within about half a mile, coloured by Board of Review appeal odds. Click a dot to open that home.</div>',
    '<h2 style="margin-top:22px">Nearby homes</h2><div class="small mut">Homes within about half a mile, coloured by ${RC.odds?\'Board of Review appeal odds\':\''+"${RN}"+' percentile of assessed value per sq ft of footprint\'}. Click a dot to open that home.</div>')
rep('<div class="legend"><span><i style="background:#ffe08a"></i>under 40%</span><span><i style="background:#f7871f"></i>40–70%</span><span><i style="background:#b0220f"></i>70%+</span>',
    '<div class="legend"><span><i style="background:#ffe08a"></i>under ${RC.odds?\'40%\':\'40th\'}</span><span><i style="background:#f7871f"></i>${RC.odds?\'40–70%\':\'40th–70th\'}</span><span><i style="background:#b0220f"></i>${RC.odds?\'70%+\':\'70th+\'}</span>')
rep('<a class="mapbtn" href="#m${esc(h.pin)}">','<a class="mapbtn" href="${H(\'m\'+esc(h.pin))}">')
rep('<h2>Comparable ${kind} in the neighborhood</h2><div class="small mut">Closest on living area, age, bedrooms and class.</div>',
    '<h2>Comparable ${kind} in the ${RG===\'dup\'?\'tax code\':\'neighborhood\'}</h2><div class="small mut">Closest on ${RC.sales?\'living area, age, bedrooms and class\':\'building footprint and age\'}.</div>')
rep('<th class="n">Last sale</th></tr></thead><tbody>','${RC.sales?\'<th class="n">Last sale</th>\':\'\'}</tr></thead><tbody>')
rep("<td class=\"n\">${o.last_sale?usd(o.last_sale)+' '+esc((o.last_sale_date||'').slice(0,4)):'–'}</td></tr>`).join('')}","${RC.sales?`<td class=\"n\">${o.last_sale?usd(o.last_sale)+' '+esc((o.last_sale_date||'').slice(0,4)):'–'}</td>`:''}</tr>`).join('')}")
rep("<h2>Appeal history</h2>\n  <div","${RC.odds?`<h2>Appeal history</h2>`:''}\n  <div${RC.odds?'':' hidden'}")
rep("'<p class=\"mut\">No appeals on record for this PIN (Board of Review 2015–2025, Assessor 2021–2026).</p>'}`;",
    "(RC.odds?'<p class=\"mut\">No appeals on record for this PIN ('+(RC.histNote||'Board of Review 2015–2025, Assessor 2021–2026')+').</p>':'')}`;")
rep("<td>${r.st==='B'?'Board of Review':'Assessor'}</td>","<td>${r.st==='B'?'Board of Review':'Assessor'}</td>")
# neighborhood medians: add medG5
rep("for(const k in byN){const g=byN[k];g.medRatio=med(g.map(o=>o.ratio));g.medAvsf=med(g.map(o=>o.avsf))}",
    "for(const k in byN){const g=byN[k];g.medRatio=med(g.map(o=>o.ratio));g.medAvsf=med(g.map(o=>o.avsf));g.medG5=med(g.map(o=>o.av20?o.av/o.av20:null))}")
# scatter: y = mv, works. axis label
rep('Living area, sq ft</text>`;','${RC.sales?\'Living area\':\'Building footprint\'}, sq ft</text>`;')
rep("${v>=1e6?'$'+(v/1e6)+'M':'$'+(v/1e3)+'k'}","${v>=1e6?'$'+(v/1e6)+'M':'$'+(v/1e3)+'k'}")
rep("if(g.medAvsf)o+=`<line x1=\"${X(0)}\" y1=\"${Y(0)}\" x2=\"${X(x1)}\" y2=\"${Y(g.medAvsf*10*x1)}\"","if(g.medAvsf)o+=`<line x1=\"${X(0)}\" y1=\"${Y(0)}\" x2=\"${X(x1)}\" y2=\"${Y(g.medAvsf*LV*x1)}\"")
rep("No living area on file for this home","No ${RC.sales?'living area':'building footprint'} on file for this home")
# minimap colour
rep("const cf=p=>p==null?'#999':p<.4?'#ffe08a':p<.7?'#f7871f':'#b0220f';","const cf0=p=>p==null?'#999':p<.4?'#ffe08a':p<.7?'#f7871f':'#b0220f';const cf=RC.odds?cf0:(p=>cf0(p));const ov=o=>RC.odds?o.p_bor:(o.pc_avsf==null?null:o.pc_avsf/100);")
rep('fill="${cf(r.p_bor)}" data-p="${esc(r.pin)}" style="cursor:pointer"><title>${esc(r.addr||\'\')} · ${pct(r.p_bor)}</title>','fill="${cf(ov(r))}" data-p="${esc(r.pin)}" style="cursor:pointer"><title>${esc(r.addr||\'\')} · ${RC.odds?pct(r.p_bor):\'pct \'+(r.pc_avsf??\'–\')}</title>')
rep('r="4.5" fill="${cf(h.p_bor)}"/>','r="4.5" fill="${cf(ov(h))}"/>')
rep("mm.onclick=e=>{const c=e.target.closest('circle[data-p]');if(c){location.hash='p'+c.dataset.p;","mm.onclick=e=>{const c=e.target.closest('circle[data-p]');if(c){location.hash=H('p'+c.dataset.p);")
rep("const b=e.target.closest('button.lk');if(b){location.hash='p'+b.dataset.p;scrollTo({top:0})}});\n// towns","const b=e.target.closest('button.lk');if(b){location.hash=H('p'+b.dataset.p);scrollTo({top:0})}});\n// towns")
# towns
rep("const TC=[['homes','Homes',num],['mv_assessor','Median Assessor value',usd],['mv_est','Median sales-based value',usd],['vs_county','Over/under vs suburban median',",
    "let TC=[['homes','Homes',num],['mv_assessor','Median Assessor value',usd],['mv_est','Median sales-based value',usd],['vs_county','Over/under vs '+(RC.short||'suburban')+' median',")
rep("async function towns(){","if(!RC.sales)TC=TC.filter(([k])=>['homes','mv_assessor','bill','bill_sf','sf','age'].includes(k));\nif(!RC.sales)TC=TC.map(x=>x[0]==='sf'?['sf','Median footprint sq ft',num]:x[0]==='bill_sf'?['bill_sf','Median tax per footprint sq ft',x[2]]:x);\nasync function towns(){")
rep("SUM=await fetch('d/summary.json')","SUM=await fetch(RB+'d/summary.json')")
rep("$('tlede').textContent=`${C.homes.toLocaleString('en-US')} homes. Suburban median assessment ratio ${C.ratio}. ${C.cand.toLocaleString('en-US')} homes (${pct(C.cand/C.homes)}) look like appeal candidates.`;",
    "$('tlede').textContent=RC.sales?`${C.homes.toLocaleString('en-US')} homes. ${RG==='sub'?'Suburban':RC.short} median assessment ratio ${C.ratio}. ${C.cand.toLocaleString('en-US')} homes (${pct(C.cand/C.homes)}) look like appeal candidates.`:`${C.homes.toLocaleString('en-US')} homes.`;")
# candidates
rep("$('cst').textContent='Loading '+T[t]+' township…'","$('cst').textContent='Loading '+T[t]+' '+RC.grp+'…'")
rep("homes in ${T[t]} township pass. Showing the top 200.`;","homes in ${T[t]} ${RC.grp} pass. Showing the top 200.`;")
rep("<th class=\"n\">Board odds</th><th class=\"n\">Assessor odds</th>","<th class=\"n\">Board odds</th>${RC.ccao?'<th class=\"n\">Assessor odds</th>':''}")
rep("<td class=\"n\">${pct(o.p_bor)}</td><td class=\"n\">${pct(o.p_ccao)}</td>","<td class=\"n\">${pct(o.p_bor)}</td>${RC.ccao?`<td class=\"n\">${pct(o.p_ccao)}</td>`:''}")
rep("['ctw','ctype','cmin','csort'].forEach(i=>{try{const v=localStorage.getItem('af_'+i);if(v)$(i).value=v}catch{}});","['ctw','ctype','cmin','csort'].forEach(i=>{try{const v=localStorage.getItem('af_'+RG+i);if(v&&[...$(i).options].some(o=>o.value===v))$(i).value=v}catch{}});")
rep("cands()}))","cands()}))") 
rep("['ctw','ctype','cmin','csort'].forEach(i=>$(i).addEventListener('change',()=>{try{localStorage.setItem('af_'+i,$(i).value)}catch{}","['ctw','ctype','cmin','csort'].forEach(i=>$(i).addEventListener('change',()=>{try{localStorage.setItem('af_'+RG+i,$(i).value)}catch{}")
rep("$('ctab').addEventListener('click',e=>{const b=e.target.closest('button.lk');if(b){location.hash='p'+b.dataset.p;","$('ctab').addEventListener('click',e=>{const b=e.target.closest('button.lk');if(b){location.hash=H('p'+b.dataset.p);")
rep("$('ctw').innerHTML=Object.entries(T).map(","$('ctw').innerHTML=Object.entries(T).sort((a,b)=>a[1].localeCompare(b[1])).filter(([k])=>k!=='0').map(")
# route
rep("function route(){const hs=location.hash.slice(1);const isC=hs==='candidates',isT=hs==='towns',isM=hs===''||hs==='map'||/^m\\d{14}$/.test(hs),isL=!isC&&!isT&&!isM;",
    "function route(){const hs=VH();const isC=hs==='candidates'&&RC.odds,isT=hs==='towns',isM=hs===''||hs==='map'||new RegExp('^m\\\\d{'+RC.pinLen+'}$').test(hs),isL=!isC&&!isT&&!isM;")
rep("if(/^p\\d{14}$/.test(hs)&&IDX.length)show(hs.slice(1));}","if(PINRE.test(hs)&&IDX.length)show(hs.slice(1));}")
rep("addEventListener('hashchange',()=>{route();if(!/^#m/.test(location.hash))scrollTo({top:0})});","addEventListener('hashchange',()=>{route();if(!/^m/.test(VH()))scrollTo({top:0})});")

# ---------- map script
rep("{\nconst META={","{\nlet META=RG==='sub'?{")
rep('"year": 2025};\nconst N=META.n,[X0,X1,Y0,Y1]=META.bbox;','"year": 2025}:null;\nlet N,X0,X1,Y0,Y1;const setMeta=m=>{META=m;N=META.n;[X0,X1,Y0,Y1]=META.bbox};if(META)setMeta(META);')
rep("function hasA(i){return pb&&pb[i]!==255}","function hasA(i){return pb&&(nh?nh[i]>0:pb[i]!==255)}")
rep("function passF(i){if(!F.pb&&!F.ov&&!F.sv)return true;if(!hasA(i))return false;return pb[i]>=F.pb&&ov[i]>=F.ov&&sv[i]>=F.sv}",
    "function passF(i){if(!F.pb&&!F.ov&&!F.sv)return true;if(!hasA(i))return false;return (!F.pb||pb[i]!==255&&pb[i]>=F.pb)&&ov[i]>=F.ov&&sv[i]>=F.sv}")
rep("const ok=i=>am?hasA(i):tax[i]>0;","const ok=i=>am?hasA(i)&&(mode!=='pb'||pb[i]!==255):tax[i]>0;")
rep("const T={nom:'2025 tax bill per lot',sq:'2025 tax per sq ft of land',pb:'Board of Review appeal odds (homes)',ov:'Over-assessed: cut to fair value',sv:'Estimated yearly savings from appeal'};",
    "const T={nom:'2025 tax bill per lot',sq:'2025 tax per sq ft of land',pb:'Board of Review appeal odds (homes)',ov:RC.sales?'Over-assessed: cut to fair value':'Above neighbors: share of assessed value above the tax-code median per footprint sq ft',sv:'Estimated yearly savings from appeal'};")
rep("const m=location.hash.match(/^#m(\\d{14})$/);if(!m||!pins||!deckgl)return;\n  const p10=+m[1].slice(0,10);",
    "const m=VH().match(new RegExp('^m(\\\\d{'+RC.pinLen+'})$'));if(!m||!pins||!deckgl)return;\n  const p10=+m[1].slice(0,10);")
rep("addEventListener('hashchange',()=>{if(/^#m\\d{14}$/.test(location.hash))goHash()});","addEventListener('hashchange',()=>{if(/^m\\d+$/.test(VH()))goHash()});")
rep("const a=hasA(index)?`<br>${nh[index]>1?nh[index]+' homes; best candidate:':'Home:'} Board odds <b>${pb[index]}%</b>, Assessor ${pc[index]}%<br>Over-assessed ${ov[index]}% · savings <b>$${sv[index].toLocaleString()}</b>/yr<br><i>Click for the appeal finder</i>`:'';",
    "const a=hasA(index)?(RC.odds?`<br>${nh[index]>1?nh[index]+' homes; best candidate:':'Home:'} Board odds <b>${pb[index]}%</b>${RC.ccao?`, Assessor ${pc[index]}%`:''}<br>Over-assessed ${ov[index]}% · savings <b>$${sv[index].toLocaleString()}</b>/yr<br><i>Click for the home page</i>`:`<br>Home: above neighbors ${ov[index]}%<br><i>Click for the home page</i>`):'';")
rep("const setM=m=>{if(AM(m)&&!pb)return;","const setM=m=>{if(AM(m)&&!pb)return;if(!RC.odds&&(m==='pb'||m==='sv'))m='nom';")
old_lot="const p14=String(pins[index]).padStart(10,'0')+String(suf[index]).padStart(4,'0');\n  const dp=p14.replace(/(\\d\\d)(\\d\\d)(\\d{3})(\\d{3})(\\d{4})/,'$1-$2-$3-$4-$5');"
new_lot="const p14=String(pins[index]).padStart(10,'0')+(RC.pinLen===14?String(suf[index]).padStart(4,'0'):'');\n  const dp=RC.pinLen===14?p14.replace(/(\\d\\d)(\\d\\d)(\\d{3})(\\d{3})(\\d{4})/,'$1-$2-$3-$4-$5'):p14.replace(/(\\d\\d)(\\d\\d)(\\d{3})(\\d{3})/,'$1-$2-$3-$4');"
rep(old_lot,new_lot)
rep("<dt>Board of Review odds</dt><dd>${pb[index]}%</dd><dt>Assessor odds</dt><dd>${pc[index]}%</dd><dt>Over-assessed</dt><dd>${ov[index]}%</dd><dt>Est. savings / yr</dt><dd>$${sv[index].toLocaleString()}</dd>",
    "${RC.odds?`<dt>Board of Review odds</dt><dd>${pb[index]}%</dd>`:''}${RC.ccao?`<dt>Assessor odds</dt><dd>${pc[index]}%</dd>`:''}<dt>${RC.sales?'Over-assessed':'Above neighbors'}</dt><dd>${ov[index]}%</dd>${RC.odds?`<dt>Est. savings / yr</dt><dd>$${sv[index].toLocaleString()}</dd>`:''}")
rep('<a href="#p${p14}">Open this home</a>','<a href="${H(\'p\'+p14)}">Open this home</a>')
rep("<dt>AV per sq ft, county pct</dt>","<dt>AV per sq ft, ${RG==='sub'?'county':'region'} pct</dt>")
# load(): fetch meta for non-sub, paths, texts
rep("async function load(){\n  const r=await fetch('m/lots.txt');if(!r.ok)throw 0;",
"""async function load(){
  if(!META)setMeta(await fetch(RB+'m/meta.json').then(r=>r.json()));
  if(RG!=='sub'){const b=META.total;$('mh1').textContent=`${RC.name} lots were billed $${(b/1e9).toFixed(1)} billion in property tax for 2025`;$('fTot').textContent='$'+(b/1e9).toFixed(2)+'B';$('fN').textContent=N.toLocaleString('en-US');
    $('mSel').options[0].textContent='All of '+RC.long;
    if(!RC.odds){$('mlede').textContent='Colour every lot by its tax bill, by tax per square foot of land, or by how far a home is assessed above similar homes in its tax code. DuPage publishes no sales or appeal outcomes, so there are no odds or savings layers. Hover a dot for details; click a home to open it.';
      document.querySelectorAll('#mSeg [data-m=pb],#mSeg [data-m=sv]').forEach(b=>b.hidden=true);$('mSeg').querySelector('[data-m=ov]').textContent='Above neighbors';
      ['fPb','fSv'].forEach(i=>$(i).closest('.flt').hidden=true);$('fOv').previousElementSibling.textContent='Above neighbors'}
    if(!RC.ccao)document.querySelectorAll('.flt label[for=fPb]').forEach(l=>l.textContent='Board odds')}
  const r=await fetch(RB+'m/lots.txt');if(!r.ok)throw 0;""")
rep("$('mload').textContent=`Loading lots… ${(got/1e6).toFixed(1)} of 7.4 MB`","$('mload').textContent=`Loading lots… ${(got/1e6).toFixed(1)} MB`")
rep("$('mload').textContent='Unpacking 811,838 lots…';","$('mload').textContent='Unpacking '+N.toLocaleString('en-US')+' lots…';")
rep("fetch('m/pins.txt')","fetch(RB+'m/pins.txt')")
rep("fetch('m/appeal.txt')","fetch(RB+'m/appeal.txt')")
rep("let m='nom';try{m=localStorage.getItem('tm_mode')||'nom'}catch{}","let m='nom';try{m=localStorage.getItem('tm_mode')||'nom'}catch{}if(!RC.odds&&(m==='pb'||m==='sv'))m='nom';")
open('/tmp/site/index.html','w').write(src)
print('ok', len(src))
