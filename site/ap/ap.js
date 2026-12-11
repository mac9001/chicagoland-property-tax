/* Appeal paperwork generator for the Chicagoland property tax app.
   Runs entirely in the visitor's browser. Nothing typed here is stored or sent anywhere.
   index.html calls AP.mount({...}) after it renders a home page. */
(function(){
const AP={};window.AP=AP;
const DUPROWS=[["SUBJ Parcel Number", "COMP 1 Parcel Number", "COMP 2 Parcel Number", "COMP 3 Parcel Number"], ["SUBJECT PROPERTYStreet Address", "COMPARABLE 1Street Address", "COMPARABLE 2Street Address", "COMPARABLE 3Street Address"], ["SUBJECT PROPERTYNeighborhood as Assigned by assessor", "COMPARABLE 1Neighborhood as Assigned by assessor", "COMPARABLE 2Neighborhood as Assigned by assessor", "COMPARABLE 3Neighborhood as Assigned by assessor"], ["SUBJ Total Land SF", "COMP 1 Total Land SF", "COMP 2 Total Land SF", "COMP 3 Total Land SF"], ["SUBJECT PROPERTYStructure TypeStyle Number of Stories", "COMPARABLE 1Structure TypeStyle Number of Stories", "COMPARABLE 2Structure TypeStyle Number of Stories", "COMPARABLE 3Structure TypeStyle Number of Stories"], ["SUBJECT PROPERTYExterior Construction", "COMPARABLE 1Exterior Construction", "COMPARABLE 2Exterior Construction", "COMPARABLE 3Exterior Construction"], ["SUBJECT PROPERTYAge of Property", "COMPARABLE 1Age of Property", "COMPARABLE 2Age of Property", "COMPARABLE 3Age of Property"], ["SUBJECT PROPERTYNumber of Bathrooms full and half", "COMPARABLE 1Number of Bathrooms full and half", "COMPARABLE 2Number of Bathrooms full and half", "COMPARABLE 3Number of Bathrooms full and half"], ["SUBJ Living Area", "COMP 1 Living Area", "COMP 2 Living Area", "COMP 3 Living Area"], ["SUBJECT PROPERTYBasement area square feet", "COMPARABLE 1Basement area square feet", "COMPARABLE 2Basement area square feet", "COMPARABLE 3Basement area square feet"], ["SUBJECT PROPERTYFinished Basement Area yes or no or percentage of finished area", "COMPARABLE 1Finished Basement Area yes or no or percentage of finished area", "COMPARABLE 2Finished Basement Area yes or no or percentage of finished area", "COMPARABLE 3Finished Basement Area yes or no or percentage of finished area"], ["SUBJECT PROPERTYAir Conditioning", "COMPARABLE 1Air Conditioning", "COMPARABLE 2Air Conditioning", "COMPARABLE 3Air Conditioning"], ["SUBJECT PROPERTYFireplace", "COMPARABLE 1Fireplace", "COMPARABLE 2Fireplace", "COMPARABLE 3Fireplace"], ["SUBJECT PROPERTYGarage square feet Or number of cars", "COMPARABLE 1Garage square feet Or number of cars", "COMPARABLE 2Garage square feet Or number of cars", "COMPARABLE 3Garage square feet Or number of cars"], ["SUBJECT PROPERTYPatio or Decks", "COMPARABLE 1Patio or Decks", "COMPARABLE 2Patio or Decks", "COMPARABLE 3Patio or Decks"], ["SUBJECT PROPERTYOther pool etc", "COMPARABLE 1Other pool etc", "COMPARABLE 2Other pool etc", "COMPARABLE 3Other pool etc"], ["SUBJECT PROPERTYDate of Sale", "COMPARABLE 1Date of Sale", "COMPARABLE 2Date of Sale", "COMPARABLE 3Date of Sale"], ["SUBJ Sale Price", "COMP 1 Sale Price", "COMP 2 Sale Price", "COMP 3 Sale Price"], ["SUBJ_ Sale _Price_ /_ SUBJ_ Living _Area", "COMP_ 1 _Sale _Price _/_ COMP _1_ Living _Area", "COMP_ 2 _Sale _Price _/_COMP_ 2 _Living _Area", "COMP_ 3 _Sale_ Price_ /_ COMP _3_ Living_ Area"], ["SUBJECT PROPERTYMarket Value Per Assessor", "COMPARABLE 1Market Value Per Assessor", "COMPARABLE 2Market Value Per Assessor", "COMPARABLE 3Market Value Per Assessor"], ["SUBJ_ Market _Value _/_SUBJ_ Living_ Area", "COMP_ 1_ Market _Value_ /_ COMP_ 1_ Living_ Area", "COMP_ 2_ Market _Value_/_COMP_ 2_ Living_ Area", "COMP_ 3 _Market_ Value_ /_ COMP_ 3_ Living _Area"], ["SUBJ Land", "COMP 1 Land", "COMP 2 Land", "COMP 3 Land"], ["SUBJ Building Assmt", "COMP 1 Building Assmt", "COMP 2 Building Assmt", "COMP 3 Building Assmt"], ["SUBJ Total", "COMP 1 Total Assmt", "COMP 2 Total Assmt", "COMP 3 Total Assmt"], ["SUBJ_ Building _Assmt _/_ SUBJ_ Living _Area", "COMP _1_Building _Assmt _/_Living_ Area", "COMP_ 2_ Building _Assmt _/_COMP _2 _Living _Area", "COMP_ 3 _Building _Assmt _/_COMP_ 3_ Living _Area"]];
const LAKE_TWP_GRID=new Set(['4','5','7','9','12','13']); // Cuba, Ela, Grant, Libertyville, Shields, Vernon
let X=null,DL=null,dlP=null,libP=null;const detC={};
const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const $=id=>document.getElementById(id);
const med=a=>{a=a.filter(v=>v!=null&&isFinite(v)).sort((x,y)=>x-y);if(!a.length)return null;const m=a.length>>1;return a.length%2?a[m]:(a[m-1]+a[m])/2};
const fmtD=s=>{if(!s)return'';const[y,m,d]=s.split('-').map(Number);return new Date(y,m-1,d).toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'})};
const today=()=>{const t=new Date();return t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0')};
const miles=(a,b)=>{if(a.lat==null||b.lat==null)return null;const R=3958.8,r=Math.PI/180,dl=(b.lat-a.lat)*r,dn=(b.lon-a.lon)*r;const q=Math.sin(dl/2)**2+Math.cos(a.lat*r)*Math.cos(b.lat*r)*Math.sin(dn/2)**2;return 2*R*Math.asin(Math.sqrt(q))};
async function gzJSON(url){const r=await fetch(url);if(!r.ok)throw Error(url);const t=(await r.text()).trim();const b=atob(t),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return JSON.parse(new TextDecoder().decode(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()))}
async function gzBytes(url){const r=await fetch(url);if(!r.ok)throw Error(url);const t=(await r.text()).trim();const b=atob(t),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())}
function details(tw,S){if(!detC[tw])detC[tw]=gzJSON(X.RB+'a/t'+tw+'.txt').then(j=>{const m=new Map();const rows=S.rows,D=j.dict||{};if(rows.length!==j.n)throw Error('detail rows');
  for(let i=0;i<j.n;i++){const r=rows[i],o={land_av:j.land[i]};o.bldg_av=o.land_av!=null&&r.av!=null?r.av-o.land_av:null;
    for(const k of ['ext','bsmt','bfin','air','gar','sty'])if(j[k]){const c=j[k][i];o[k]=c<0?null:D[k][c]}
    for(const k of ['frpl','fb','hb'])if(j[k])o[k]=j[k][i];m.set(r.pin,o)}return m});return detC[tw]}
function deadlines(){if(!DL)DL=fetch('ap/deadlines.json').then(r=>r.json()).catch(()=>null);return DL}
function browserDl(){return{save:async({filename,data})=>{const u=URL.createObjectURL(data),a=document.createElement('a');a.href=u;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),30000)}}}
function downloads(){if(!dlP)dlP=(window.claude&&typeof window.claude.use==='function')?Promise.resolve(window.claude.use('downloads')).catch(()=>null):Promise.resolve(browserDl());return dlP}
function pdfLib(){if(!libP)libP=new Promise((ok,no)=>{if(window.PDFLib)return ok(window.PDFLib);const s=document.createElement('script');s.src='https://unpkg.com/pdf-lib@1.17.1/dist/pdf-lib.min.js';s.onload=()=>ok(window.PDFLib);s.onerror=()=>{libP=null;no(Error('pdf-lib'))};document.head.appendChild(s)});return libP}

/* ---------- county rules ---------- */
function county(){return X.RG==='lake'?'lake':X.RG==='dup'?'dup':X.RG==='will'?'will':'cook'}
const FPR=()=>X.RG==='dup'||X.RG==='will'; // sizes are building footprints, not living area
function twpKey(h){if(X.RG==='chi')return String(h.nbhd).replace(/\.0$/,'').slice(0,2);return String(h.twp)}
function twpName(h){if(county()==='will')return X.T[h.twp]||'';const d=DLd(),c=county(),k=twpKey(h);const r=d&&d[c]&&d[c][k];return r?r.name:(X.T[h.twp]||'')}
let DLv=null;const DLd=()=>DLv&&{cook:DLv.cook,lake:DLv.lake,dup:DLv.dup,will:DLv.will||{}};
function maxComps(){return county()==='dup'?3:county()==='will'?4:county()==='lake'?5:6}
function lienYear(){return X.RC.year} // year of the values shown
function saleFrom(){return (lienYear()-3)+'-01-01'}

/* ---------- comparable selection ---------- */
function prep(o,det){const d=det.get(o.pin)||{};const r=Object.assign({},o,d);r.iasf=r.bldg_av!=null&&r.bldg_sf?r.bldg_av/r.bldg_sf:null;r.tasf=r.av&&r.bldg_sf?r.av/r.bldg_sf:null;if(X.RG==='will')r.iasf=r.tasf;r.ppsf=r.last_sale&&r.bldg_sf?r.last_sale/r.bldg_sf:null;return r}
function sim(h,o){return Math.abs(Math.log((o.bldg_sf||1)/(h.bldg_sf||1)))*2+Math.abs((o.yrblt??1960)-(h.yrblt??1960))/40+Math.abs((o.beds??0)-(h.beds??0))*.15+Math.abs((o.baths??0)-(h.baths??0))*.1+(o.class===h.class?0:.3)+(o.sty&&h.sty&&o.sty!==h.sty?.25:0)+Math.abs(Math.log((o.land_sf||1)/(h.land_sf||1)))*.3+(miles(h,o)??0)*.4}
function analyse(){
  const h=X.hp,pool=X.pool.filter(o=>o.pin!==h.pin);const B={};
  // uniformity: improvement (building) AV per sq ft, the measure the Boards and PTAB use
  if(h.bldg_sf&&h.iasf!=null){
    const near=pool.filter(o=>o.iasf!=null&&o.bldg_sf).map(o=>({o,d:sim(h,o)})).sort((a,b)=>a.d-b.d).slice(0,25).map(x=>x.o);
    const lower=near.filter(o=>o.iasf<h.iasf);
    const cand=lower.concat(near.filter(o=>o.iasf>=h.iasf));const pk=lower.slice(0,maxComps());for(const o of near){if(pk.length>=3)break;if(!pk.includes(o))pk.push(o)}
    B.equity={key:'equity',label:'Uniformity (assessment equity)',cand,pick:pk.map(o=>o.pin),near,
      calc(sel){const m=med(sel.map(o=>o.iasf));if(m==null)return null;if(X.RG==='will'){const req=Math.round(m*h.bldg_sf);return{req,why:`Similar homes nearby are assessed at a median ${usd2(m)} of total assessed value per square foot of building footprint; this home is at ${usd2(h.iasf)}. At the comparables' median its assessed value would be ${X.usd(req)}. (Will County does not publish land and building values separately for most homes, so this compares total value; get the land and building split from the Supervisor of Assessments property record before you file.)`,nearMed:med(near.map(o=>o.iasf))}}const req=Math.round((h.land_av||0)+m*h.bldg_sf);return{req,why:`Similar homes nearby are assessed at a median ${usd2(m)} of building value per square foot; this home is at ${usd2(h.iasf)}. At the comparables' median its assessed value would be ${X.usd(req)} (land ${X.usd(h.land_av)} plus building ${X.usd(m*h.bldg_sf)}).`,nearMed:med(near.map(o=>o.iasf))}}};
  }
  // comparable sales
  if(X.RC.sales&&h.bldg_sf&&!h.is_condo){
    const sold=pool.filter(o=>o.ppsf&&o.last_sale_date>=saleFrom()&&o.last_sale>=30000).map(o=>({o,d:sim(h,o)+(lienYear()-+o.last_sale_date.slice(0,4))*.08})).sort((a,b)=>a.d-b.d).slice(0,20).map(x=>x.o);
    if(sold.length>=3)B.sales={key:'sales',label:'Comparable sales (market value)',cand:sold,pick:sold.slice(0,Math.min(5,maxComps())).map(o=>o.pin),
      calc(sel){const m=med(sel.map(o=>o.ppsf));if(m==null)return null;const mv=m*h.bldg_sf,req=Math.round(mv/X.LV);return{req,mv,why:`${sel.length} similar homes nearby sold for a median ${usd2(m)} per square foot of ${FPR()?'building footprint':'living area'}${sel.length?' ('+sel.map(o=>o.last_sale_date.slice(0,4)).sort().filter((v,i,a)=>i===0||i===a.length-1).join('–')+')':''}. At that price this home would be worth about ${X.usd(mv)}, against the Assessor's ${X.usd(h.av*X.LV)}, so its assessed value would be ${X.usd(req)}.`}}};
  }
  // recent purchase of the home itself
  if(h.last_sale&&h.last_sale_date&&h.last_sale_date>=(lienYear()-2)+'-01-01'&&h.last_sale>=30000){
    B.sale={key:'sale',label:'Recent purchase of this home',cand:[],pick:[],calc(){const req=Math.round(h.last_sale/X.LV);return{req,mv:h.last_sale,why:`This home sold for ${X.usd(h.last_sale)} on ${fmtD(h.last_sale_date)}. If that was an arm's-length sale (unrelated buyer and seller, listed on the open market), it is the strongest evidence of value; it implies an assessed value of ${X.usd(req)}. You will need the closing statement or the PTAX-203 transfer declaration.`}}};
  }
  return B;
}
const usd2=v=>v==null?'–':'$'+(+v).toFixed(2);

/* ---------- state ---------- */
let ST=null;
function initState(B){
  let best=null;for(const k of ['sale','sales','equity']){const b=B[k];if(!b)continue;const sel=b.pick.map(p=>X.byPin.get(p));if(k!=='sale'&&sel.length<3)continue;const r=b.calc(sel);if(r&&r.req<X.hp.av&&(!best||r.req<best.r.req))best={k,r}}
  const basis=best?best.k:(B.equity?'equity':B.sales?'sales':B.sale?'sale':null);
  ST={B,basis,sel:{},reqEdit:null,me:{}};for(const k in B)ST.sel[k]=new Set(B[k].pick);
}
function chosen(){const b=ST.B[ST.basis];if(!b)return[];return b.cand.filter(o=>ST.sel[ST.basis].has(o.pin))}
function result(){const b=ST.B[ST.basis];if(!b)return null;const sel=chosen();if(ST.basis!=='sale'&&sel.length<1)return null;return b.calc(sel)}
function reqAV(){const r=result();return ST.reqEdit!=null?ST.reqEdit:r?Math.min(r.req,X.hp.av):X.hp.av}

/* ---------- mount ---------- */
AP.mount=function(c){
  X=c;const slot=$('apSlot');if(!slot)return;
  slot.innerHTML=`<div class="apbar"><button class="apgo" id="apGo">Prepare my appeal paperwork</button><span class="small mut" id="apWin">Checking filing dates…</span></div>`;let pn=$('apPanel');if(pn)pn.remove();pn=document.createElement('div');pn.id='apPanel';pn.hidden=true;$('res').appendChild(pn);
  $('apGo').onclick=()=>open();
  deadlines().then(d=>{DLv=d;const w=$('apWin');if(!w||X.h.pin!==c.h.pin)return;w.innerHTML=winLine(c.h)});
  downloads(); // resolve early; never blocks
};
function winLine(h){const v=venues(h);const open=v.find(x=>x.state==='open');if(open)return `<b class="apopen">${E(open.name)} is taking appeals for ${E(twpName(h))} until ${fmtD(open.close)}.</b>`;const soon=v.find(x=>x.state==='soon');if(soon)return `${E(soon.name)}: ${E(soon.when)}`;return `The ${DLv?DLv.season:''} filing windows for ${E(twpName(h))} have closed. Next chance: the ${DLv?DLv.next:''} season.`}
function state(o,c){const t=today();if(!c)return'tba';if(o&&t<o)return'soon';if(t<=c)return'open';return'closed'}
function venues(h){
  const d=DLd(),k=twpKey(h),out=[];if(!d)return out;
  if(county()==='cook'){const r=d.cook[k]||{};
    if(r.ccao){out.push({id:'ccao',name:'Cook County Assessor',open:r.ccao[0],close:r.ccao[1],state:state(r.ccao[0],r.ccao[1]),url:'https://www.cookcountyassessoril.gov/online-appeals'})}
    const b=r.bor;out.push({id:'bor',name:'Cook County Board of Review',open:b&&b[0],close:b&&b[1],state:b?state(b[0],b[1]):'tba',when:b?'':'Opens after the Assessor certifies the township (pre-filing is open now at the Board of Review portal).',url:'https://appeals.cookcountyboardofreview.com/'});
  }else if(county()==='lake'){const r=d.lake[k]||{};out.push({id:'lbor',name:'Lake County Board of Review',open:r.pub,close:r.bor&&r.bor[1],state:state(r.pub,r.bor&&r.bor[1]),url:'https://lakecountyilpaefile.tylertech.com/lake_il_sf'})}
  else if(county()==='will'){const r=d.will.all||{};out.push({id:'wbor',name:'Will County Board of Review',open:r.pub,close:r.bor&&r.bor[1],state:state(r.pub,r.bor&&r.bor[1]),when:'Opens when the township’s new values are published; 30 days to file.',url:'https://borcomplaints.willcountysoa.com/'})}
  else{const r=d.dup[k]||{};out.push({id:'dbor',name:'DuPage County Board of Review',open:r.pub,close:r.bor&&r.bor[1],state:state(r.pub,r.bor&&r.bor[1]),url:'https://dupageilsmartfile.tylerhost.net/DupageIL_SF/Pub/AvailableFilings'})}
  out.push({id:'ptab',name:'Illinois Property Tax Appeal Board',state:'after',when:'Within 30 days of the Board of Review’s written decision.',url:'https://ptab.illinois.gov/filing.html'});
  return out;
}

/* ---------- open panel ---------- */
async function open(){
  const P=$('apPanel');P.hidden=false;P.innerHTML='<p class="mut">Loading assessment details for this area…</p>';$('apGo').hidden=true;
  let det;try{[det,DLv]=await Promise.all([details(X.h.twp,X.S),deadlines()])}catch(e){P.innerHTML='<p class="mut">The assessment details did not load. Try again.</p>';$('apGo').hidden=false;return}
  X.pool=X.g.map(o=>prep(o,det));X.byPin=new Map(X.pool.map(o=>[o.pin,o]));X.hp=X.byPin.get(X.h.pin)||prep(X.h,det);
  initState(analyse());render();P.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
}
function render(){
  const P=$('apPanel'),h=X.hp,c=county(),B=ST.B,r=result(),req=reqAV();
  const v=venues(h);const kinds=Object.values(B);
  const lakeTwp=c==='lake'&&LAKE_TWP_GRID.has(String(h.twp));
  P.innerHTML=`
  <h2 id="apTop">Appeal paperwork for ${E(h.addr||X.dpin(h.pin))}</h2>
  <p class="small mut">Built from public assessment records in your browser. Nothing you type here is saved or sent anywhere. This is a starting point, not legal advice: check every figure against the official record before you file.</p>
  <div class="apcards">${v.map(x=>`<div class="apcard ${x.state}"><b>${E(x.name)}</b><span>${x.state==='open'?'Open now, until '+fmtD(x.close):x.state==='soon'?'Opens '+fmtD(x.open)+(x.close?', closes '+fmtD(x.close):''):x.state==='closed'?(DLv.season+' window closed '+fmtD(x.close)):E(x.when||'Dates not set yet')}</span><a href="${x.url}" target="_blank" rel="noopener">Filing site</a></div>`).join('')}</div>
  ${v.some(x=>x.state==='closed')?`<p class="small mut">${E(DLv.note2027)} Dates checked ${fmtD(DLv.checked)}.</p>`:''}
  <h3>1. Basis for the appeal</h3>
  ${kinds.length?`<div class="apbasis">${kinds.map(b=>{const sel=b.key==='sale'?[]:b.cand.filter(o=>ST.sel[b.key].has(o.pin));const rr=(b.key==='sale'||sel.length)?b.calc(sel):null;return `<label class="apb${ST.basis===b.key?' on':''}"><input type="radio" name="apbasis" value="${b.key}"${ST.basis===b.key?' checked':''}><span><b>${E(b.label)}</b><br><span class="small">${rr?'Points to an assessed value of '+X.usd(rr.req)+(rr.req<h.av?' ('+Math.round((1-rr.req/h.av)*100)+'% lower)':' (no reduction)'):'Not enough comparables'}</span></span></label>`}).join('')}</div>
  <p>${r?E(r.why):''}</p>`:`<p>There is not enough data here to build a comparable grid automatically${h.is_condo?' (condominium units are compared building by building, and the Assessor has no unit sizes)':''}. You can still file using the steps below; the Board of Review will pull its own comparables.</p>`}
  ${B.equity&&ST.basis==='equity'&&B.equity.calc(B.equity.near)?`<p class="small mut">For balance: the median of the 25 most similar homes, higher and lower, is ${usd2(med(B.equity.near.map(o=>o.iasf)))} per sq ft. Boards weigh how similar the comparables are, so pick the closest matches, not just the lowest.</p>`:''}
  ${ST.basis&&ST.basis!=='sale'?compTable():''}
  <h3>2. Value to ask for</h3>
  <div class="apreq"><label>Requested assessed value <input id="apReq" inputmode="numeric" value="${Math.round(req)}"></label>
   <div><span class="small mut">Now</span><b>${X.usd(h.av)}</b></div><div><span class="small mut">Market value equivalent (× ${X.LV})</span><b>${X.usd(req*X.LV)}</b></div><div><span class="small mut">Rough yearly saving</span><b>${h.billg&&h.av?X.usd(Math.max(0,h.billg*(1-req/h.av))):'–'}</b></div></div>
  ${c==='lake'&&h.av-req>=100000?'<p class="small">A reduction of $100,000 or more in assessed value means the Board must notify the taxing districts and hold a hearing.</p>':''}
  <h3>3. Your details (optional)</h3>
  <p class="small mut">Used only to fill the forms on this page. Leave blank to write them in by hand.</p>
  <div class="apme">${[['nm','Owner name'],['ad','Mailing address'],['ct','City, state, ZIP'],['ph','Phone'],['em','Email']].map(([k,l])=>`<label>${l}<input data-me="${k}" value="${E(ST.me[k]||'')}" autocomplete="off"></label>`).join('')}
   <label>Owner-occupied?<select data-me="oo"><option value="">–</option><option value="y"${ST.me.oo==='y'?' selected':''}>Yes</option><option value="n"${ST.me.oo==='n'?' selected':''}>No</option></select></label></div>
  <h3>4. Filing steps, with your answers</h3>
  ${steps(v,req,lakeTwp)}
  <h3>5. Evidence and forms</h3>
  <div class="apout">
   <div><b>Evidence sheet</b><p class="small">Subject and comparables side by side, with the reasoning. Upload it with your appeal${c==='lake'?' (Smartfile publishes uploads, so it carries no personal details)':''}.</p><button class="apbtn" data-dl="ev">Download evidence PDF</button><button class="apbtn ghost" data-cp="ev">Copy as text</button></div>
   ${c==='will'?`<div><b>Will County Residential Assessment Complaint</b><p class="small">The Board of Review's own fillable form (6 pages), with your claim, this home and up to 4 comparables filled in. Add the land and improvement split from your assessment notice, then sign page 3.</p><button class="apbtn" data-dl="will">Download filled complaint</button><a class="small" href="https://www.willcountysoa.com/BoardOfReview" target="_blank" rel="noopener">Blank form</a></div>`:''}
   ${c==='dup'?`<div><b>DuPage Residential Comparison Grid</b><p class="small">The county's own fillable form, with this home and 3 comparables filled in. Living area, basement and garage are not in DuPage's public data: add them from the township assessor's property record.</p><button class="apbtn" data-dl="dup">Download filled grid</button><a class="small" href="https://www.dupagecounty.gov/government/departments/supervisor_of_assessments/forms_and_documents.php" target="_blank" rel="noopener">Blank form</a></div>`:''}
   <div><b>PTAB Residential Appeal (PTAB-1A)</b><p class="small">Only after the Board of Review mails its written decision, within 30 days. Sections II, III and the comparables grid are filled in. Line 2c-1 must show the Board of Review’s final value: check it against the decision, add the decision date and sign.</p><button class="apbtn" data-dl="ptab">Download filled PTAB-1A</button><a class="small" href="https://ptab.illinois.gov/PDF/PTAB1A.pdf" target="_blank" rel="noopener">Blank form</a></div>
  </div>
  <p class="small mut" id="apMsg" role="status"></p>
  <pre id="apTxt" hidden></pre>`;
  P.querySelectorAll('input[name=apbasis]').forEach(i=>i.onchange=()=>{ST.basis=i.value;ST.reqEdit=null;render()});
  P.querySelectorAll('input[data-pin]').forEach(i=>i.onchange=()=>{const s=ST.sel[ST.basis];if(i.checked){if(s.size>=Math.max(maxComps(),9)){i.checked=false;return}s.add(i.dataset.pin)}else s.delete(i.dataset.pin);ST.reqEdit=null;render()});
  $('apReq').onchange=e=>{const v=+String(e.target.value).replace(/[^0-9.]/g,'');ST.reqEdit=v>0?v:null;render()};
  P.querySelectorAll('[data-me]').forEach(i=>i.oninput=()=>{ST.me[i.dataset.me]=i.value});
  P.querySelectorAll('select[data-me]').forEach(i=>i.onchange=()=>{ST.me[i.dataset.me]=i.value});
  P.querySelectorAll('[data-cp]').forEach(b=>b.onclick=()=>copy(b.dataset.cp==='ev'?evText():b.dataset.cp,b));
  P.querySelectorAll('[data-copy]').forEach(b=>b.onclick=()=>copy(b.dataset.copy,b));
  P.querySelectorAll('[data-dl]').forEach(b=>b.onclick=()=>save(b.dataset.dl,b));
  downloads().then(d=>{if(!d)P.querySelectorAll('[data-dl]').forEach(b=>{b.disabled=true;b.title='Downloading files is not available in this view'});const m=$('apMsg');if(!d&&m&&!m.textContent)m.textContent='Downloading files is not available in this view of the app. Use “Copy as text”, or the blank official forms with the values shown above.'});
}
function compTable(){
  const b=ST.B[ST.basis],h=X.hp,s=ST.sel[ST.basis],eq=ST.basis==='equity';
  const rows=[h,...b.cand.slice(0,15)];
  return `<h3 class="small mut" style="margin:14px 0 4px">Comparables: ${s.size} chosen (${county()==='dup'?'the DuPage grid holds 3':county()==='will'?'the Will complaint form has room for 4':county()==='lake'?'Lake’s grid takes 3 to 5':'the Assessor takes up to 6'}). Tick or untick to change.</h3>
  <div class="scroll"><table class="stack aptab"><thead><tr><th></th><th>Address</th><th class="n">Distance</th><th class="n">${FPR()?'Footprint sq ft':'Sq ft'}</th><th class="n">Built</th><th>Style</th><th class="n">${eq?(X.RG==='will'?'Total AV':'Building AV'):'Sale'}</th><th class="n">${eq?(X.RG==='will'?'AV / sq ft':'Bldg AV / sq ft'):'$ / sq ft'}</th></tr></thead><tbody>
  ${rows.map(o=>{const me=o===h,mi=me?null:miles(h,o);return `<tr class="${me?'me':''}"><td>${me?'':`<input type="checkbox" data-pin="${E(o.pin)}" aria-label="Use ${E(o.addr)}"${s.has(o.pin)?' checked':''}>`}</td><td>${E(o.addr||X.dpin(o.pin))}${me?' (this home)':''}<div class="small mut">${X.dpin(o.pin)}</div></td><td class="n">${mi==null?'–':mi.toFixed(2)+' mi'}</td><td class="n">${X.num(o.bldg_sf)}</td><td class="n">${o.yrblt??'–'}</td><td>${E(o.sty||o.type_resd||'')}</td><td class="n">${eq?X.usd(X.RG==='will'?o.av:o.bldg_av):o.last_sale?X.usd(o.last_sale)+' '+E((o.last_sale_date||'').slice(0,7)):'–'}</td><td class="n">${eq?usd2(o.iasf):usd2(o.ppsf)}</td></tr>`}).join('')}</tbody></table></div>`;
}
function cp(v){return `<button class="apcp" data-copy="${E(v)}" aria-label="Copy ${E(v)}">Copy</button>`}
function kv(l,v,note){return `<tr><td>${l}</td><td><b>${E(v)}</b>${note?` <span class="small mut">${note}</span>`:''}</td><td>${v?cp(v):''}</td></tr>`}
function steps(v,req,lakeTwp){
  const h=X.hp,c=county(),sel=chosen(),pins=sel.map(o=>o.pin);const r=result()||{};
  const yr=h.last_sale_date?+h.last_sale_date.slice(0,4):null;const py=yr&&yr>=new Date().getFullYear()-4?String(yr):'Older';
  const basisTxt={equity:'Lack of uniformity (assessment equity)',sales:'Overvaluation: comparable sales',sale:'Recent purchase'}[ST.basis]||'Overvaluation';
  const blk=(title,url,rows,extra='')=>`<details class="apstep" open><summary><b>${title}</b> <a href="${url}" target="_blank" rel="noopener">Open filing site</a></summary><table class="apkv"><tbody>${rows.join('')}</tbody></table>${extra}</details>`;
  const out=[];
  if(c==='cook'){
    out.push(blk('Cook County Assessor (first stage)','https://www.cookcountyassessoril.gov/online-appeals',[kv('Filing type',pins.length?'Residential with Comparable Grid':'Residential'),kv('PIN',X.dpin(h.pin)),kv('Reason',basisTxt),...pins.slice(0,6).map((p,i)=>kv('Comparable PIN '+(i+1),X.dpin(p))),kv('Your opinion of market value',X.usd(req*X.LV))],`<p class="small mut">Upload the evidence sheet as an attachment. The Assessor's analysts also pull their own comparables.</p>`));
    out.push(blk('Cook County Board of Review (second stage)','https://appeals.cookcountyboardofreview.com/',[kv('Type of appeal','Property Over-Assessed'),kv('PIN',X.dpin(h.pin)),kv('Board of Review attorney?','No'),kv('Appellant type','Owner'),kv('Formal hearing?','No','(usually only for damage or vacancy)'),kv('Year purchased',py),...pins.slice(0,5).map((p,i)=>kv('Comparable '+(i+1),X.dpin(p)))],`<p class="small mut">Upload the evidence sheet after you submit. You can file at the Board of Review even if you did not appeal to the Assessor.</p>`));
  }else if(c==='lake'){
    out.push(blk('Lake County Board of Review (Smartfile)','https://lakecountyilpaefile.tylertech.com/lake_il_sf',[kv('Filing','Residential assessment appeal'),kv('PIN',X.dpin(h.pin)),kv('Requested total assessed value',String(Math.round(req)),'(required)'),kv('Basis',basisTxt),...(lakeTwp?[]:pins.slice(0,5).map((p,i)=>kv('Comparable for the county grid '+(i+1),X.dpin(p)))),kv('Hearing option','Decided on the evidence (option 1)','or choose a hearing')],
      `<p class="small mut">${lakeTwp?`${E(twpName(h))} township uses its own comparable grid: build it on the township assessor’s website with the PINs from the table above, then upload it in Smartfile.`:'In Smartfile, add each comparable PIN to the Lake County Comparable Property Grid; it fills in the county’s own data.'} ${ST.basis==='sale'?'Upload the closing statement or PTAX-203 for the purchase.':''} Uploads are published on the county’s public access site, so remove personal details first.</p>`));
  }else if(c==='will'){
    out.push(blk('Will County Board of Review (online complaint)','https://borcomplaints.willcountysoa.com/',[kv('Complaint type','Residential assessment complaint'),kv('PIN',X.dpin(h.pin)),kv('Township',twpName(h)),kv('Basis',{equity:'Assessment Equity',sales:'Comparable Sales',sale:'Recent Sale'}[ST.basis]||'Assessment Equity'),kv('Your claim: total assessed value',String(Math.round(req))),...pins.slice(0,4).map((p,i)=>kv('Comparable '+(i+1),X.dpin(p)))],
      `<p class="small mut">Upload the filled Residential Assessment Complaint form below with the evidence sheet${ST.basis==='sale'?', plus the closing statement and PTAX-203 for the purchase':''}. Lines 1 and 2 of the form need the assessor's land and improvement split: copy it from your assessment notice or the property record at willcountysoa.com. Sign page 3 before uploading.</p>`));
  }else{
    out.push(blk('DuPage County Board of Review (Smartfile)','https://dupageilsmartfile.tylerhost.net/DupageIL_SF/Pub/AvailableFilings',[kv('Filing','Residential Property Appeal'),kv('PIN (no dashes)',h.pin),kv('Property type',h.is_condo?'Condo/Townhome':'Single Family'),kv('Land size (sq ft)',h.land_sf?String(Math.round(h.land_sf)):''),kv('Total living area','', '(above-ground sq ft from your property record; not in the public data)'),kv("Owner's opinion of fair market value",String(Math.round(req*X.LV))),kv('Opinion of assessed value',String(Math.round(req))),kv('Appeal filed by','OWNER'),kv('Basis','Assessment Equity')],
      `<p class="small mut">Upload the filled Residential Comparison Grid in the “Residential Comparison Grid” slot, and the evidence sheet under “Other Documents”.</p>`));
  }
  return out.join('');
}

