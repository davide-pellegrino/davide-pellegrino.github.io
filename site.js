{
const $=i=>document.getElementById(i),esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fm=(v,c)=>{const pos=c.v.some(r=>r[1]<0)||c.sign;return (v<0?'−':pos&&v>0?'+':'')+Math.abs(v).toFixed(c.d??1)+c.u};
const tip=$('tip');
const show=(e,h)=>{tip.innerHTML=h;tip.hidden=false;const w=tip.offsetWidth,x=Math.min(innerWidth-w-8,Math.max(8,e.clientX-w/2));tip.style.left=x+'px';tip.style.top=Math.max(8,e.clientY-tip.offsetHeight-14)+'px'};
const hide=()=>{tip.hidden=true};
const cols=(s,c)=>{const W=s.clientWidth;if(!W)return;const H=+s.getAttribute('height'),v=c.v,n=v.length,lo=Math.min(0,...v.map(r=>r[1])),hi=Math.max(0,...v.map(r=>r[1])),t=22,b=44,y=x=>t+(hi-x)/(hi-lo)*(H-t-b),bw=W/n,g=Math.min(6,bw*.22);let o='';
 v.forEach((r,i)=>{const x=i*bw+g/2,a=y(Math.max(0,r[1])),h=Math.max(1,Math.abs(y(r[1])-y(0)));o+=`<rect x="${x}" y="${a}" width="${Math.max(1,bw-g)}" height="${h}" rx="${Math.min(3,(bw-g)/3)}" fill="var(--${r[2]?'acc':'ctx'})"/>`});
 o+=`<line x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}" stroke="var(--mute)"/>`;
 const top=v.map((r,i)=>[Math.abs(r[1]),i]).filter(a=>v[a[1]][2]).sort((a,b)=>b[0]-a[0]).slice(0,W<420?1:2),big=v.map((r,i)=>[Math.abs(r[1]),i]).sort((a,b)=>b[0]-a[0])[0];
 const lab=[...new Set([...top.map(a=>a[1]),...(n<20?[big[1]]:[])])].filter((i,j,a)=>!a.slice(0,j).some(q=>Math.abs(q-i)*bw<64));
 lab.forEach(i=>{const r=v[i],cx=Math.min(W-26,Math.max(26,i*bw+bw/2));o+=`<text class="k" text-anchor="middle" x="${cx}" y="${r[1]<0?y(r[1])+16:y(r[1])-7}">${fm(r[1],c)}</text>`});
 const ends=[0,...(W>420?[Math.floor(n/2)]:[]),n-1];ends.forEach((i,j)=>{o+=`<text x="${j===0?0:i===n-1?W:i*bw+bw/2}" y="${H-6}" text-anchor="${j===0?'start':i===n-1?'end':'middle'}">${esc(v[i][0])}</text>`});
 s.innerHTML=o;s.onpointermove=e=>{const q=s.getBoundingClientRect(),i=Math.max(0,Math.min(n-1,Math.floor((e.clientX-q.left)/bw)));show(e,`${esc(v[i][0])}<br><b>${fm(v[i][1],c)}</b>`)};s.onpointerleave=hide};
const line=(s,c,hero)=>{const W=s.clientWidth;if(!W)return;const H=+s.getAttribute('height'),v=c.v,n=v.length,m=c.names.length,all=v.flatMap(r=>r.slice(1)),hi=Math.max(...all)*1.06,lo=c.base===0?0:Math.floor(Math.min(...all)/20)*20,t=18,b=30,rp=m>1?84:54,lp=hero?0:40,x=i=>lp+i/(n-1)*(W-rp-lp),y=q=>t+(hi-q)/(hi-lo)*(H-t-b);let o='';
 const st=50;for(let g=Math.ceil(lo/st)*st;g<hi;g+=st)o+=`<line x1="0" x2="${W-rp}" y1="${y(g)}" y2="${y(g)}" stroke="var(--rule)"/><text x="0" y="${y(g)-5}">${g}${hero&&g===Math.floor(hi/st)*st?c.u:''}</text>`;
 (W<520?c.ticks.filter((_,i)=>i%2===0):c.ticks).forEach((k,j,a)=>{const i=v.findIndex(r=>r[0]===k);if(i<0)return;o+=`<text x="${x(i)}" y="${H-6}" text-anchor="${j===0?'start':i>n*.93?'end':'middle'}">${esc(k)}</text>`});
 for(let j=0;j<m;j++){const p=v.map((r,i)=>`${i?'L':'M'}${x(i).toFixed(1)} ${y(r[j+1]).toFixed(1)}`).join('');if(hero)o+=`<path d="${p}L${x(n-1)} ${y(lo)}L0 ${y(lo)}Z" fill="#fff" opacity=".14"/>`;
  o+=`<path d="${p}" fill="none" stroke="var(--${j?'mute':'acc'})" stroke-width="${hero?3:2.5}" stroke-linejoin="round"/>`;const e=v[n-1][j+1];o+=`<circle cx="${x(n-1)}" cy="${y(e)}" r="5" fill="var(--${j?'mute':'acc'})"/><text class="k" x="${x(n-1)+10}" y="${y(e)+(m>1?-2:5)}">${m>1?c.names[j]:Math.round(e)+c.u}</text>${m>1?`<text x="${x(n-1)+10}" y="${y(e)+14}">${Math.round(e*10)/10}</text>`:''}`}
 if(m===1){let k=0;v.forEach((r,i)=>{if(r[1]>v[k][1])k=i});o+=`<circle cx="${x(k)}" cy="${y(v[k][1])}" r="4" fill="var(--acc)"/><text class="k" x="${x(k)+10}" y="${y(v[k][1])+2}">${Math.round(v[k][1])}${c.u}, ${v[k][0]}</text>`}
 o+=`<line class="cr" y1="${t}" y2="${H-b}" stroke="var(--ink)" visibility="hidden"/>`;s.innerHTML=o;const cr=s.querySelector('.cr');
 s.onpointermove=e=>{const q=s.getBoundingClientRect(),i=Math.max(0,Math.min(n-1,Math.round((e.clientX-q.left-lp)/(W-rp-lp)*(n-1))));cr.setAttribute('x1',x(i));cr.setAttribute('x2',x(i));cr.setAttribute('visibility','visible');show(e,esc(v[i][0])+c.names.map((k,j)=>`<br>${m>1?k+' ':''}<b>${v[i][j+1]}${c.u}</b>`).join(''))};
 s.onpointerleave=()=>{hide();cr.setAttribute('visibility','hidden')}};
const live=new Map(),paint=s=>{const f=live.get(s);if(f)f()},ro=new ResizeObserver(es=>es.forEach(e=>paint(e.target)));
const plot=(s,c,hero)=>{live.set(s,()=>c.y==='line'?line(s,c,hero):cols(s,c));paint(s);ro.observe(s)};
document.querySelectorAll('svg[data-c]').forEach(s=>plot(s,C[s.dataset.c],'hero' in s.dataset));
const f=$('fil');if(f)f.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;[...f.children].forEach(x=>x.setAttribute('aria-pressed',x===b));document.querySelectorAll('.row').forEach(r=>r.hidden=b.textContent!=='All'&&r.dataset.k!==b.textContent)});
}
