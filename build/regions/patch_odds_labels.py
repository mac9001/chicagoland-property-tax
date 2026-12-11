import sys
F=sys.argv[1]; t=open(F).read()
def R(a,b,cnt=1):
    global t
    n=t.count(a)
    if n!=cnt: raise SystemExit(f'count {n}!={cnt}: {a[:80]}')
    t=t.replace(a,b)
ON="(RC.oName||'Board of Review')"; OS="(RC.oShort||'Board odds')"
# appeal history neighborhood count + text
R("if(s.includes(':B:')&&+s.slice(0,4)>=2023)","if(s.includes(':'+(RC.oS||'B')+':')&&+s.slice(0,4)>=(RC.oFrom||2023))")
R("Board of Review appeals won a reduction in 2023–2025 (${pct(nw/nb)})`:'no Board of Review appeals recorded 2023–2025'}",
  "${"+ON+"} appeals won a reduction in ${RC.oFrom||2023}–${RC.oTo||2025} (${pct(nw/nb)})`:'no '+"+ON+"+' appeals recorded '+(RC.oFrom||2023)+'–'+(RC.oTo||2025)}")
R("${r.st==='B'?'Board of Review':'Assessor'}","${r.st==='B'?'Board of Review':r.st==='P'?'State appeal board (PTAB)':'Assessor'}")
# odds box
R('<span class="small mut">If appealed at the Board of Review</span>','<span class="small mut">If appealed at ${RC.oAt||\'the Board of Review\'}</span>')
R("${h.is_condo&&RG!=='lake'?'Township condo rate","${RC.oNote?RC.oNote:h.is_condo&&RG!=='lake'?'Township condo rate")
R("coloured by ${RC.odds?'Board of Review appeal odds'","coloured by ${RC.odds?"+ON+"+' appeal odds'")
R("['p_bor','Average Board odds',pct]","['p_bor','Average '+"+OS+",pct]")
R("${RC.odds?`<dt>Board of Review odds</dt>","${RC.odds?`<dt>${"+ON+"} odds</dt>")
R("Home:'} Board odds <b>","Home:'} ${"+OS+"} <b>")
R("pb:'Board of Review appeal odds (homes)'","pb:"+ON+"+' appeal odds (homes)'")
R('<th class="n">Board odds</th>${RC.ccao','<th class="n">${'+OS+'}</th>${RC.ccao')
R("Candidates: Board odds 65%+ and estimated savings $250+ a year.`:","Candidates: ${"+OS+"} ${Math.round((RC.cmin||.65)*100)}%+ and estimated savings $250+ a year.`:")
# candidates filter label set at init (after tnote assignment)
R("$('tlm').textContent=RC.lvlMuni;","$('tlm').textContent=RC.lvlMuni;if(RC.oName)$('cmin').previousElementSibling.textContent=RC.oName+' odds at least';if(RC.cmin)$('cmin').value=RC.cmin;")
# footprint instead of living area where RC.fp
R("'Assessed value per sq ft'+(RC.sales?'':' of footprint')","'Assessed value per sq ft'+(RC.sales&&!RC.fp?'':' of footprint')")
R("[RC.sales?'Living area (sq ft)':'Building footprint (sq ft)'","[RC.sales&&!RC.fp?'Living area (sq ft)':'Building footprint (sq ft)'")
R(".filter(([,k])=>RC.sales||!['beds','baths','ratio','emv'].includes(k))",".filter(([,k])=>RC.sales?!(RC.fp&&['beds','baths','age'].includes(k)):!['beds','baths','ratio','emv'].includes(k))")
R("<dt>AV per sq ft${RC.sales?'':' of footprint'}","<dt>AV per sq ft${RC.sales&&!RC.fp?'':' of footprint'}")
R("Closest on ${RC.sales?'living area, age, bedrooms and class'","Closest on ${RC.sales&&!RC.fp?'living area, age, bedrooms and class'")
R("${RC.sales?'Living area':'Building footprint'}, sq ft</text>","${RC.sales&&!RC.fp?'Living area':'Building footprint'}, sq ft</text>")
R("No ${RC.sales?'living area':'building footprint'} on file","No ${RC.sales&&!RC.fp?'living area':'building footprint'} on file")
open(F,'w').write(t); print('patched')
t=open(F).read()
a="if(!RC.sales)TC=TC.map(x=>x[0]==='sf'?['sf','Median footprint sq ft',num]:x[0]==='bill_sf'?['bill_sf','Median tax per footprint sq ft',x[2]]:x);"
assert t.count(a)==1
t=t.replace(a,a+"\nif(RC.sales&&RC.fp)TC=TC.filter(([k])=>k!=='age').map(x=>x[0]==='sf'?['sf','Median footprint sq ft',num]:x[0]==='bill_sf'?['bill_sf','Median tax per footprint sq ft',x[2]]:x);")
open(F,'w').write(t); print('patched2')
t=open(F).read()
a="$('mSel').options[0].textContent='All of '+RC.long;"
assert t.count(a)==1
t=t.replace(a,a+"if(RC.oShort)document.querySelector('label[for=fPb]').textContent=RC.oShort;")
open(F,'w').write(t); print('patched3')