/* ---------- evidence ---------- */
function evRows(){
  const h=X.hp,sel=chosen(),eq=ST.basis==='equity',L=[h,...sel];
  const R=[['PIN',o=>X.dpin(o.pin)],['Address',o=>o.addr||''],['Distance',o=>o===h?'subject':(miles(h,o)??0).toFixed(2)+' mi'],['Neighborhood',o=>String(o.nbhd??'').replace(/\.0$/,'')],['Class',o=>o.class??''],['Style',o=>o.sty||o.type_resd||''],['Exterior',o=>o.ext||''],['Year built',o=>o.yrblt??''],['Living area sq ft'+(FPR()?' (footprint)':''),o=>o.bldg_sf?X.num(o.bldg_sf):''],['Land sq ft',o=>o.land_sf?X.num(o.land_sf):''],['Baths',o=>o.fb!=null?o.fb+(o.hb?' full, '+o.hb+' half':' full'):(o.baths??'')],['Basement',o=>[o.bsmt,o.bfin].filter(Boolean).join(', ')],['Air conditioning',o=>o.air||''],['Fireplaces',o=>o.frpl??''],['Garage',o=>o.gar||''],['Last sale',o=>o.last_sale?X.usd(o.last_sale)+' ('+o.last_sale_date.slice(0,7)+')':''],['Sale $ / sq ft',o=>o.ppsf&&o.last_sale_date>=saleFrom()?usd2(o.ppsf):''],['Land AV',o=>X.usd(o.land_av)],['Building AV',o=>X.usd(o.bldg_av)],['Total AV',o=>X.usd(o.av)],[X.RG==='will'?'Total AV / footprint sq ft':'Building AV / sq ft',o=>usd2(o.iasf)]];
  return{L,R:R.filter(([,f])=>L.some(o=>{const v=f(o);return v!==''&&v!=='–'&&v!=null}))};
}
function evText(){
  const h=X.hp,r=result()||{},req=reqAV(),{L,R}=evRows();
  let t=`Assessment appeal evidence: ${h.addr||''}, ${h.city||''}\nPIN ${X.dpin(h.pin)} · ${X.RC.name} · ${twpName(h)} township · ${X.RC.year} assessment\n\nCurrent assessed value: ${X.usd(h.av)} (market value ${X.usd(h.av*X.LV)})\nRequested assessed value: ${X.usd(req)} (market value ${X.usd(req*X.LV)})\nBasis: ${(ST.B[ST.basis]||{}).label||'–'}\n\n${r.why||''}\n\n`;
  for(const[l,f]of R)t+=l.padEnd(24)+L.map(o=>String(f(o)??'').slice(0,22).padEnd(24)).join('')+'\n';
  t+=`\nSources: ${X.RG==='lake'?'Lake County Chief County Assessment Office data extract':X.RG==='will'?'Will County GIS parcels and building footprints, Supervisor of Assessments sales and Board of Review decisions':X.RG==='dup'?'DuPage County GIS assessment parcels':'Cook County Assessor open data (assessed values, residential characteristics, sales)'}. Prepared ${fmtD(today())}.`;
  return t;
}
async function evPDF(){
  const PL=await pdfLib();const doc=await PL.PDFDocument.create();const f=await doc.embedFont(PL.StandardFonts.Helvetica),fb=await doc.embedFont(PL.StandardFonts.HelveticaBold);
  const h=X.hp,r=result()||{},req=reqAV(),{L,R}=evRows();
  const W=792,Hh=612;let pg=doc.addPage([W,Hh]);let y=Hh-40;const ink=PL.rgb(.07,.07,.07),grey=PL.rgb(.4,.42,.45);
  const T=(s,x,yy,sz=9,fn=f,c=ink)=>pg.drawText(String(s??'').replace(/[^\x20-\x7E–’]/g,'').replace(/–/g,'-').replace(/’/g,"'"),{x,y:yy,size:sz,font:fn,color:c});
  const wrap=(s,max,sz,fn=f)=>{const out=[];let line='';for(const w of String(s).replace(/–/g,'-').replace(/’/g,"'").split(' ')){const t=line?line+' '+w:w;if(fn.widthOfTextAtSize(t,sz)>max){out.push(line);line=w}else line=t}if(line)out.push(line);return out};
  const fit=(s,max,sz)=>{s=String(s??'').replace(/–/g,'-').replace(/’/g,"'");while(s&&f.widthOfTextAtSize(s,sz)>max)s=s.slice(0,-1);return s};
  T('Assessment appeal evidence',40,y,16,fb);y-=18;
  T(`${h.addr||''}, ${h.city||''}  ·  PIN ${X.dpin(h.pin)}  ·  ${X.RC.name}, ${twpName(h)} township  ·  ${X.RC.year} assessment`,40,y,10);y-=22;
  T('Current assessed value',40,y,9,f,grey);T('Requested assessed value',220,y,9,f,grey);T('Basis',400,y,9,f,grey);y-=14;
  T(X.usd(h.av)+'  (market '+X.usd(h.av*X.LV)+')',40,y,11,fb);T(X.usd(req)+'  (market '+X.usd(req*X.LV)+')',220,y,11,fb);T((ST.B[ST.basis]||{}).label||'',400,y,11,fb);y-=18;
  for(const ln of wrap(r.why||'',W-80,9.5)){T(ln,40,y,9.5);y-=12}y-=8;
  const cols=Math.min(L.length,8),lw=118,cw=(W-80-lw)/cols;
  T('',40,y);pg.drawRectangle({x:40,y:y-4,width:W-80,height:14,color:PL.rgb(.93,.94,.95)});
  T('',0,0);L.slice(0,cols).forEach((o,i)=>T(i?'Comparable '+i:'Subject',40+lw+i*cw+3,y,8.5,fb));y-=14;
  for(const[l,fn]of R){if(y<60){pg=doc.addPage([W,Hh]);y=Hh-40}T(fit(l,lw-6,8),40,y,8,f,grey);L.slice(0,cols).forEach((o,i)=>T(fit(fn(o),cw-6,8),40+lw+i*cw+3,y,8,i?f:fb));pg.drawLine({start:{x:40,y:y-3},end:{x:W-40,y:y-3},thickness:.4,color:PL.rgb(.85,.86,.88)});y-=12.5}
  y-=10;const src=`Sources: ${X.RG==='lake'?'Lake County Chief County Assessment Office data extract (assessed values, characteristics, sales).':X.RG==='will'?'Will County GIS tax parcels (2025 values) and building footprints; Will County Supervisor of Assessments sales. Square footage is building footprint, not living area. Where the Treasurer record was not available, the assessed value before exemptions assumes an $8,000 homestead exemption.':X.RG==='dup'?'DuPage County GIS assessment parcels (values, land) and building footprints. Living area is building footprint, not living area.':'Cook County Assessor open data: assessed values, residential characteristics, parcel sales.'} Distances are straight-line between parcel centroids. Prepared ${fmtD(today())}.`;
  for(const ln of wrap(src,W-80,7.5)){if(y<30){pg=doc.addPage([W,Hh]);y=Hh-40}T(ln,40,y,7.5,f,grey);y-=10}
  return doc.save();
}
function pv(v){return v==null||v===''||v==='–'?'':String(v)}
async function fillDup(){
  const PL=await pdfLib();const doc=await PL.PDFDocument.load(await gzBytes('ap/dupgrid.txt'));const form=doc.getForm();
  const h=X.hp,sel=chosen().slice(0,3),L=[h,...sel];
  const val=[o=>o.pin,o=>o.addr,o=>'',o=>o.land_sf?Math.round(o.land_sf):'',o=>o.sty||'',o=>o.ext||'',o=>o.yrblt?(lienYear()-o.yrblt)+' (built '+o.yrblt+')':'',o=>'',o=>'',o=>'',o=>'',o=>'',o=>'',o=>'',o=>'',o=>'',o=>'',o=>'',o=>'',o=>X.usd(o.av*X.LV),o=>'',o=>X.usd(o.land_av),o=>X.usd(o.bldg_av),o=>X.usd(o.av),o=>''];
  DUPROWS.forEach((names,ri)=>names.forEach((n,ci)=>{const o=L[ci];if(!o)return;const v=pv(val[ri]&&val[ri](o));if(!v)return;try{form.getTextField(n).setText(v)}catch(e){}}));
  return doc.save();
}
async function fillWill(){
  const PL=await pdfLib();const doc=await PL.PDFDocument.load(await gzBytes('ap/willform.txt'));const form=doc.getForm();
  const h=X.hp,me=ST.me,req=reqAV(),sel=chosen().slice(0,4),eq=ST.basis==='equity';
  const set=(n,v,sz)=>{v=pv(v);if(!v)return;try{const t=form.getTextField(n);t.acroField.setDefaultAppearance('/Helv '+(sz||9)+' Tf 0 g');t.setText(v)}catch(e){}};const chk=n=>{try{form.getCheckBox(n).check()}catch(e){}};
  set('Complainant',me.nm);set('Street',me.ad);const m=(me.ct||'').match(/^(.*?),\s*([A-Za-z]{2})\s*(\d{5})?/);if(m){set('City',m[1]+', '+m[2]);set('Zip Code',m[3])}else set('City',me.ct);set('Telephone',me.ph);set('Email Address',me.em);
  set('Petition is hereby made for a complaint on the assessment of the',twpName(h));
  set('Permanent Index Number PIN',X.dpin(h.pin));set('Township',twpName(h));set('Address of Property',[h.addr,h.city].filter(Boolean).join(', '));
  if(h.land_av!=null){set('LAND',X.num(h.land_av));set('IMPR',X.num(h.av-h.land_av))}set('TOTAL',X.num(h.av));
  if(h.land_av!=null){const rl=Math.min(h.land_av,req);set('LAND_2',X.num(rl));set('IMPR_2',X.num(req-rl))}set('TOTAL_2',X.num(req));
  chk({sale:'Check Box1',sales:'Check Box2',equity:'Check Box3'}[ST.basis]||'');
  if(ST.basis==='sale'&&h.last_sale){set('Full consideration Sale Price',X.num(h.last_sale));set('Date of Sale',h.last_sale_date)}
  const L=[['Subject your house',h],...sel.map((o,i)=>['Comp '+(i+1),o])];
  for(const[p,o]of L){const g=(k,v)=>set(p+k,v,6.5);g('Property Index Number PIN',X.dpin(o.pin));g('Address',o.addr);g('Neighborhood Code',String(o.nbhd??'').replace(/\.0$/,''));g('Proximity to subject',o===h?'':(miles(h,o)??0).toFixed(2)+' mi');g('Total Land Sq Ft',o.land_sf?X.num(o.land_sf):'');g('DesignNumber of storiesClass',o.type_resd||o.class||'');g('Number of Dwelling Units in Building','1');
    if(!eq&&o.last_sale){g('Date of sale',o.last_sale_date);g('Sale price',X.usd(o.last_sale))}
    if(eq){if(o.land_av!=null){g('Land assessment',X.usd(o.land_av));g('Improvement assessment',X.usd(o.bldg_av))}g('Total assessment',X.usd(o.av))}}
  return doc.save();
}
async function fillPtab(){
  const PL=await pdfLib();const doc=await PL.PDFDocument.load(await gzBytes('ap/ptab1a.txt'));const form=doc.getForm();
  const h=X.hp,me=ST.me,req=reqAV(),sel=chosen().slice(0,9),eq=ST.basis==='equity';
  const set=(n,v)=>{v=pv(v);if(!v)return;try{form.getTextField(n).setText(v)}catch(e){}};const chk=n=>{try{form.getCheckBox(n).check()}catch(e){}};
  const nm=(me.nm||'').trim().split(/\s+/);set('Last Name',nm.length>1?nm.slice(-1)[0]:nm[0]);set('First Name',nm.length>1?nm.slice(0,-1).join(' '):'');
  set('Address Line 1',me.ad);const m=(me.ct||'').match(/^(.*?),\s*([A-Za-z]{2})\s*(\d{5})?/);if(m){set('City',m[1]);set('State',m[2]);set('ZIP',m[3])}else set('City',me.ct);
  set('Telephone',me.ph);set('Email Address',me.em);set('AssessmentYear',String(lienYear()+(X.RG==='sub'||X.RG==='chi'?0:0)));
  set('County',X.RG==='lake'?'Lake':X.RG==='dup'?'DuPage':X.RG==='will'?'Will':'Cook');if(me.oo==='y')chk('OwnerOccupiedYes');if(me.oo==='n')chk('OwnerOccupiedNo');
  set('2a Property ID No PIN',X.dpin(h.pin));set('Township',twpName(h));set('Address of property',[h.addr,h.city].filter(Boolean).join(', '));
  set('Land',X.num(h.land_av));set('ImprBuilding',X.num(h.bldg_av));set('Total',X.num(h.av));
  const rl=h.land_av!=null?Math.min(h.land_av,req):null;set('Land_2',rl!=null?X.num(rl):'');set('ImprBuilding_2',rl!=null?X.num(req-rl):'');set('Total_2',X.num(req));
  chk({equity:'Assessment equity  complete Section V',sales:'Comparable sales  complete Section V',sale:'Recent sale  complete Section IV'}[ST.basis]||'');
  set('2e Date','');
  // Section III
  set('Lot size sq ft or acres',h.land_sf?X.num(h.land_sf)+' sq ft':'');set('Age of houseYr constructed',h.yrblt?String(h.yrblt):'');set('House square footage',h.bldg_sf&&!FPR()?X.num(h.bldg_sf):'');
  const ext=(h.ext||'').toLowerCase();if(/masonry|brick/.test(ext)&&!/frame/.test(ext))chk('masonry');else if(/frame/.test(ext)&&!/masonry|brick/.test(ext))chk('frame');else if(ext){chk('undefined');set('other',h.ext)}
  const st=(h.sty||h.type_resd||'').toLowerCase();if(/1\.5|one and/.test(st))chk('one and onehalf');else if(/\b1 story|ranch|1 sty|one story/.test(st))chk('single');else if(/\b2 story|two/.test(st))chk('two');else if(st){chk('undefined_2');set('other_2',h.sty||h.type_resd)}
  const bs=(h.bsmt||'').toLowerCase();if(/slab/.test(bs))chk('slab');else if(/crawl/.test(bs))chk('crawlspace');else if(/full/.test(bs))chk('full basement');else if(/partial/.test(bs))chk('partial basement');
  const gc=(h.gar||'').match(/(\d)\s*car/);if(gc){chk({1:'onecar',2:'twocar',3:'threecar'}[gc[1]]||'');}else if(/^0 cars|none/i.test(h.gar||''))chk('none');if(/sq ft/.test(h.gar||''))set('Size',String(parseInt(h.gar)));
  set('No of Bathrooms',h.fb!=null?String(h.fb+(h.hb?h.hb*0.5:0)):h.baths!=null?String(h.baths):'');set('No of Fireplaces',h.frpl!=null?String(h.frpl):'');
  if(h.last_sale){set('What was the date and price of the most recent sale of the property Date',h.last_sale_date);set('Price',X.usd(h.last_sale))}
  if(ST.basis==='sale'&&h.last_sale){set('Full consideration sale price',X.num(h.last_sale));set('Date of sale',h.last_sale_date)}
  // Section V grid
  const L=[['Subject your house',h],...sel.map((o,i)=>['Comp '+(i+1),o])];
  for(const[p,o]of L){const g=(k,v)=>{set(p+k,v);try{form.getTextField(p+k).setFontSize(6.5)}catch(e){}};g('Property Index Number PIN',X.dpin(o.pin));g('Address',o.addr);g('Neighborhood Code',String(o.nbhd??'').replace(/\.0$/,''));g('Proximity to subject',o===h?'':(miles(h,o)??0).toFixed(2)+' mi');g('Total Land Sq Ft',o.land_sf?X.num(o.land_sf):'');g('DesignNumber of storiesClass',o.sty||o.type_resd||'');g('Class',o.class);g('Exterior Construction',o.ext);g('Number of Dwelling Units in Building','1');g('Age of property',o.yrblt?String(lienYear()-o.yrblt):'');g('Number of bathrooms',o.fb!=null?(o.fb+(o.hb?' / '+o.hb+' half':'')):o.baths!=null?String(o.baths):'');g('Living area square feet',o.bldg_sf&&!FPR()?X.num(o.bldg_sf):'');g('Basement area Sq Ft',o.bsmt||'');g('Finished basement area Sq Ft',o.bfin||'');g('Air conditioning Yes or No',o.air?(/no/i.test(o.air)?'No':'Yes'):'');g('Number of Fireplaces',o.frpl!=null?String(o.frpl):'');g('Garage or car port square feet',o.gar||'');
    if(!eq&&o.last_sale){g('Date of sale',o.last_sale_date);g('Sale price',X.usd(o.last_sale));g('Sale price per square foot Sale price  impr size',o.ppsf?usd2(o.ppsf):'')}
    if(eq){g('Land assessment',X.usd(o.land_av));g('Improvement assessment',X.usd(o.bldg_av));g('Total assessment',X.usd(o.av));g('Improvement assessment per sq ft Impr Assmt  Living Area Sq Ft',o.iasf!=null&&!FPR()?usd2(o.iasf):'')}}
  return doc.save();
}
async function save(kind,btn){
  const msg=$('apMsg');const d=await downloads();if(!d){msg.textContent='Downloading files is not available in this view of the app. Use “Copy as text”, or the blank official forms with the values shown above.';return}
  const old=btn.textContent;btn.disabled=true;btn.textContent='Preparing…';
  try{const bytes=kind==='ev'?await evPDF():kind==='dup'?await fillDup():kind==='will'?await fillWill():await fillPtab();
    const fn=(kind==='ev'?'appeal-evidence':kind==='dup'?'dupage-comparison-grid':kind==='will'?'will-bor-complaint':'PTAB-1A')+'-'+X.hp.pin+'.pdf';
    await d.save({filename:fn,data:new Blob([bytes],{type:'application/pdf'})});msg.textContent='Saved '+fn+'.'}
  catch(e){msg.textContent=e&&e.code==='declined'?'Download cancelled.':e&&e.code==='rate_limited'?'Another download is waiting for confirmation. Try again in a moment.':e&&e.message==='pdf-lib'?'The PDF tool did not load. Check your connection and try again.':'That download did not work here ('+(e&&(e.code||e.message)||'error')+').'}
  finally{btn.disabled=false;btn.textContent=old}
}
async function copy(text,btn){try{await navigator.clipboard.writeText(text);const o=btn.textContent;btn.textContent='Copied';setTimeout(()=>btn.textContent=o,1200)}catch(e){const t=$('apTxt');t.hidden=false;t.textContent=text;$('apMsg').textContent='Copying is blocked here; the text is shown below to select by hand.'}}

