"""Build the self-contained slider page: engine.js inlined, no external libraries.
Story order: 1 site and rules -> 2 project -> 3 cost -> 4 sales -> 5 financing and time -> 6 returns -> 7 what moves it."""
import json, pathlib
D = pathlib.Path(__file__).parent
ENGINE = (D / "engine.js").read_text().replace('if (typeof module !== "undefined") module.exports = { run, irr };', "")
OUT = D / "calc.html"

# key, label, min, max, step, base, fmt, group, source
SL = [
 ("lot_sf", "Lot size (sf)", 1000, 60000, 25, 5927, "int", "1. Site and land", "Assessor"),
 ("land", "Purchase price (land + existing building)", 100000, 8000000, 25000, 975000, "money", "1. Site and land", "Listing, pending sale"),
 ("land_close_pct", "Land closing costs (% of price)", 0, 0.04, 0.0025, 0, "pct2", "1. Site and land", "Assumption"),
 ("demo", "Demolition (whole site)", 0, 150000, 5000, 0, "money", "1. Site and land", "Assumption"),
 ("homes", "Homes (one per lot)", 1, 10, 1, 4, "int", "2. Project", "Team program"),
 ("home_sf", "Home size, gross incl. JADU (sf)", 500, 2500, 25, 1850, "int", "2. Project", "Team program (FAR 1.25 / 4)"),
 ("stories", "Stories", 1, 3, 1, 2, "int", "2. Project", "Team program"),
 ("flood_raise", "Floor raised for flood zone (ft)", 0, 6, 0.5, 4, "dec1", "2. Project", "CRC R322.2.1, zone AO 3 ft + 1 ft"),
 ("hard_psf", "Hard cost ($/sf)", 150, 450, 5, 250, "dollar", "3. Costs", "Given"),
 ("gc_pct", "GC fee (%)", 0, 0.15, 0.005, 0.07, "pct1", "3. Costs", "Given"),
 ("cont_pct", "Contingency (% of hard)", 0, 0.15, 0.005, 0, "pct1", "3. Costs", "Assumption"),
 ("site_per_home", "Flood, methane and site extras (per home)", 0, 100000, 2500, 0, "money", "3. Costs", "Assumption"),
 ("cost_growth", "Cost escalation (per year)", 0, 0.10, 0.005, 0, "pct1", "3. Costs", "Assumption"),
 ("soft_per_home", "Soft costs (per home)", 10000, 100000, 2500, 40000, "money", "3. Costs", "Scaled from Wilton"),
 ("fees_per_home", "City fees and permits (per home)", 10000, 120000, 2500, 50000, "money", "3. Costs", "Scaled from Wilton"),
 ("carry_m", "Property tax and insurance while held ($/month)", 0, 10000, 250, 0, "money", "3. Costs", "Assumption"),
 ("price_psf", "Sale price ($/sf)", 350, 1300, 5, 595, "dollar", "4. Sales", "Scenario ($1.1M / 1,850 sf)"),
 ("price_growth", "Price change (per year)", -0.05, 0.08, 0.005, 0, "pct1", "4. Sales", "Assumption"),
 ("sell_pct", "Selling and closing costs (%)", 0, 0.08, 0.0025, 0.05, "pct2", "4. Sales", "Assumption"),
 ("pace", "Sales pace (homes per month)", 0.5, 4, 0.5, 1, "dec1", "4. Sales", "Assumption"),
 ("presale_m", "First closing before completion (months)", 0, 6, 1, 0, "int", "4. Sales", "Assumption"),
 ("predev_m", "Pre-development: map and permits (months)", 0, 24, 1, 6, "int", "5. Financing and time", "Assumption"),
 ("build_m", "Construction (months)", 6, 30, 1, 14, "int", "5. Financing and time", "Assumption"),
 ("ltc", "Construction loan (% of cost)", 0, 0.95, 0.05, 0.80, "pct0", "5. Financing and time", "Assumption"),
 ("rate", "Loan interest rate", 0.03, 0.12, 0.0025, 0.05, "pct2", "5. Financing and time", "Genesis LA SLBI slide (about 5%)"),
 ("points", "Loan fee (points)", 0, 0.03, 0.0025, 0.01, "pct2", "5. Financing and time", "Assumption"),
]
FIXED = {"ftf": 11, "parapet": 1.5, "net_ratio": 0.92}

html = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Small-lot homes feasibility</title>
<style>
:root{--navy:#1F4E78;--ink:#1d1d1f;--mute:#6b7280;--line:#e5e7eb;--good:#2e7d32;--bad:#c62828;--warn:#b45309;--bg:#f7f7f5}
*{box-sizing:border-box} body{margin:0;font:14px/1.45 -apple-system,Segoe UI,Calibri,Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--navy);color:#fff;padding:16px 22px} header h1{margin:0;font-size:19px} header p{margin:4px 0 0;opacity:.88;font-size:12.5px}
main{display:grid;grid-template-columns:minmax(300px,370px) 1fr;gap:16px;padding:16px 22px;max-width:1400px;margin:auto}
main>*{min-width:0} .card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:14px;overflow-x:auto}
#kpiwrap{grid-column:1/-1;margin-bottom:0}
.card h2{margin:0 0 4px;font-size:13px;text-transform:uppercase;letter-spacing:.05em;color:var(--navy)}
.lead{margin:0 0 10px;font-size:13.5px} .note{font-size:11px;color:var(--mute);margin-top:6px}
details{border-top:1px solid var(--line);padding:6px 0} details summary{cursor:pointer;font-weight:600;color:var(--navy);padding:4px 0}
.sl{margin:9px 0} .sl label{display:flex;justify-content:space-between;font-size:12.5px;gap:8px} .sl label b{font-variant-numeric:tabular-nums;white-space:nowrap}
.sl .base{font-size:10.5px;color:var(--mute)} .sl.chg label span{color:var(--warn);font-weight:600} .sl.unset .base{color:var(--warn)}
input[type=range]{width:100%;accent-color:var(--navy)}
.kpis{display:grid;grid-template-columns:repeat(8,1fr);gap:8px} @media(max-width:1200px){.kpis{grid-template-columns:repeat(4,1fr)}}
.kpi{border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:#fff} .kpi .v{font-size:19px;font-weight:700;font-variant-numeric:tabular-nums}
.kpi .l{font-size:10.5px;color:var(--mute);text-transform:uppercase;letter-spacing:.03em} .kpi .d{font-size:11.5px;font-variant-numeric:tabular-nums}
.up{color:var(--good)} .dn{color:var(--bad)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px} @media(max-width:1100px){.grid2{grid-template-columns:1fr}}
table{width:100%;border-collapse:collapse;font-size:12.5px} td,th{padding:5px 4px;border-bottom:1px solid var(--line);text-align:left} td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
tr.tot td{font-weight:700;border-top:1.5px solid var(--ink)}
.hm td{text-align:center;font-variant-numeric:tabular-nums;border:1px solid #fff;font-size:11.5px} .hm th{font-size:11px;color:var(--mute);font-weight:600;text-align:center}
.hm td.cur{outline:2px solid var(--ink);outline-offset:-2px;font-weight:700}
.chk{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-bottom:1px solid var(--line);font-size:12.5px} .ok{color:var(--good);font-weight:700} .no{color:var(--bad);font-weight:700}
.facts{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;font-size:12.5px;margin:0 0 10px} .facts dt{color:var(--mute)} .facts dd{margin:0}
.flags{background:#fff7ed;border:1px solid #fed7aa;border-radius:8px;padding:8px 10px;font-size:12px;margin-bottom:10px}
button,select{background:var(--navy);color:#fff;border:0;border-radius:6px;padding:7px 12px;cursor:pointer;font-size:12.5px} select{background:#fff;color:var(--ink);border:1px solid var(--line)}
footer{max-width:1400px;margin:0 auto 30px;padding:0 22px;color:var(--mute);font-size:11.5px}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:6px}
@media(max-width:900px){main{grid-template-columns:1fr} #kpiwrap{position:sticky;top:0;z-index:5;box-shadow:0 2px 6px rgba(0,0,0,.08)}
 .kpis{grid-template-columns:repeat(4,1fr)!important;gap:5px} .kpi .d{display:none} .kpi .v{font-size:15px} .kpi .l{font-size:8.5px;letter-spacing:0} .kpi{padding:4px 6px}}
</style></head><body>
<header><h1 id="h1">10544 Louisiana Ave, Los Angeles 90025 &middot; Small-lot homes feasibility</h1>
<p id="hsub">Subdivide one R1 lot under SB 684 / SB 1123 into fee-simple lots, build one home per lot and sell them. Move any input on the left; the story on the right recalculates.</p></header>
<main>
<div id="kpiwrap" class="card"><div class="row"><h2 style="margin:0;flex:1">Results</h2><button id="reset">Reset to base case</button></div><div class="kpis" id="kpis"></div></div>
<section><div class="card"><h2>Inputs</h2><div id="flags"></div><div id="sliders"></div></div></section>
<section>
 <div class="card"><h2>1. The site and what the law allows</h2><p class="lead" id="s1"></p>
  <dl class="facts" id="facts"><dt>Parcel</dt><dd>APN 4315-001-030, about 45 ft wide &times; 117&ndash;135 ft deep (County GIS)</dd>
  <dt>Zoning</dt><dd>R1-1-O, Low Residential, West LA plan; no hillside, coastal, fire or rent-control flags (ZIMAS)</dd>
  <dt>Existing</dt><dd>1,418 sf house built 1947, fire-damaged, sold as-is</dd>
  <dt>Flood</dt><dd>FEMA zone AO, 3 ft depth: lowest floor about 4 ft above grade</dd>
  <dt>Also</dt><dd>Methane zone; no parking required (within &frac12; mile of a high-quality transit corridor)</dd>
  <dt>Open</dt><dd>House must qualify as vacant (abandoned or uninhabitable) and have had no tenants in 5 years</dd></dl>
  <div id="checks"></div></div>
 <div class="card"><h2>2. The project</h2><p class="lead" id="s2"></p><div id="heat2"></div></div>
 <div class="card"><h2>3. What it costs</h2><p class="lead" id="s3"></p><div id="costs"></div></div>
 <div class="card"><h2>4. What it sells for</h2><p class="lead" id="s4"></p><div id="pricechart"></div></div>
 <div class="card"><h2>5. Financing and time</h2><p class="lead" id="s5"></p><div id="cash"></div></div>
 <div class="card"><h2>6. What it earns</h2><p class="lead" id="s6"></p><table id="tbl"></table></div>
 <div class="card"><h2>7. What moves the result most</h2>
  <div class="row"><label style="font-size:12px">Measure used in sections 2, 4 and 7 <select id="metric"><option value="profit_l">Profit (levered)</option><option value="coc">Cash on cash</option><option value="irr_l">Levered IRR</option><option value="yoc">Yield on cost</option><option value="margin">Margin on sales</option></select></label></div>
  <p class="lead" id="s7"></p>
  <div class="grid2"><div><div id="tornado"></div><div class="note">Each bar moves one input by the step shown, from the current settings. The homes bar stays within the lot-size limit.</div></div>
  <div><div id="heat"></div></div></div></div>
</section></main>
<footer><b>Method.</b> Land at month 0. 60% of soft costs spread over pre-development; city fees at permit; hard cost, GC fee, contingency, extras, demolition and the remaining soft costs spread evenly over construction.
Equity pays the first (1 &minus; loan %) of cost, then the loan draws; the loan fee is paid at the first draw; interest accrues monthly and is added to the loan; home sales repay the loan before equity.
<b>Definitions.</b> Cash on cash = levered profit &divide; peak equity, over the whole project, not annualized. Yield on cost = profit &divide; total cost including interest. Break-even = sale price at which levered profit is zero, holding financing cost at the current level.
<b>Code checks</b> are screens, not approvals: Gov. Code 66499.41 (1,200 sf minimum lot in single-family zones; 960 sf with a 1,200 sf average for 2027 filings; 1,750 sf average net habitable, net assumed 92% of gross), 65852.28 (FAR floor 1.25 for 2027 filings), LAMC 12.21.1 (28 ft for a flat roof in R1); height = stories &times; 11 ft + 1.5 ft parapet + flood raise.
Each input shows its source under the slider; inputs marked in orange are not yet set.</footer>
<script>
""" + ENGINE + """
const SL=""" + json.dumps(SL) + """;
const FIXED=""" + json.dumps(FIXED) + """;
const Q=new URLSearchParams(location.search);
SL.forEach(s=>{if(Q.has(s[0])){const v=+Q.get(s[0]);if(isFinite(v)){s[5]=v;s[8]=(Q.get('src_'+s[0])||'From map');if(v>s[3])s[3]=v;if(v<s[2])s[2]=v;}}});
const MINLOT=+(Q.get('minlot')||1200),FARMAX=+(Q.get('farmax')||1.25),ZC=Q.get('zc')||'SF';
if(Q.has('addr')){document.getElementById('h1').textContent=Q.get('addr')+' \u00b7 Small-lot homes feasibility';
 document.title=Q.get('addr')+' - feasibility';
 document.getElementById('hsub').textContent='Subdivide under SB 684 / SB 1123 into fee-simple lots, build one home per lot and sell them. Inputs come from the opportunity map; move any slider to test it.';
 const F=[['APN',Q.get('ain')],['Zoning',Q.get('zone')],['SB 684 screen',Q.get('tier')],['Flood',Q.get('flood')||'Not in a FEMA flood zone (city layer)'],['Hillside',Q.get('hill')==='1'?'In hillside area':'No'],
  ['Purchase price',Q.get('acqb')],['Sale $/sf',Q.get('ppsfb')],['Open','Vacancy, tenant history (5 yrs), Ellis Act (15 yrs), height and setbacks are not checked by the map']];
 document.getElementById('facts').innerHTML=F.filter(f=>f[1]).map(f=>'<dt>'+f[0]+'</dt><dd>'+f[1]+'</dd>').join('');}
const P={...FIXED}; SL.forEach(s=>P[s[0]]=s[5]);
const BASE=run({...P});
const fmt={int:v=>Math.round(v).toLocaleString(),money:v=>'$'+Math.round(v).toLocaleString(),dollar:v=>'$'+(+v).toFixed(0),
 pct0:v=>(v*100).toFixed(0)+'%',pct1:v=>(v*100).toFixed(1)+'%',pct2:v=>(v*100).toFixed(2)+'%',dec1:v=>(+v).toFixed(1)};
const M={profit_l:['Profit (levered)'],coc:['Cash on cash'],irr_l:['Levered IRR'],yoc:['Yield on cost'],margin:['Margin on sales']};
function money(v){return (v<0?'-$':'$')+Math.abs(Math.round(v)).toLocaleString()}
function km(v){const a=Math.abs(v);return (v<0?'-':'')+(a>=1e6?'$'+(a/1e6).toFixed(2)+'M':(a<0.5?'$0':'$'+Math.round(a/1e3)+'K'))}
function pct(v){return v==null||!isFinite(v)?'n/a':(v*100).toFixed(1)+'%'}
function psf(v){return '$'+Math.round(v).toLocaleString()+'/sf'}
function maxLots(){return Math.min(10,Math.floor(P.lot_sf/MINLOT))}
function first(n){return n.replace(/ [\\u00b1+].*/,'').toLowerCase()}
// delta vs base; lowerBetter flips the colour (peak equity, break-even)
function dl(v,b,f,isPct,lowerBetter){if(v==null||b==null)return '';const d=v-b;if(Math.abs(d)<1e-9)return '<span style="color:var(--mute)">base</span>';
 const good=lowerBetter?d<0:d>0;return '<span class="'+(good?'up':'dn')+'">'+(d>0?'+':'')+(isPct?(d*100).toFixed(1)+' pts':f(d))+'</span>'}
// sliders, grouped in story order
const UNSET=['land_close_pct','demo','cont_pct','site_per_home','cost_growth','carry_m'];
const box=document.getElementById('sliders');let grp='',det;
SL.forEach(s=>{if(s[7]!==grp){grp=s[7];det=document.createElement('details');det.open=true;det.innerHTML='<summary>'+grp+'</summary>';box.appendChild(det)}
 const d=document.createElement('div');d.className='sl';d.id='w_'+s[0];
 d.innerHTML='<label><span>'+s[1]+'</span><b id="v_'+s[0]+'"></b></label><input type="range" id="s_'+s[0]+'" min="'+s[2]+'" max="'+s[3]+'" step="'+s[4]+'" value="'+s[5]+'"><div class="base">Base '+fmt[s[6]](s[5])+' &middot; '+s[8]+'</div>';
 det.appendChild(d);d.querySelector('input').addEventListener('input',e=>{P[s[0]]=+e.target.value;schedule()})});
let pending=false;function schedule(){if(pending)return;pending=true;requestAnimationFrame(()=>{pending=false;draw()})}
document.getElementById('reset').onclick=()=>{SL.forEach(s=>{P[s[0]]=s[5];document.getElementById('s_'+s[0]).value=s[5]});draw()};
document.getElementById('metric').onchange=draw;
// svg helpers
function svg(w,h){return '<svg viewBox="0 0 '+w+' '+h+'" width="100%" style="max-height:'+(h*1.4)+'px">'}
function lineChart(xs,series,xf,yf,curX,w=620,h=240){
 const L=62,R=10,T=10,B=32;const all=series.flatMap(s=>s.y).filter(v=>v!=null&&isFinite(v));let y0=Math.min(0,...all),y1=Math.max(0,...all);if(y1===y0)y1=y0+1;
 const raw=(y1-y0)/4,mag=Math.pow(10,Math.floor(Math.log10(raw))),st=[1,2,2.5,5,10].map(k=>k*mag).find(k=>k>=raw);y0=Math.floor(y0/st)*st;y1=Math.ceil(y1/st)*st;const nT=Math.round((y1-y0)/st);
 const X=x=>L+(x-xs[0])/(xs[xs.length-1]-xs[0])*(w-L-R),Y=y=>T+(y1-y)/(y1-y0)*(h-T-B);let o=svg(w,h);
 for(let i=0;i<=nT;i++){const v=y0+st*i;o+='<line x1="'+L+'" x2="'+(w-R)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="#eee"/><text x="'+(L-6)+'" y="'+(Y(v)+4)+'" font-size="10" text-anchor="end" fill="#6b7280">'+yf(v)+'</text>'}
 o+='<line x1="'+L+'" x2="'+(w-R)+'" y1="'+Y(0)+'" y2="'+Y(0)+'" stroke="#999"/>';
 xs.forEach((x,i)=>{if(i%Math.ceil(xs.length/7)===0)o+='<text x="'+X(x)+'" y="'+(h-12)+'" font-size="10" text-anchor="middle" fill="#6b7280">'+xf(x)+'</text>'});
 series.forEach(s=>{o+='<polyline fill="none" stroke="'+s.c+'" stroke-width="2.2" points="'+xs.map((x,i)=>s.y[i]==null||!isFinite(s.y[i])?'':X(x)+','+Y(s.y[i])).join(' ')+'"/>'});
 if(curX!=null)o+='<line x1="'+X(curX)+'" x2="'+X(curX)+'" y1="'+T+'" y2="'+(h-B)+'" stroke="#b45309" stroke-dasharray="4 3"/>';
 o+=series.map((s,i)=>'<rect x="'+(L+8+i*170)+'" y="'+(T+2)+'" width="10" height="10" fill="'+s.c+'"/><text x="'+(L+22+i*170)+'" y="'+(T+11)+'" font-size="10.5">'+s.n+'</text>').join('');
 return o+'</svg>'}
function heat(rows,cols,rf,cf,fn,curR,curC,mk,bad){
 const vals=rows.map(r=>cols.map(c=>fn(r,c)));const flat=vals.flat().filter(v=>v!=null&&isFinite(v));const mn=Math.min(...flat),mx=Math.max(...flat);
 const col=v=>{if(v==null||!isFinite(v))return '#eee';const t=v<0?Math.max(-1,v/Math.abs(mn||1)):Math.min(1,v/(mx||1));
  return t<0?'rgb(255,'+Math.round(255+t*130)+','+Math.round(255+t*130)+')':'rgb('+Math.round(255-t*120)+',255,'+Math.round(255-t*120)+')'};
 let o='<table class="hm"><tr><th></th>'+cols.map(c=>'<th>'+cf(c)+'</th>').join('')+'</tr>';
 rows.forEach((r,i)=>{o+='<tr><th>'+rf(r)+'</th>'+cols.map((c,j)=>{const x=bad&&bad(r,c);return '<td class="'+(r===curR&&c===curC?'cur':'')+'" style="background:'+(x?'#e5e7eb;color:#9ca3af':col(vals[i][j]))+'">'+(x?'\\u2715':mk(vals[i][j]))+'</td>'}).join('')+'</tr>'});
 return o+'</table>'}
function draw(){
 SL.forEach(s=>{document.getElementById('v_'+s[0]).textContent=fmt[s[6]](P[s[0]]);const w=document.getElementById('w_'+s[0]);
  w.classList.toggle('chg',P[s[0]]!==s[5]);w.classList.toggle('unset',UNSET.includes(s[0])&&P[s[0]]===0)});
 const unset=SL.filter(s=>UNSET.includes(s[0])&&P[s[0]]===0).map(s=>s[1].replace(/ \\(.*\\)/,''));
 document.getElementById('flags').innerHTML=unset.length?'<div class="flags"><b>Not yet set (at zero):</b> '+unset.join(', ')+'. Results are optimistic until these are filled in.</div>':'';
 const met=document.getElementById('metric').value,RS=o=>run(o,{irr:met==='irr_l'}),r=run({...P}),b=BASE,mn=M[met][0],isP=met!=='profit_l',ml=maxLots();
 // KPIs
 const K=[['Profit (levered)',r.profit_l,b.profit_l,money,0,0,km],['Cash on cash',r.coc,b.coc,pct,1,0,pct],['Levered IRR',r.irr_l,b.irr_l,pct,1,0,pct],['Yield on cost',r.yoc,b.yoc,pct,1,0,pct],
  ['Profit per home',r.per_home,b.per_home,money,0,0,km],['Peak equity',r.peak_eq,b.peak_eq,money,0,1,km],['Break-even price',r.be_psf,b.be_psf,v=>'$'+v.toFixed(0)+'/sf',0,1,psf],['Unlevered IRR',r.irr_u,b.irr_u,pct,1,0,pct]];
 document.getElementById('kpis').innerHTML=K.map(k=>'<div class="kpi"><div class="l">'+k[0]+'</div><div class="v">'+k[6](k[1])+'</div><div class="d">'+dl(k[1],k[2],k[3],k[4],k[5])+'</div></div>').join('');
 // 1. site and rules
 const C=[['Lots allowed at '+fmt.int(MINLOT)+' sf (66499.41(a)(3))',r.homes+' of '+ml,r.homes<=ml],['Average lot size',fmt.int(r.lot_avg)+' sf',r.lot_avg>=MINLOT],
  ['FAR: floor area \\u00f7 lot (limit '+FARMAX.toFixed(2)+')',r.far.toFixed(2),r.far<=FARMAX+1e-9],['Average net living area \\u2264 1,750 sf',fmt.int(r.net_hab)+' sf',r.net_hab<=1750],
  ['Height \\u2264 28 ft, flat roof (LAMC 12.21.1)',r.height.toFixed(1)+' ft',r.height<=28],['Homes \\u2264 10',r.homes,r.homes<=10]];
 const fails=C.filter(c=>!c[2]).length;
 document.getElementById('s1').innerHTML='A '+fmt.int(P.lot_sf)+' sf '+(ZC==='SF'?'single-family':'multifamily')+' lot allows <b>'+ml+' lots</b> at the '+fmt.int(MINLOT)+' sf minimum, with one home on each. '
  +(fails?'<span class="no">The current program fails '+fails+' check'+(fails>1?'s':'')+' below.</span>':'The current program passes every check below.');
 document.getElementById('checks').innerHTML=C.map(c=>'<div class="chk"><span>'+c[0]+'</span><span>'+c[1]+' <span class="'+(c[2]?'ok':'no')+'">'+(c[2]?'OK':'FAILS')+'</span></span></div>').join('');
 // 2. project
 document.getElementById('s2').innerHTML='<b>'+r.homes+' homes of '+fmt.int(P.home_sf)+' sf</b> ('+fmt.int(r.gsf)+' sf in total), '+P.stories+' stories, '+r.height.toFixed(1)+' ft to the top of the parapet with the floor raised '+P.flood_raise+' ft for flooding. The grid shows '+mn.toLowerCase()+' for other combinations; \\u2715 marks combinations that break a rule in section 1.';
 const hs=[];for(let k=1;k<=Math.min(10,ml+2);k++)hs.push(k);const sz=[];for(let k=-3;k<=3;k++)sz.push(P.home_sf+k*150);
 document.getElementById('heat2').innerHTML=heat(hs,sz,v=>v+' homes',v=>fmt.int(v)+' sf',(a,c)=>RS({...P,homes:a,home_sf:c})[met],Math.round(P.homes),P.home_sf,isP?pct:km,
  (a,c)=>a>ml||a*c/P.lot_sf>FARMAX+1e-9||c*P.net_ratio>1750)+'<div class="note">Same sale price per sf in every cell. Boxed cell = current.</div>';
 // 3. costs
 const parts=[['Land and closing',r.land,'#1F4E78'],['Demolition',r.demo,'#64748b'],['Hard cost and extras',r.hard,'#2563eb'],['Contingency',r.cont,'#60a5fa'],['GC fee',r.gc,'#93c5fd'],
  ['Soft costs',r.soft,'#a78bfa'],['City fees and permits',r.fees,'#c084fc'],['Tax and insurance while held',r.carry,'#f59e0b'],['Cost escalation',r.escal,'#fb923c'],['Interest and loan fee',r.interest+r.points,'#ef4444']].filter(p=>p[1]>0.5);
 const tot=r.tdc;
 document.getElementById('s3').innerHTML='All-in cost is <b>'+money(tot)+'</b>: '+money(r.cost_per_home)+' per home, or '+psf(tot/r.gsf)+' of building. Land is '+(r.land/tot*100).toFixed(0)+'% of it and construction '+((r.hard+r.cont+r.gc)/tot*100).toFixed(0)+'%.';
 {const w=620,h=34;let x=0,o=svg(w,h);parts.forEach(p=>{const ww=p[1]/tot*w;o+='<rect x="'+x+'" y="0" width="'+ww+'" height="26" fill="'+p[2]+'"><title>'+p[0]+' '+money(p[1])+'</title></rect>';x+=ww});
  o+='</svg><table><tr><th></th><th class="n">Total</th><th class="n">Per home</th><th class="n">Share</th></tr>'+parts.map(p=>'<tr><td><span style="display:inline-block;width:10px;height:10px;background:'+p[2]+';margin-right:6px"></span>'+p[0]+'</td><td class="n">'+money(p[1])+'</td><td class="n">'+money(p[1]/r.homes)+'</td><td class="n">'+(p[1]/tot*100).toFixed(1)+'%</td></tr>').join('')
   +'<tr class="tot"><td>Total cost</td><td class="n">'+money(tot)+'</td><td class="n">'+money(r.cost_per_home)+'</td><td class="n">100%</td></tr></table>';
  document.getElementById('costs').innerHTML=o}
 // 4. sales
 const sp=r.price/P.home_sf,cushion=(sp-r.be_psf*Math.pow(1+P.price_growth,(P.predev_m+P.build_m)/12))/sp;
 document.getElementById('s4').innerHTML='At <b>'+psf(sp)+'</b>, each home sells for '+money(r.price)+'; '+r.homes+' homes bring '+money(r.revenue)+' after '+fmt.pct1(P.sell_pct)+' selling costs. '
  +'Break-even is <b>'+psf(r.be_psf)+'</b> ('+money(r.be_price)+' per home), '+(cushion>=0?'so prices can fall '+(cushion*100).toFixed(0)+'% before the project loses money.':'<span class="no">so the project loses money at this price.</span>');
 const xs=[];for(let v=350;v<=1300;v+=25)xs.push(v);const series=[{n:mn,y:xs.map(v=>RS({...P,price_psf:v})[met]),c:'#1F4E78'}];
 if(met==='profit_l')series.push({n:'Profit (unlevered)',y:xs.map(v=>RS({...P,price_psf:v}).profit_u),c:'#9ca3af'});
 if(met==='irr_l')series.push({n:'Unlevered IRR',y:xs.map(v=>RS({...P,price_psf:v}).irr_u),c:'#9ca3af'});
 document.getElementById('pricechart').innerHTML=lineChart(xs,series,v=>'$'+v,isP?pct:km,P.price_psf)+'<div class="note">'+mn+' by sale price per sf. Dashed line = current price.</div>';
 // 5. financing and time
 document.getElementById('s5').innerHTML='The project runs <b>'+r.months+' months</b>: '+P.predev_m+' months of map and permits, '+P.build_m+' of construction, with homes closing in months '+r.first_sale+'\\u2013'+r.last_sale+'. '
  +'A loan for '+fmt.pct0(P.ltc)+' of cost at '+fmt.pct2(P.rate)+' adds '+money(r.interest+r.points)+' in interest and fees. Equity peaks at <b>'+money(r.peak_eq)+'</b> before sales pay it back.';
 document.getElementById('cash').innerHTML=lineChart(r.cumEq.map((_,i)=>i),[{n:'Cumulative equity cash',y:r.cumEq,c:'#1F4E78'}],v=>'m'+v,km,null)+'<div class="note">Equity goes in (below zero) and comes back after the loan is repaid. The lowest point is peak equity.</div>';
 // 6. returns
 document.getElementById('s6').innerHTML='Levered profit is <b>'+money(r.profit_l)+'</b> ('+money(r.per_home)+' per home): <b>'+pct(r.coc)+' cash on cash</b> on '+money(r.peak_eq)+' of equity, and a '+pct(r.irr_l)+' levered IRR.';
 const T=[['Revenue after selling costs',money(r.revenue),money(r.revenue)],['Total cost',money(r.tdc_unlev),money(r.tdc)],['Profit',money(r.profit_u),money(r.profit_l)],
  ['Profit per home',money(r.profit_u/r.homes),money(r.per_home)],['Peak equity',money(r.peak_u),money(r.peak_eq)],['Cash on cash',pct(r.profit_u/r.peak_u),pct(r.coc)],
  ['Equity multiple',((r.profit_u+r.peak_u)/r.peak_u).toFixed(2)+'x',r.em.toFixed(2)+'x'],['IRR (annual)',pct(r.irr_u),pct(r.irr_l)],['Yield on cost',pct(r.yoc_u),pct(r.yoc)],['Margin on sales',pct(r.profit_u/(r.price*r.homes)),pct(r.margin)]];
 document.getElementById('tbl').innerHTML='<tr><th></th><th class="n">Without loan</th><th class="n">With loan</th></tr>'+T.map(t=>'<tr><td>'+t[0]+'</td><td class="n">'+t[1]+'</td><td class="n">'+t[2]+'</td></tr>').join('');
 // 7. what moves it
 const TV=[['price_psf','Sale price \\u00b110%',v=>v*1.1,v=>v*0.9],['hard_psf','Hard cost \\u00b110%',v=>v*1.1,v=>v*0.9],['home_sf','Home size \\u00b1200 sf',v=>v+200,v=>v-200],
  ['homes','Homes \\u00b11',v=>Math.min(ml,v+1),v=>Math.max(1,v-1)],['land','Land \\u00b110%',v=>v*1.1,v=>v*0.9],['rate','Interest \\u00b12 pts',v=>v+0.02,v=>Math.max(0,v-0.02)],
  ['build_m','Construction \\u00b14 months',v=>v+4,v=>Math.max(3,v-4)],['predev_m','Map and permits \\u00b16 months',v=>v+6,v=>Math.max(0,v-6)],
  ['soft_per_home','Soft costs \\u00b125%',v=>v*1.25,v=>v*0.75],['fees_per_home','City fees \\u00b125%',v=>v*1.25,v=>v*0.75],
  ['pace','Sales pace \\u00b10.5 per month',v=>v+0.5,v=>Math.max(0.5,v-0.5)],['ltc','Loan % \\u00b110 pts',v=>Math.min(0.95,v+0.1),v=>Math.max(0,v-0.1)],
  ['sell_pct','Selling costs \\u00b11 pt',v=>v+0.01,v=>Math.max(0,v-0.01)],['site_per_home','Flood/site extras +$25K per home',v=>v+25000,v=>v]];
 const cur=r[met];const rows=TV.map(t=>{const hi=RS({...P,[t[0]]:t[2](P[t[0]])})[met],lo=RS({...P,[t[0]]:t[3](P[t[0]])})[met];return {n:t[1],hi:hi-cur,lo:lo-cur}})
  .sort((a,c)=>Math.max(Math.abs(c.hi),Math.abs(c.lo))-Math.max(Math.abs(a.hi),Math.abs(a.lo)));
 document.getElementById('s7').innerHTML='The biggest lever on '+mn.toLowerCase()+' is <b>'+first(rows[0].n)+'</b>, then '+first(rows[1].n)+' and '+first(rows[2].n)+'. The grid crosses sale price with hard cost.';
 {const w=520,rh=20,L=200,h=rows.length*rh+24;const mx=Math.max(...rows.flatMap(x=>[Math.abs(x.hi||0),Math.abs(x.lo||0)]))||1;const cx=L+(w-L-10)/2,S=(w-L-10)/2/mx;
  let o=svg(w,h)+'<line x1="'+cx+'" x2="'+cx+'" y1="0" y2="'+(h-20)+'" stroke="#999"/>';
  rows.forEach((x,i)=>{const y=i*rh+3;o+='<text x="'+(L-6)+'" y="'+(y+12)+'" font-size="10.5" text-anchor="end">'+x.n+'</text>';
   [x.hi,x.lo].forEach(d=>{if(d==null||!isFinite(d)||Math.abs(d)<1e-12)return;const x0=d<0?cx+d*S:cx;o+='<rect x="'+x0+'" y="'+y+'" width="'+Math.max(1,Math.abs(d)*S)+'" height="'+(rh-6)+'" fill="'+(d>=0?'#2e7d32':'#c62828')+'" opacity=".8"/>'})});
  o+='<text x="'+cx+'" y="'+(h-6)+'" font-size="10" text-anchor="middle" fill="#6b7280">change in '+mn.toLowerCase()+' &middot; widest bar '+(isP?(mx*100).toFixed(1)+' pts':km(mx))+'</text>';
  document.getElementById('tornado').innerHTML=o+'</svg>'}
 const pr=[];for(let k=-4;k<=4;k++)pr.push(P.price_psf+k*25);const hc=[];for(let k=-3;k<=3;k++)hc.push(P.hard_psf+k*25);
 document.getElementById('heat').innerHTML=heat(pr,hc,v=>'$'+v+'/sf',v=>'$'+v,(a,c)=>RS({...P,price_psf:a,hard_psf:c})[met],P.price_psf,P.hard_psf,isP?pct:km)
  +'<div class="note">Rows: sale price per sf. Columns: hard cost per sf. Boxed cell = current.</div>';
}
draw();
</script></body></html>"""
OUT.write_text(html)
print("written", OUT, len(html))
