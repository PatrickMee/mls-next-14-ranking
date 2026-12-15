const $=id=>document.getElementById(id)
const teams=Object.values(DATA.teams).sort((a,b)=>a.rank-b.rank)
const count=teams.length
const get=id=>Object.hasOwn(DATA.teams,id)?DATA.teams[id]:null
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const date=d=>new Date(d+'T12:00:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',timeZone:'UTC'})
const outcome=g=>g.gf>g.ga?'W':g.gf<g.ga?'L':'D'
const record=games=>['W','L','D'].map(r=>games.filter(g=>outcome(g)===r).length).join('–')
const form=t=>`<span class="form">${t.matches.slice(-5).map(g=>`<b class="${outcome(g)}">${outcome(g)}</b>`).join('')}</span>`
const name=t=>`<a class="name" href="#team/${t.team_id}">${esc(t.team)}</a>`
const badge=t=>`<span class="pill ${t.confidence}">${t.confidence}</span>`
const card=s=>`<section class="card">${s}</section>`
const table=(cols,rows,style='')=>`<div class="scroll"><table class="${style}"><thead><tr>${cols.map(c=>`<th>${c}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></div>`
const options=t=>[...teams].sort((a,b)=>a.team.localeCompare(b.team)).map(r=>`<option value="${r.team_id}" ${t===r?'selected':''}>${esc(r.team)}</option>`).join('')
const choice=(t,id,label)=>`<select aria-label="${label}" id="${id}">${options(t)}</select>`
const prev=t=>t.trend.at(-2)
function movement(t,long=false){
 if(!prev(t))return 'First rank'
 const n=prev(t).rank-t.rank
 return (n>0?'▲ '+n:n<0?'▼ '+(-n):'No change')+(long?' since '+date(prev(t).date):'')
}
let favorite=''
try{favorite=localStorage.getItem('homegrown.favorite')||''}catch{}
const home=()=>teams.find(t=>t.cohort_id===favorite)||teams.find(t=>t.club_id==='svsa')||teams[0]
let last=home()
$('season').textContent=`MLS NEXT  /  ${DATA.age} Homegrown boys  /  ${DATA.season}`
$('through').textContent=`Results through ${date(DATA.through)}, ${DATA.through.slice(0,4)}`
function chart(t){
 const points=t.trend
 let i=points.length-1
 const ranks=points.map(p=>p.rank),low=Math.max(1,Math.min(...ranks)-2),high=Math.min(count,Math.max(...ranks)+2)
 const svg=$('plot'),times=points.map(p=>Date.parse(p.date))
 const w=Math.max(svg.clientWidth,240),h=svg.clientHeight
 const x=k=>times.length===1?w/2:34+(w-54)*(times[k]-times[0])/(times.at(-1)-times[0])
 const y=v=>18+(h-53)*(v-low)/(high-low)
 svg.setAttribute('viewBox',`0 0 ${w} ${h}`)
 const path=points.map((p,k)=>`${x(k)},${y(p.rank)}`).join(' ')
 svg.innerHTML=`<defs><linearGradient id="wash" x2="0" y2="1"><stop stop-color="#31bf88" stop-opacity=".25"/><stop offset="1" stop-color="#31bf88" stop-opacity=".01"/></linearGradient></defs>`+
 [...new Set([low,Math.round((high+low)/2),high])].map(v=>`<path d="M32 ${y(v)} H${w-15}" stroke="#e0eae5"/><text x="1" y="${y(v)+4}">#${v}</text>`).join('')+
 `<polygon points="${x(0)},${h-35} ${path} ${x(points.length-1)},${h-35}" fill="url(#wash)"/><polyline points="${path}" fill="none" stroke="#07836a" stroke-width="2.8"/>`+
 points.map((p,k)=>`<circle cx="${x(k)}" cy="${y(p.rank)}" r="3.6" stroke="#07836a" stroke-width="2" fill="${p.kind==='replay'?'white':'#07836a'}"/>`).join('')+
 [...new Set([0,Math.floor(points.length/2),points.length-1])].map(k=>`<text x="${x(k)}" y="${h-10}" text-anchor="middle">${date(points[k].date)}</text>`).join('')+
 '<circle id="marker" r="7" fill="none" stroke="#083c35" stroke-width="2"/>'
 function show(k){
  i=k
  const p=points[i]
  $('marker').setAttribute('cx',x(i))
  $('marker').setAttribute('cy',y(p.rank))
  $('point').textContent=`${date(p.date)} · #${p.rank} · ${p.games} games · ${p.kind==='replay'?'Reconstructed':'Saved'}`
  $('back').disabled=!i
  $('next').disabled=i===points.length-1
 }
 $('back').onclick=()=>show(i-1)
 $('next').onclick=()=>show(i+1)
 svg.onpointermove=svg.onpointerdown=e=>{
  const pos=e.clientX-svg.getBoundingClientRect().left
  show(points.reduce((best,p,k)=>Math.abs(x(k)-pos)<Math.abs(x(best)-pos)?k:best,0))
 }
 show(i)
}
function game(g){
 return `<a href="${esc(g.source)}" target="_blank" rel="noopener" title="View score source"><b class="result ${outcome(g)}">${outcome(g)}</b> ${g.gf}–${g.ga} →</a>`
}
function results(t){
 const games=[...t.matches].reverse()
 function list(rows){
  return table(['Date','Opponent','Score'],rows.map(g=>`<tr><td>${date(g.date)}</td><td>${name(get(g.opponent))}<small>#${get(g.opponent).rank} today · ${g.event==='Fest'?'Fest':'League'} · ${g.site}</small></td><td class="record">${game(g)}</td></tr>`).join(''))
 }
 return card(`<div class="flex"><h2>Recent results</h2>${form(t)}</div><p class="hint">Form runs from oldest to newest. Select a score for its source.</p>${list(games.slice(0,5))}${games.length>5?`<details><summary>Show ${games.length-5} earlier games</summary>${list(games.slice(5))}</details>`:''}`)
}
function reasons(t){
 const reason=(n,title,text)=>`<div class="reason"><span>${n}</span><div><h3>${title}</h3><p>${text}</p></div></div>`
 const fest=t.matches.filter(g=>g.event==='Fest')
 const limits={games:'few games',opponents:'limited opponent variety',coverage:'limited play across regions',stability:'sensitivity to individual results'}
 const why=t.confidence_limits?t.confidence_limits.split(', ').map(k=>limits[k]).join(', '):''
 return card(`<h2>Why this rank?</h2>
 ${reason('#'+t.points_rank,'Results after schedule adjustment',`${t.distinct_opponents} different opponents in ${t.games} games. This part rewards taking points against stronger teams.`)}
 ${reason('#'+t.massey,'Scoring margins',`This part carries half the weight. It considers who you faced and counts up to five goals of margin per match.`)}
 ${reason('#'+t.bt,'Wins, draws and losses','This part measures results against the strength of each opponent, regardless of the scoreline.')}
 <p class="hint spaced">These are national places for each part. We combine scores before ranking teams.</p>
 <details open><summary>What did Fest change?</summary><p>${fest.length?`Fest record of ${record(fest)} against teams from ${t.outside_conferences} other conferences. Leaving out this team’s Fest games puts it at #${t.withoutFest} instead of #${t.rank}.`:'No verified cross-conference Fest scores for this team. Other teams’ Fest results still affect the table.'}</p></details>`)+
 card(`<div class="flex"><h2>Ranking confidence</h2>${badge(t)}</div>
 <p>${why?'The main limits are '+why+'.':'This team meets the highest thresholds for games, opponent variety, regional coverage and stability.'}</p>
 <p>When we varied the weight of each result, the middle 80% of rankings fell between <b>#${t.p10} and #${t.p90}</b>.</p>
 <p class="hint">That describes sensitivity to existing games. Future results can move the team outside this range.</p><a href="#method">How we check confidence →</a>`)
}
function profile(t){
 const stat=(label,value,note)=>`<div><div class="label">${label}</div><strong>${value}</strong><small>${note}</small></div>`
 const chosen=t.cohort_id===favorite
 $('app').innerHTML=`<section class="hero">
 <svg class="pitch" viewBox="0 0 360 520" fill="none" stroke="white" stroke-width="2"><path d="M5 5H355V515H5ZM5 260H355M78 5V90H282V5M78 515V430H282V515M133 5V40H227V5"/><circle cx="180" cy="260" r="53"/><circle cx="180" cy="260" r="4" fill="white"/></svg>
 <div class="flex"><div><div class="eyebrow">${esc(t.seasons.at(-1).conference)} · ${DATA.year} cohort</div><h1>${esc(t.team)}</h1></div>
 <div class="actions"><button id="star" aria-pressed="${chosen}">${chosen?'★ My team':'☆ Set my team'}</button><a class="button" href="#compare/${t.team_id}">Compare →</a></div></div>
 <div class="metrics">${stat('National rank','#'+t.rank,`Top ${Math.ceil(t.rank/count*100)}% of ${count} teams`)}
 ${stat('Movement',movement(t),prev(t)?'Since '+date(prev(t).date)+(prev(t).kind==='replay'?' · reconstructed':''):'Awaiting more games')}
 ${stat('Season record',record(t.matches).split('–').map((n,i)=>n+'WLD'[i]).join(' '),'Wins · losses · draws')}
 ${stat('Schedule difficulty','#'+t.difficulty,'#1 faces the toughest field')}</div></section>
 <div class="grid"><div class="stack">
 ${card(`<div class="flex"><h2>National rank over time</h2><a href="#history/${t.team_id}">Full history →</a></div>
 <p class="hint">Higher is better. Open circles show reconstructed ranks.</p>
 <svg id="plot" class="chart" role="img" aria-label="Rank by date. Use arrows below to inspect each point."></svg>
 <div class="readout"><button id="back" aria-label="Previous rank">‹</button><output id="point"></output><button id="next" aria-label="Next rank">›</button></div>`)}
 ${results(t)}</div><div class="stack">${reasons(t)}
 ${card(`<h2>Explore another team</h2><div class="pick">${choice(t,'switch','Select team')}</div><a href="#rankings">See all ${count} teams →</a>`)}</div></div>`
 $('switch').onchange=e=>location.hash='team/'+e.target.value
 $('star').onclick=()=>{
  favorite=chosen?'':t.cohort_id
  try{localStorage.setItem('homegrown.favorite',favorite)}catch{alert('This browser can remember your choice only until you reload.')}
  profile(t)
 }
 chart(t)
}
function leaderboard(t){
 $('app').innerHTML=card(`<div class="flex"><h1>National rankings</h1><a href="#method">How it works →</a></div>
 <div class="pick"><input type="search" id="search" aria-label="Search teams" placeholder="Search by team or club ID" list="clubs">
 <datalist id="clubs">${teams.map(r=>`<option value="${esc(r.team)}"></option>`).join('')}</datalist>
 <label><input type="checkbox" id="near">Within 10 places of #${t.rank}</label>
 <label><input type="checkbox" id="advanced">Advanced statistics</label></div>
 <div class="flex"><span id="total" class="hint"></span><span class="hint">W–L–D = wins, losses, draws${prev(t)?' · Change since '+date(prev(t).date)+(prev(t).kind==='replay'?' (reconstructed)':''):''}</span></div>
 <div id="board"></div>`)
 function filter(){
  const q=$('search').value.trim().toLowerCase()
  const found=teams.filter(r=>(!$('near').checked||Math.abs(t.rank-r.rank)<=10)&&
    (r.team.toLowerCase().includes(q)||[r.club_id,r.cohort_id,r.team_id].includes(q)))
  const more=$('advanced').checked
  $('total').textContent=found.length+' of '+count+' teams · Select a team to view results'
  $('board').innerHTML=found.length?table(['Rank','Team','W–L–D','Change','Confidence',...(more?['Elo rank','Schedule rank','80% range','Points/game']:[])],
   found.map(r=>`<tr class="${r===t?'mark':''}"><td><b>${r.rank}</b></td><td>${r.cohort_id===favorite?'★ ':''}${name(r)}</td>
   <td class="record">${record(r.matches)}</td><td class="${prev(r)?.rank>r.rank?'up':prev(r)?.rank<r.rank?'down':''}">${movement(r)}</td><td>${badge(r)}</td>
   ${more?`<td>#${r.elo}</td><td>#${r.difficulty}</td><td>${r.p10}–${r.p90}</td><td>${r.ppg}</td>`:''}</tr>`).join('')):'<p class="spaced">No teams match. Try clearing the search or the rank filter.</p>'
 }
 for(const id of ['search','near','advanced'])$(id).oninput=filter
 filter()
}
function compare(a,b){
 const row=(label,x,y)=>`<tr><td>${label}</td><td>${x}</td><td>${y}</td></tr>`
 const metric=(label,fn)=>row(label,fn(a),fn(b))
 const head=a.matches.filter(g=>g.opponent===b.team_id)
 const common=teams.filter(t=>[a,b].every(r=>r.matches.some(g=>g.opponent===t.team_id)))
 const versus=(r,t)=>r.matches.filter(g=>g.opponent===t.team_id).map(game).join('<br>')
 const titles=['Team',name(a),name(b)]
 const trend=a.trend.slice(-5).reverse().map((p,i)=>row(date(p.date)+(p.kind==='replay'?' *':''),'#'+p.rank,'#'+b.trend.at(-i-1).rank)).join('')
 $('app').innerHTML=card(`<h1>Compare teams</h1>
 <div class="pick">${choice(a,'a','First team')}<b>vs</b>${choice(b,'b','Second team')}</div>
 ${table(titles,metric('National rank',t=>'#'+t.rank)+metric('Record (W–L–D)',t=>record(t.matches))+
 metric('Schedule difficulty',t=>'#'+t.difficulty)+metric('Confidence',badge)+metric('Last five',form)+
 metric('Goals scored / allowed',t=>['gf','ga'].map(k=>t.matches.reduce((n,g)=>n+g[k],0)).join(' / ')),'compare')}
 <p class="hint spaced">#1 means the toughest schedule. Recent form runs from oldest to newest.</p>
 <details><summary>Recent rank history</summary>
 ${table(['Date',name(a),name(b)],trend,'compare')}<p class="hint">* Reconstructed from earlier results.</p></details>
 <h2 class="spaced">Head to head</h2>${head.length?head.map(g=>`<p>${date(g.date)} · ${name(a)} ${game(g)} ${name(b)}</p>`).join(''):'<p>No verified meetings this season.</p>'}
 <h2 class="spaced">Common opponents (${common.length})</h2>
 ${common.length?table(['Opponent',name(a),name(b)],common.map(t=>metric(name(t),r=>versus(r,t))).join(''),'compare'):'<p>These teams have no recorded opponents in common.</p>'}`)
 for(const id of ['a','b'])$(id).onchange=()=>{
  let x=$('a').value,y=$('b').value
  if(x===y){x=b.team_id;y=a.team_id}
  location.hash='compare/'+x+'/'+y
 }
}
function historyPage(t){
 $('app').innerHTML=card(`<div class="flex"><h1>${DATA.year} cohort history</h1>${choice(t,'switch','Select club')}</div>
 <p>${name(t)} · Each season starts fresh. Team rosters and field sizes can change.</p>
 ${table(['Season','Age','Rank','Games'],t.seasons.map(s=>`<tr><td>${s.season}</td><td>${s.age}</td><td>#${s.rank} of ${s.field}</td><td>${s.games}</td></tr>`).join(''))}
 <p><a href="../cohort.html#cohort=${t.cohort_id}">View all seasons and download history →</a></p>
 <h2 class="spaced">${DATA.season} rank history</h2>
 <p class="hint">Reconstructed ranks use earlier results available in the first saved dataset. Saved ranks show the last update on that date.</p>
 ${table(['Date','National rank','Games','Type'],[...t.trend].reverse().map(p=>`<tr><td>${p.date}</td><td>#${p.rank}</td><td>${p.games}</td><td>${p.kind==='replay'?'Reconstructed':'Saved'}</td></tr>`).join(''))}`)
 $('switch').onchange=e=>location.hash='history/'+e.target.value
}
function method(){
 $('app').innerHTML=`<article class="card copy"><h1>How it works</h1>
 <h2>What does #12 mean?</h2><p>Eleven teams earned higher places in this season’s national table. Close ranks can change quickly, especially when teams have played very different schedules.</p>
 <h2>Why can a team with fewer wins rank higher?</h2><p>Beating tough opponents carries more weight. We put three measures on the same scale before combining them.</p>
 <p><b>50% · Scoring margins.</b> We account for the opponent and home field. A six-goal win counts like a five-goal win.</p>
 <p><b>25% · Points per game.</b> A win earns three points and a draw earns one. We adjust that average using opponents’ records against other teams.</p>
 <p><b>25% · Wins, draws and losses.</b> We estimate team strength from who beat whom, allowing for home field.</p>
 <h2>Which games count?</h2><p>Verified league results and eligible neutral Fest games across conferences count equally. Fest helps compare regions that rarely meet. Follow a score link to its source. The preview shows results through ${date(DATA.through)}, ${DATA.through.slice(0,4)}.</p>
 <h2>What does confidence mean?</h2><p>We check games played, different opponents, links to other regions and how far the rank moves when we remove or reweight games. The weakest check sets the grade. Higher means stronger evidence, moderate means some gaps, and low or very low means you should treat the position with extra caution. Grades never change the score.</p>
 <h2>How hard was the schedule?</h2><p>We rate opponents using Elo, a separate points system, leaving out their games against your team. The team with the highest average opponent rating ranks #1 for difficulty. This number is for context only.</p>
 <h2>How do I follow my team?</h2><p>Select a club from Rankings, then choose ☆ Set my team. This browser remembers one favorite. Before you choose, My team opens a sample club.</p>
 <p><a href="https://github.com/PatrickMee/mls-next-14-ranking/blob/main/docs/LEAD.md">Detailed method and thresholds →</a> · <a href="../calibration/">U13 stability study →</a></p></article>`
}
function render(){
 const [view,id,other]=location.hash.slice(1).split('/')
 const page=['rankings','compare','history','method'].includes(view)?view:'team'
 const t=get(id)||(page==='team'?home():last)
 if(page==='team')last=t
 const rival=get(other)
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+page))
 document.title=(page==='team'?t.team:page[0].toUpperCase()+page.slice(1))+' · Homegrown'
 if(page==='team')profile(t)
 if(page==='rankings')leaderboard(last)
 if(page==='history')historyPage(t)
 if(page==='method')method()
 if(page==='compare')compare(t,rival&&rival!==t?rival:teams.find(r=>r.club_id==='de-anza-force'&&r!==t)||teams.find(r=>r!==t))
 window.scrollTo(0,0)
}
window.addEventListener('hashchange',render)
window.addEventListener('resize',()=>{if($('plot'))chart(last)})
render()