/* ---------- styles ---------- */
const css=document.createElement('style');css.textContent=`
.apbar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:12px 0}
.apgo{font:inherit;font-weight:800;min-height:44px;padding:10px 18px;border-radius:8px;border:0;background:var(--ink);color:var(--bg);cursor:pointer}
.apgo:focus-visible,.apbtn:focus-visible,.apcp:focus-visible{outline:3px solid var(--blue);outline-offset:2px}
.apopen{color:var(--grn)}
#apPanel{border-top:3px solid var(--ink);margin-top:28px;padding-top:4px}
#apPanel h3{font-size:17px;font-weight:800;margin:22px 0 8px}
.apcards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:12px 0}
.apcard{border:1px solid var(--line);border-left:5px solid var(--mut);padding:10px 12px;border-radius:6px;display:flex;flex-direction:column;gap:2px;font-size:14px}
.apcard.open{border-left-color:var(--grn)}.apcard.soon{border-left-color:var(--amb)}.apcard.closed{border-left-color:var(--line)}.apcard.after{border-left-color:var(--blue)}
.apbasis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}
.apb{display:flex;gap:10px;align-items:flex-start;border:1px solid var(--line);border-radius:8px;padding:10px 12px;cursor:pointer;min-height:44px}
.apb.on{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
.apb input{margin-top:4px;width:18px;height:18px}
.aptab input{width:20px;height:20px}
.apreq{display:flex;flex-wrap:wrap;gap:18px;align-items:flex-end}
.apreq label,.apme label{display:flex;flex-direction:column;font-size:13px;color:var(--mut);gap:4px}
.apreq div{display:flex;flex-direction:column}.apreq b{font-size:20px}
.apreq input,.apme input,.apme select{font:16px Figtree,system-ui,sans-serif;padding:9px 10px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink);min-height:44px}
.apreq input{width:11em;font-weight:800}
.apme{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.apstep{border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin:8px 0}
.apstep summary{cursor:pointer;display:flex;gap:12px;flex-wrap:wrap;align-items:baseline;min-height:32px}
.apkv{width:100%;border-collapse:collapse;font-size:14px}.apkv td{padding:5px 6px;border-top:1px solid var(--line);vertical-align:top}.apkv td:first-child{color:var(--mut);width:40%}.apkv td:last-child{width:70px;text-align:right}
.apcp{font:13px Figtree,system-ui,sans-serif;padding:4px 10px;min-height:32px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink);cursor:pointer}
.apout{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.apout>div{border:1px solid var(--line);border-radius:8px;padding:12px;display:flex;flex-direction:column;gap:8px;align-items:flex-start}
.apout p{margin:0}
.apbtn{font:inherit;font-weight:700;min-height:44px;padding:8px 14px;border-radius:8px;border:0;background:var(--blue);color:#fff;cursor:pointer}
.apbtn.ghost{background:none;color:var(--ink);border:1px solid var(--line)}
.apbtn:disabled{opacity:.45;cursor:not-allowed}
#apTxt{white-space:pre;overflow-x:auto;font-size:12px;border:1px solid var(--line);padding:10px;border-radius:6px}
@media(max-width:600px){.apkv td:first-child{width:auto}.apreq b{font-size:18px}}
`;document.head.appendChild(css);
})();
