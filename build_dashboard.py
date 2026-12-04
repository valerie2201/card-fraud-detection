"""Build dashboard.html (one self-contained file) from results.json and results_v1.json."""
import json

r = json.load(open("results.json"))
v1 = json.load(open("results_v1.json"))
data = {"r": r, "v1": {"overall": v1["overall"], "victims_caught": v1["victims_caught"], "alerts_per_day": v1["alerts_per_day"]}}

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Card Fraud Detection Rules · Valerie Ingersin</title>
<style>
.viz-root{color-scheme:light;--surface-0:#f6f6f4;--surface-1:#ffffff;--text-primary:#191919;--text-secondary:#666666;--grid:#e6e6e3;
 --series-1:#257de0;--series-2:#f47230;--muted:#c9c9c4;}
@media (prefers-color-scheme:dark){.viz-root{color-scheme:dark;--surface-0:#111111;--surface-1:#191919;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#2c2c2c;
 --series-1:#338ced;--series-2:#e76624;--muted:#4a4a4a;}}
*{box-sizing:border-box}body{margin:0}
.viz-root{font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--surface-0);color:var(--text-primary);min-height:100vh;padding:28px 20px}
.wrap{max-width:1080px;margin:0 auto}
h1{font-size:24px;margin:0 0 4px}h2{font-size:15px;margin:0 0 2px}.sub{color:var(--text-secondary);margin:0 0 18px}
.note{color:var(--text-secondary);font-size:12.5px;margin:4px 0 12px}
.grid{display:grid;gap:14px}.kpis{grid-template-columns:repeat(auto-fit,minmax(170px,1fr));margin-bottom:14px}
.two{grid-template-columns:repeat(auto-fit,minmax(420px,1fr))}
.card{background:var(--surface-1);border-radius:12px;padding:16px 18px;box-shadow:0 1px 2px rgba(0,0,0,.06)}
.kpi .v{font-size:28px;font-weight:650;letter-spacing:-.5px}.kpi .l{color:var(--text-secondary);font-size:12.5px}
.kpi .d{font-size:12px;color:var(--text-secondary);margin-top:4px}
svg{display:block;width:100%;height:auto;overflow:visible}
.ax text{fill:var(--text-secondary);font-size:11px}.ax line{stroke:var(--grid)}
.lbl{fill:var(--text-primary);font-size:11.5px}
.legend{display:flex;gap:14px;font-size:12px;color:var(--text-secondary);margin:6px 0 2px}.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
table{width:100%;border-collapse:collapse;font-size:12.5px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--grid)}th{color:var(--text-secondary);font-weight:600}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.tag{display:inline-block;padding:1px 7px;border-radius:9px;font-size:11.5px;background:var(--grid)}
#tip{position:fixed;pointer-events:none;background:var(--surface-1);color:var(--text-primary);border:1px solid var(--grid);border-radius:8px;padding:7px 9px;font-size:12px;box-shadow:0 4px 14px rgba(0,0,0,.15);display:none;z-index:9}
.hit{fill:transparent;cursor:default}
details{margin-top:8px}summary{cursor:pointer;color:var(--text-secondary);font-size:12.5px}
footer{color:var(--text-secondary);font-size:12px;margin-top:18px}
</style></head>
<body><div class="viz-root"><div class="wrap">
<h1>Card fraud detection rules</h1>
<p class="sub">4 SQL rules scored 258,979 card transactions (Dec 2025 – May 2026). Version 2 caught <b id="h-vic"></b> of <b id="h-vt"></b> fraud victims with about <b id="h-apd"></b> alerts a day for an analyst to review.</p>

<div class="grid kpis" id="kpis"></div>

<div class="grid two">
 <div class="card"><h2>Which fraud types the rules catch</h2><p class="note">Fraud transactions caught vs missed (version 2)</p>
  <div class="legend"><span><i style="background:var(--series-1)"></i>Caught</span><span><i style="background:var(--muted)"></i>Missed</span></div>
  <svg id="c-type" viewBox="0 0 480 190"></svg>
  <details><summary>Show as table</summary><table id="t-type"></table></details></div>
 <div class="card"><h2>Choosing the alert threshold</h2><p class="note">Higher threshold = fewer false alarms, but more fraud missed. Chosen: 50 points.</p>
  <div class="legend"><span><i style="background:var(--series-1)"></i>Fraud caught (recall)</span><span><i style="background:var(--series-2)"></i>Alerts that were real fraud (precision)</span></div>
  <svg id="c-th" viewBox="0 0 480 210"></svg>
  <details><summary>Show as table</summary><table id="t-th"></table></details></div>
 <div class="card"><h2>When fraud happens</h2><p class="note">Share of each group's transactions by hour of day. Fraud peaks at night, when cardholders sleep.</p>
  <div class="legend"><span><i style="background:var(--series-2)"></i>Fraud</span><span><i style="background:var(--series-1)"></i>Normal</span></div>
  <svg id="c-hr" viewBox="0 0 480 210"></svg></div>
 <div class="card"><h2>What each rule adds</h2><p class="note">Transactions each rule flagged (a transaction needs 50+ points in total to become an alert)</p>
  <table id="t-rule"></table>
  <h2 style="margin-top:16px">Version 1 → version 2</h2><p class="note">V1's travel rule checked a customer's whole history, so the fraud trip itself made them look like a "traveller". V2 checks only the 30 days before.</p>
  <table id="t-ver"></table></div>
</div>

<div class="card" style="margin-top:14px"><h2>Highest-risk alerts</h2><p class="note">What an analyst would review first</p><table id="t-al"></table></div>

<footer>Data: synthetic transactions made with my own generator (no real customer data). Fraud patterns are based on common real-world schemes: card testing, account takeover, out-of-area spending. Rules and analysis by Valerie Ingersin. Python and SQL code written with an AI assistant.</footer>
</div></div>
<div id="tip"></div>
<script>
const D = __DATA__;
const r = D.r, v1 = D.v1, O = r.overall;
const $ = id => document.getElementById(id), pct = x => Math.round(x*100)+'%', money = x => '$'+Math.round(x).toLocaleString('en-CA');
const tip = $('tip');
function hover(el, html){ el.addEventListener('mousemove', e=>{tip.innerHTML=html;tip.style.display='block';tip.style.left=Math.min(e.clientX+14,innerWidth-220)+'px';tip.style.top=(e.clientY+14)+'px'}); el.addEventListener('mouseleave',()=>tip.style.display='none'); }
const S = (tag, a, p) => { const e=document.createElementNS('http://www.w3.org/2000/svg',tag); for(const k in a) e.setAttribute(k,a[k]); if(p) p.appendChild(e); return e; };

$('h-vic').textContent=r.victims_caught; $('h-vt').textContent=r.victims; $('h-apd').textContent=r.alerts_per_day;
[[r.victims_caught+' / '+r.victims,'fraud victims caught',pct(r.victims_caught/r.victims)+' of victims (v1: '+v1.victims_caught+')'],
 [pct(O.recall),'fraud transactions caught',O.caught+' of '+r.fraud_txns+' (v1: '+pct(v1.overall.recall)+')'],
 [money(O.fraud_amount_caught),'fraud dollars stopped','of '+money(r.fraud_amount)+' total'],
 [String(r.alerts_per_day),'alerts per day',O.alerts+' alerts in 6 months'],
 [pct(O.precision),'alerts that were real fraud',Math.round(O.precision*10)+' in 10 alerts are fraud']
].forEach(([v,l,d])=>{$('kpis').insertAdjacentHTML('beforeend',`<div class="card kpi"><div class="v">${v}</div><div class="l">${l}</div><div class="d">${d}</div></div>`)});

// fraud type: horizontal stacked bars caught | missed
(()=>{ const names={card_testing:'Card testing',account_takeover:'Account takeover',far_away_spree:'Out-of-area spree',quiet_fraud:'Quiet fraud (looks normal)'};
 const rows=Object.entries(r.by_fraud_type), svg=$('c-type'), L=150, W=480-L-40, max=Math.max(...rows.map(x=>x[1].total));
 rows.forEach(([k,v],i)=>{ const y=10+i*44, wc=W*v.caught/max, wm=W*(v.total-v.caught)/max;
  S('text',{x:L-10,y:y+16,'text-anchor':'end',class:'lbl'},svg).textContent=names[k]||k;
  if(wc>0) S('rect',{x:L,y,width:wc,height:24,rx:4,fill:'var(--series-1)'},svg);
  if(wm>0) S('rect',{x:L+wc+(wc>0?2:0),y,width:Math.max(wm-(wc>0?2:0),1),height:24,rx:4,fill:'var(--muted)'},svg);
  S('text',{x:L+wc+wm+6,y:y+16,class:'lbl'},svg).textContent=pct(v.caught/v.total);
  const h=S('rect',{x:0,y:y-6,width:480,height:36,class:'hit'},svg); hover(h,`<b>${names[k]||k}</b><br>${v.caught} caught · ${v.total-v.caught} missed · ${v.total} total`); });
 $('t-type').innerHTML='<tr><th>Fraud type</th><th class=n>Total</th><th class=n>Caught</th><th class=n>Missed</th></tr>'+rows.map(([k,v])=>`<tr><td>${names[k]||k}</td><td class=n>${v.total}</td><td class=n>${v.caught}</td><td class=n>${v.total-v.caught}</td></tr>`).join('');
})();

function lineChart(svg, xs, series, opts){ const L=40,R=470,T=10,B=180, x=i=>L+(R-L)*i/(xs.length-1), y=v=>B-(B-T)*v/opts.max;
 for(let g=0; g<=4; g++){ const v=opts.max*g/4, gy=y(v); const ax=S('g',{class:'ax'},svg); S('line',{x1:L,x2:R,y1:gy,y2:gy},ax); S('text',{x:L-6,y:gy+4,'text-anchor':'end'},ax).textContent=opts.fmt(v); }
 xs.forEach((xv,i)=>{ if(opts.tick(i)) S('text',{x:x(i),y:B+16,'text-anchor':'middle',class:'ax',fill:'var(--text-secondary)','font-size':11},svg).textContent=opts.xlab(xv); });
 if(opts.mark!=null){ const i=xs.indexOf(opts.mark); S('line',{x1:x(i),x2:x(i),y1:T,y2:B,stroke:'var(--text-secondary)','stroke-dasharray':'3 3'},svg); S('text',{x:x(i)+4,y:T+10,fill:'var(--text-secondary)','font-size':11},svg).textContent='chosen'; }
 series.forEach(s=>{ S('path',{d:s.v.map((v,i)=>(i?'L':'M')+x(i)+' '+y(v)).join(''),fill:'none',stroke:s.c,'stroke-width':2,'stroke-linejoin':'round'},svg);
  if(opts.dots) s.v.forEach((v,i)=>S('circle',{cx:x(i),cy:y(v),r:4,fill:s.c,stroke:'var(--surface-1)','stroke-width':2},svg)); });
 const cross=S('line',{y1:T,y2:B,stroke:'var(--text-secondary)','stroke-width':1,opacity:0},svg);
 xs.forEach((xv,i)=>{ const w=(R-L)/(xs.length-1); const h=S('rect',{x:x(i)-w/2,y:T,width:w,height:B-T,class:'hit'},svg);
  h.addEventListener('mouseenter',()=>{cross.setAttribute('x1',x(i));cross.setAttribute('x2',x(i));cross.setAttribute('opacity',.5)}); h.addEventListener('mouseleave',()=>cross.setAttribute('opacity',0));
  hover(h, `<b>${opts.xlab(xv,true)}</b><br>`+series.map(s=>`${s.n}: ${opts.fmt(s.v[i],true)}`).join('<br>')+(opts.extra?opts.extra(i):'')); });
}
// thresholds
(()=>{ const t=r.thresholds; lineChart($('c-th'), t.map(z=>z.threshold), [{n:'Recall',c:'var(--series-1)',v:t.map(z=>z.recall)},{n:'Precision',c:'var(--series-2)',v:t.map(z=>z.precision)}],
  {max:1,fmt:v=>pct(v),tick:()=>true,xlab:(v,full)=>full?'Threshold '+v+' points':v,dots:true,mark:50,extra:i=>`<br>Alerts: ${t[i].alerts} (${t[i].false_alarms} false)`});
 $('t-th').innerHTML='<tr><th class=n>Threshold</th><th class=n>Alerts</th><th class=n>Caught</th><th class=n>False alarms</th><th class=n>Recall</th><th class=n>Precision</th></tr>'+t.map(z=>`<tr><td class=n>${z.threshold}</td><td class=n>${z.alerts}</td><td class=n>${z.caught}</td><td class=n>${z.false_alarms}</td><td class=n>${pct(z.recall)}</td><td class=n>${pct(z.precision)}</td></tr>`).join('');
})();
// hours
(()=>{ const hrs=[...Array(24).keys()], f=hrs.map(h=>r.fraud_by_hour[h]||0), n=hrs.map(h=>r.normal_by_hour[h]||0), sf=f.reduce((a,b)=>a+b), sn=n.reduce((a,b)=>a+b);
 const fs=f.map(v=>v/sf), ns=n.map(v=>v/sn), mx=Math.ceil(Math.max(...fs,...ns)*25)/25;
 lineChart($('c-hr'), hrs, [{n:'Fraud',c:'var(--series-2)',v:fs},{n:'Normal',c:'var(--series-1)',v:ns}], {max:mx,fmt:v=>(v*100).toFixed(0)+'%',tick:i=>i%3==0,xlab:(h,full)=>full?h+':00–'+h+':59':h+'h'});
})();
// rules + versions
(()=>{ const names={r1_card_testing:'R1 Card testing',r2_night_high_value:'R2 Night-time big buy',r3_location:'R3 Location / travel',r4_spike_velocity:'R4 Spend spike / speed'};
 $('t-rule').innerHTML='<tr><th>Rule</th><th class=n>Flagged</th><th class=n>Real fraud</th><th class=n>Precision</th></tr>'+Object.entries(r.by_rule).map(([k,v])=>`<tr><td>${names[k]}</td><td class=n>${v.alerts.toLocaleString()}</td><td class=n>${v.caught}</td><td class=n>${pct(v.precision)}</td></tr>`).join('');
 const a=v1.overall;
 $('t-ver').innerHTML=`<tr><th></th><th class=n>V1</th><th class=n>V2</th></tr>
 <tr><td>Victims caught</td><td class=n>${v1.victims_caught} / ${r.victims}</td><td class=n>${r.victims_caught} / ${r.victims}</td></tr>
 <tr><td>Fraud transactions caught</td><td class=n>${pct(a.recall)}</td><td class=n>${pct(O.recall)}</td></tr>
 <tr><td>Alerts per day</td><td class=n>${v1.alerts_per_day}</td><td class=n>${r.alerts_per_day}</td></tr>
 <tr><td>Alerts that were fraud</td><td class=n>${pct(a.precision)}</td><td class=n>${pct(O.precision)}</td></tr>`;
})();
$('t-al').innerHTML='<tr><th>Transaction</th><th>Date</th><th class=n>Amount</th><th>Category</th><th>Place</th><th class=n>Score</th><th>Outcome</th></tr>'+r.sample_alerts.map(a=>`<tr><td>${a.txn_id}</td><td>${a.ts.slice(0,16)}</td><td class=n>${money(a.amount)}</td><td>${a.category.replace('_',' ')}</td><td>${a.city}</td><td class=n>${a.risk_score}</td><td><span class=tag>${a.is_fraud?'Fraud · '+a.fraud_type.replace(/_/g,' '):'False alarm'}</span></td></tr>`).join('');
</script></body></html>"""

open("dashboard.html", "w").write(HTML.replace("__DATA__", json.dumps(data)))
print("dashboard.html written")
