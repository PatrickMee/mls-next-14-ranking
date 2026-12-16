'use strict'
const $ = id => document.getElementById(id)
const app = $('app')
const teams = Object.values(DATA.teams).sort((a,b) => a.team.localeCompare(b.team))
const ranked = teams.filter(t => t.rank).sort((a,b) => a.rank-b.rank)
const provisional = teams.filter(t => !t.rank)
const minimum = DATA.minimum
const get = id => Object.hasOwn(DATA.teams,id) ? DATA.teams[id] : null
const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const date = d => new Date(d+'T12:00:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',timeZone:'UTC'})
const through = date(DATA.through)+', '+DATA.through.slice(0,4)
const icon = (d,size=18) => `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/></svg>`
const arrow = icon('M9 6l6 6-6 6',16)
const star = icon('M12 2l3 6.5 7 1-5 5 1 7-6-3.5-6 3.5 1-7-5-5 7-1Z')
const name = t => `<a class="name" href="#team/${t.team_id}">${esc(t.team)}</a>`
const rank = t => t.rank ? '#'+t.rank : 'Provisional'
const outcome = g => g.gf > g.ga ? 'W' : g.gf < g.ga ? 'L' : 'D'
const record = games => ['W','L','D'].map(r=>games.filter(g=>outcome(g)===r).length).join('–')
const form = t => `<span class="form" title="Last five counted games, oldest first">${t.matches.slice(-5).map(g=>`<b class="${outcome(g)}">${outcome(g)}</b>`).join('')}</span>`
const grade = value => `<span class="badge ${value}">${value}</span>`
const badge = t => `<button type="button" class="confidenceButton" data-confidence="${t.team_id}" aria-haspopup="dialog"
 aria-label="${t.confidence} confidence for ${esc(t.team)}. Learn why">${grade(t.confidence)}</button>`
const playing = t => t.playingUp ? `<span class="flag">Playing up · ${t.playingUp}</span>` : ''
const card = s => `<section class="card">${s}</section>`
const table = (cols,rows,style='') => `<div class="scroll"><table class="${style}"><thead><tr>${cols.map(c=>`<th scope="col">${c}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></div>`
const choice = (t,id,label) => `<select aria-label="${label}" id="${id}">${teams.map(r=>`<option value="${r.team_id}" ${t===r?'selected':''}>${esc(r.team)}${r.rank?'':' (P)'}</option>`).join('')}</select>`
const remaining = t => `${minimum-t.games} more game${minimum-t.games===1?'':'s'} to rank`
const prev = t => t.trend.at(-2)
function movement(t){
 if (!t.rank) return '—'
 if (!prev(t)?.rank) return 'New'
 const delta = prev(t).rank-t.rank
 return delta ? `<span class="${delta>0?'up':'down'}">${delta>0?'↑':'↓'} ${Math.abs(delta)}</span>` : '<span class="muted" title="No change">—</span>'
}
let favorite = ''
try { favorite = localStorage.getItem('homegrown.favorite') || '' } catch {}
const home = () => teams.find(t=>t.cohort_id===favorite) || teams.find(t=>t.club_id==='svsa') || ranked[0]
let last = home()
function setFavorite(t){
 favorite = t.cohort_id===favorite ? '' : t.cohort_id
 try { localStorage.setItem('homegrown.favorite',favorite) } catch { alert('This browser can only remember your team until you reload.') }
}
const favoriteButton = (t,full=false) => `<button class="star ${full?'full':''}" aria-label="Set ${esc(t.team)} as my team" aria-pressed="${favorite===t.cohort_id}" data-fav="${t.team_id}" title="Set my team">${star}${full?(favorite===t.cohort_id?'My team':'Set my team'):''}</button>`
const meta = `<div class="kicker">MLS NEXT <i></i> U13 Boys <i></i> ${DATA.season}</div>`
const asOf = `<span class="asof">${icon('M4 5h16v16H4zM4 10h16M8 3v4m8-4v4',15)} Results through ${through}</span>`
const searchIcon = icon('M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0ZM15 15l6 6',20)

const filters = {query:'', hide:false, more:false, region:'', near:false}
function leaderboard(){
 const regions = [...new Set(teams.map(t=>t.conference).filter(Boolean))].sort()
 app.innerHTML = `<section class="hero boardHero">${meta}<h1>National rankings</h1>
 <div class="info"><span><b>${ranked.length}</b> ranked</span><span><b>${provisional.length}</b> provisional</span>${asOf}</div></section>
 <section class="card board">
 <div class="tools">
 <label class="search">${searchIcon}<input id="search" type="search" aria-label="Search teams" placeholder="Search teams…" value="${esc(filters.query)}"></label>
 <select id="region" aria-label="Filter by conference"><option value="">All conferences</option>${regions.map(r=>`<option ${filters.region===r?'selected':''}>${esc(r)}</option>`).join('')}</select>
 <label class="toggle"><input type="checkbox" id="hide" ${filters.hide?'checked':''}>Hide provisional teams</label>
 <button id="options" aria-expanded="false">${icon('M3 7h5m4 0h9M3 17h9m4 0h5M8 5h4v4H8zM12 15h4v4h-4z')} Options</button></div>
 <div id="prefs" hidden><label><input type="checkbox" id="more" ${filters.more?'checked':''}> Advanced stats</label>
 ${last.rank?`<label><input type="checkbox" id="near" ${filters.near?'checked':''}> Within 10 places of ${esc(last.team)}</label>`:''}</div>
 <div id="summary" aria-live="polite"></div>
 <div id="board"></div></section>`
 $('options').onclick = () => {
   $('prefs').hidden = !$('prefs').hidden
   $('options').setAttribute('aria-expanded',String(!$('prefs').hidden))
 }
 if (!last.rank) filters.near=false
 if (filters.near || filters.more) $('options').click()
 function filter(){
   const q = filters.query.trim().toLowerCase()
   const match = t => (!filters.region || filters.region===t.conference) &&
     (!filters.near || (t.rank && Math.abs(t.rank-last.rank)<=10)) &&
     [t.team,t.club_id,t.team_id].some(v=>v.toLowerCase().includes(q))
   const listed = ranked.filter(match)
   const unranked = provisional.filter(match)
   const guests = filters.hide ? [] : unranked
   const hiddenMatches = filters.hide && unranked.length && (q || filters.region)
   const n = listed.length+guests.length
   const active = q || filters.region || filters.near
   $('summary').innerHTML = `<span>${active?`${n} team${n===1?'':'s'} found <button id="clear">Clear filters</button>`:`Ranked after ${minimum} counted games`} · <a href="#method">How it works</a></span>
   <span>W–L–D = wins, losses, draws <span class="desktop"> · Change since ${date(prev(ranked[0])?.date || DATA.through)}</span></span>`
   if (hiddenMatches) {
     const reveal = document.createElement('button')
     reveal.id='reveal'
     reveal.textContent=`Show ${unranked.length} hidden provisional team${unranked.length===1?'':'s'}`
     reveal.onclick=()=>{ $('hide').click(); $('hide').focus() }
     $('summary').append(reveal)
   }
   if ($('clear')) $('clear').onclick = () => { Object.assign(filters,{query:'',region:'',near:false,hide:false}); leaderboard() }
   const more = filters.more
   const head = ['Rank','Team','W–L–D','Counted','Last five','Change','<a href="#method/confidence">Confidence</a>',...(more?['Elo rank','Schedule','80% range','Pts/game']:[]),'']
   function row(t){
     const pts = t.matches.reduce((s,g)=>s+(g.gf>g.ga?3:g.gf===g.ga?1:0),0)
     return `<tr data-team="${t.team_id}" class="${t.rank?'rankedRow':'provisionalRow'} ${favorite===t.cohort_id?'chosen':''}">
       <td class="pos">${t.rank||'<span class="pmark" aria-label="Provisional">P</span>'}</td>
       <td><div class="club">${favoriteButton(t)}<div>${name(t)}<small>${t.rank?esc(t.conference):`Provisional · ${t.games} of ${minimum} games`} ${playing(t)}</small>
       ${t.rank?'':`<span class="gameMeter" aria-hidden="true">${Array.from({length:minimum},(_,i)=>`<i class="${i<t.games?'counted':''}"></i>`).join('')}</span>`}</div></div></td>
       <td class="record">${record(t.matches)}</td><td>${t.games}</td><td>${form(t)}</td><td>${movement(t)}</td><td>${badge(t)}</td>
       ${more?`<td>${t.rank?'#'+t.elo:'—'}</td><td>${t.rank?'#'+t.difficulty:'—'}</td><td>${t.band?.join('–')||'—'}</td><td>${(pts/t.games).toFixed(2)}</td>`:''}
       <td class="chev">${arrow}</td></tr>`
   }
   $('board').innerHTML = n ? table(head,[...guests,...listed].map(row).join(''),more?'standings extra':'standings') :
      (hiddenMatches?'<p class="empty">Only provisional teams match these filters.</p>':'<p class="empty">No matching teams. Try a shorter name or clear the filters.</p>')
   $('board').onclick = e => {
     const button = e.target.closest('[data-fav]')
     if (button) {
       setFavorite(get(button.dataset.fav))
       filter()
       document.querySelector(`[data-fav="${button.dataset.fav}"]`).focus({preventScroll:true})
     } else if (!e.target.closest('a,button') && e.target.closest('[data-team]')) {
       location.hash='team/'+e.target.closest('[data-team]').dataset.team
     }
   }
 }
 $('search').oninput = e => { filters.query=e.target.value; filter() }
 $('region').onchange = e => { filters.region=e.target.value; filter() }
 for (const id of ['hide','near','more']) if ($(id)) $(id).onchange = e => {filters[id]=e.target.checked; filter()}
 filter()
}
function chart(t){
 const points=t.trend.filter(p=>p.rank)
 let i=points.length-1
 const ranks=points.map(p=>p.rank),low=Math.max(1,Math.min(...ranks)-2),high=Math.max(...ranks)+2
 const svg=$('plot'),times=points.map(p=>Date.parse(p.date))
 const w=Math.max(svg.clientWidth,240),h=svg.clientHeight
 const x=k=>times.length===1?w/2:38+(w-64)*(times[k]-times[0])/(times.at(-1)-times[0])
 const y=v=>18+(h-53)*(v-low)/(high-low)
 svg.setAttribute('viewBox',`0 0 ${w} ${h}`)
 const path=points.map((p,k)=>`${x(k)},${y(p.rank)}`).join(' ')
 svg.innerHTML=`<defs><linearGradient id="wash" x2="0" y2="1"><stop stop-color="#31bf88" stop-opacity=".25"/><stop offset="1" stop-color="#31bf88" stop-opacity=".01"/></linearGradient></defs>`+
 [...new Set([low,Math.round((high+low)/2),high])].map(v=>`<path d="M32 ${y(v)} H${w-15}" stroke="#e0eae5"/><text x="1" y="${y(v)+4}">#${v}</text>`).join('')+
 `<polygon points="${x(0)},${h-35} ${path} ${x(points.length-1)},${h-35}" fill="url(#wash)"/><polyline points="${path}" fill="none" stroke="#07836a" stroke-width="2.8"/>`+
 points.map((p,k)=>`<circle cx="${x(k)}" cy="${y(p.rank)}" r="3.6" stroke="#07836a" stroke-width="2" fill="${k===points.length-1?'#07836a':'white'}"/>`).join('')+
 [...new Set(points.length>2?[0,Math.floor(points.length/2),points.length-1]:[0,points.length-1])].map(k=>`<text x="${x(k)}" y="${h-10}" text-anchor="middle">${date(points[k].date)}</text>`).join('')+
 '<circle id="marker" r="7" fill="none" stroke="#083c35" stroke-width="2"/>'
 function show(k){
  i=k
  const p=points[i]
  $('marker').setAttribute('cx',x(i))
  $('marker').setAttribute('cy',y(p.rank))
  $('point').textContent=`${date(p.date)} · #${p.rank} · ${p.games} games · ${p.field} ranked`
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
 const counted = [...t.matches].reverse()
 const excluded = t.omitted.filter(g=>g.played)
 const pending = t.omitted.filter(g=>!g.played)
 function list(games){
   return games.map(g=>{
     const o = get(g.opponent)
     return `<div class="fixture" data-event="${g.event}">
       <div class="when">${date(g.date)}<small>${g.event==='Fest'?'Fest':'League'}</small></div>
       <div>${o?name(o):`<b>${esc(g.opponentName)}</b>`}<small>${o?`${rank(o)} · ${g.site}`:'Excluded · '+esc(g.reason)}</small></div>
       <div class="score">${g.reason?`<a target="_blank" rel="noopener" href="${esc(g.source)}">${g.played?g.gf+'–'+g.ga:'Source'}</a>`:game(g)}</div></div>`
   }).join('')
 }
 return card(`<div class="flex"><h2>Match record</h2>${form(t)}</div>
   <p class="hint">Last five counted results, oldest first. Select any score to check its source.</p>
   <div class="totals"><span><b>${t.played}</b> played</span><span><b>${t.games}</b> counted</span><span><b>${excluded.length}</b> excluded</span></div>
   <p class="hint">${t.games-t.fest} league and ${t.fest} Fest games count. Shootouts don’t change draws.</p>
   ${excluded.length?'<h3 class="spaced">Played but excluded</h3>'+list(excluded):''}
   ${pending.length?`<details><summary>${pending.length} unconfirmed · outside the played total</summary>${list(pending)}</details>`:''}
   <div class="flex spaced"><h3>Counted results</h3>
   <select id="event" aria-label="Filter counted results"><option value="">All games</option><option value="league">League (${t.games-t.fest})</option><option>Fest</option></select></div>
   <div id="matches">${list(counted.slice(0,5))}${counted.length>5?`<details><summary>Show ${counted.length-5} earlier games</summary>${list(counted.slice(5))}</details>`:''}</div>`)
}
function factors(t){
 return [
   ['Counted games',t.games_grade,t.games,`We have ${t.games} qualifying game${t.games===1?'':'s'} to go on.`],
   ['Different opponents',t.opponents_grade,t.distinct_opponents,`The team has faced ${t.distinct_opponents} different opponent${Number(t.distinct_opponents)===1?'':'s'} so far.`],
   ['Links to other regions',t.coverage_grade,null,Number(t.outside_conferences)===0?'The team has yet to face an opponent from another region in a counted game.':'The team has faced opponents from just one other region.'],
   ['Rank stability',t.stability_grade,null,'Changing the weight of a few results can move this team in the table.']
 ]
}
function explanation(t){
 if(t.confidence==='Higher') return 'The team has faced a wide range of opponents, and its position held up well when we changed how much individual games counted.'
 const limits=factors(t).filter(([,v])=>v===t.confidence).map(r=>r[3])
 return limits.join(' ')
}
function checks(t){
 return factors(t).map(([label,value,n])=>`<div class="factor"><span>${label}${n===null?'':' · '+n}</span>${grade(value)}</div>`).join('')
}
function evidence(t){
 return card(`<div class="flex"><h2>Ranking confidence</h2>${badge(t)}</div>
 <p>${explanation(t)}</p>
 <p class="hint">This measures how much evidence we have. A strong team can still have low confidence.</p>
 ${checks(t)}
 ${t.rank?`<p>When we varied the weight of each game, the middle 80% of ranks fell between <b>#${t.band[0]} and #${t.band[1]}</b>. Future ranks may fall outside this range.</p>`:''}
 <a class="more" href="#method/confidence">How we assess confidence →</a>`)
}
function explainConfidence(t){
 const meaning={
   'Higher':'The results give us a strong basis for this ranking.',
   'Moderate':'The rank is a useful guide, but the exact spot could change as we get more results.',
   'Low':'Treat the exact position with caution. More results could change it considerably.',
   'Very low':'There is very little evidence to judge where this team belongs.'
 }
 const dialog=$('confidenceDialog')
 const intro=t.rank?meaning[t.confidence]:
   `This team is provisional. Its results already count. It needs ${remaining(t)}.`
 dialog.innerHTML=`<form method="dialog"><button class="closeDialog" aria-label="Close explanation" autofocus>${icon('M6 6l12 12M6 18L18 6',20)}</button></form>
 <h2 id="confidenceTitle">${esc(t.team)}</h2>
 <div class="gradeTitle">${grade(t.confidence)} Ranking confidence</div>
 <p id="confidenceIntro">${intro} ${explanation(t)}</p>
 <p class="hint">Confidence tells you how much evidence supports a team’s position. Even a strong team can have low confidence.</p>
 ${checks(t)}
 <p class="hint">The lowest of these four checks sets the label. It never changes the team’s score.</p>
 <a class="more" href="#method/confidence">How the checks work →</a>`
 dialog.showModal()
}
app.addEventListener('click',e=>{
 const badgeButton=e.target.closest('[data-confidence]')
 if(badgeButton) explainConfidence(get(badgeButton.dataset.confidence))
})
$('confidenceDialog').addEventListener('click',e=>{
 const dialog=e.currentTarget
 if(e.target.closest('a')) dialog.close()
 else if(e.target===dialog){
   const r=dialog.getBoundingClientRect()
   if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom)dialog.close()
 }
})
function reasons(t){
 const fest=t.matches.filter(g=>g.event==='Fest')
 const diff=t.withoutFest-t.rank
 return card(`<h2>Why this rank?</h2>
 <p class="hint">We combine scores before ranking. Each number below is the team’s place on that measure alone.</p>
 ${[['massey','Scoring margins · 50%','Opponent strength and home field matter. The margin stops counting at five goals.'],
    ['points_rank','Adjusted points · 25%','Taking points against stronger opponents earns more credit.'],
    ['bt','Wins, draws and losses · 25%','Who beat whom, regardless of the scoreline.']].map(([key,title,text])=>`<div class="reason"><strong>#${t[key]}</strong><div><h3>${title}</h3><small>${text}</small></div></div>`).join('')}
 <details><summary>What did Fest change?</summary><p>${fest.length?`Fest record of ${record(fest)} (wins, losses, draws). ${t.withoutFest?`Without this team's Fest games, its position among the same ranked teams would be #${t.withoutFest}. ${diff?'Including them moves it '+(diff>0?'up ':'down ')+Math.abs(diff)+' place'+(Math.abs(diff)===1?'':'s')+'.':'Its position is unchanged.'}`:''}`:'No counted Fest games yet. Other teams’ results still affect this table.'}</p></details>`)
}
function progress(t){
 return card(`<div class="flex"><h2>${remaining(t)}</h2><span class="flag">Provisional</span></div>
 <progress value="${t.games}" max="${minimum}" aria-label="Games toward ranking"></progress>
 <b>${t.games} of ${minimum} qualifying games</b>
 <p>These results already count for both teams. A national rank appears after game ${minimum}.</p>
 ${t.playingUp?`<p><b>Playing up.</b> The club plays league games at ${t.playingUp}. Only verified U13 Homegrown results count here. We linked the entries using the <a href="${esc(t.evidence)}" target="_blank" rel="noopener">club announcement</a>. Individual rosters are unverified.</p>`:''}
 <a class="more" href="#history/${t.team_id}">View game count history →</a>`)
}
function trend(t){
 return card(`<div class="flex"><h2>National rank over time</h2><a href="#history/${t.team_id}">Full history →</a></div>
 <p class="hint">Weekly replay since qualifying. Higher is better. The number of ranked teams can change.</p>
 <svg id="plot" class="chart" role="img" aria-label="Reconstructed weekly ranks. Use the arrows below to inspect each week."></svg>
 <div class="readout"><button id="back" aria-label="Previous rank">‹</button><output id="point"></output><button id="next" aria-label="Next rank">›</button></div>`)
}
function profile(t){
 const stat=(label,value,note)=>`<div><div class="label">${label}</div><strong>${value}</strong><small>${note}</small></div>`
 app.innerHTML=`<div class="trail"><a href="#rankings">← Rankings</a>${asOf}</div>
 <section class="hero profile">
 <div class="flex"><div><div class="kicker">U13 · ${esc(t.conference||'Fest')} · ${DATA.year} cohort ${playing(t)}</div><h1>${esc(t.team)}</h1></div>
 <div class="actions">${favoriteButton(t,true)}<a class="button" href="#compare/${t.team_id}">Compare →</a></div></div>
 <div class="metrics">
 ${stat('National rank',rank(t),t.rank?`Of ${ranked.length} ranked teams`:remaining(t))}
 ${stat('Counted games',t.games,`${t.played} played · ${t.fest} Fest counted`)}
 ${stat('Record',record(t.matches),'Wins · losses · draws')}
 ${t.rank?stat('Weekly change',movement(t),prev(t)?.rank?'Since '+date(prev(t).date):'First ranking'):stat('Opponents',t.distinct_opponents,'Different teams faced')}
 </div></section>
 <div class="grid"><div class="stack">${t.rank?trend(t):progress(t)}${results(t)}</div>
 <div class="stack">${evidence(t)}${t.rank?reasons(t):''}
 ${card(`<h2>Explore another team</h2>${choice(t,'switch','Select team')}<a href="#rankings">See national rankings →</a>`)}</div></div>`
 $('switch').onchange=e=>location.hash='team/'+e.target.value
 const fav=app.querySelector('[data-fav]')
 fav.onclick=()=>{setFavorite(t); profile(t); app.querySelector('[data-fav]').focus({preventScroll:true})}
 const all=$('matches').innerHTML
 $('event').onchange=e=>{
   $('matches').innerHTML=all
   if (!e.target.value) return
   const items=[...$('matches').querySelectorAll('.fixture')].filter(el=>el.dataset.event===e.target.value)
   $('matches').replaceChildren(...(items.length?items:['No counted games in this competition.']))
 }
 if(t.rank) chart(t)
}
function compare(a,b){
 const row=(label,x,y)=>`<tr><td>${label}</td><td>${x}</td><td>${y}</td></tr>`
 const metric=(label,fn)=>row(label,fn(a),fn(b))
 const head=a.matches.filter(g=>g.opponent===b.team_id)
 const common=teams.filter(t=>[a,b].every(r=>r.matches.some(g=>g.opponent===t.team_id)))
 const versus=(r,t)=>r.matches.filter(g=>g.opponent===t.team_id).map(game).join('<br>')
 const titles=['Team',name(a),name(b)]
 const dates=[...new Set([...a.trend,...b.trend].map(p=>p.date))].sort().reverse().slice(0,5)
 const trend=dates.map(d=>metric(date(d),t=>{
   const p=t.trend.find(r=>r.date===d)
   return p?rank(p):'—'
 })).join('')
 app.innerHTML=card(`<h1>Compare teams</h1>
 <div class="pick">${choice(a,'a','First team')}<b>vs</b>${choice(b,'b','Second team')}</div>
 ${table(titles,metric('National rank',rank)+metric('Played / counted',t=>t.played+' / '+t.games)+
 metric('Record (W–L–D)',t=>record(t.matches))+metric('Schedule difficulty',t=>t.rank?'#'+t.difficulty:'—')+
 metric('Confidence',badge)+metric('Last five',form)+
 metric('Goals scored / allowed',t=>['gf','ga'].map(k=>t.matches.reduce((n,g)=>n+g[k],0)).join(' / ')),'compare')}
 <p class="hint">Only counted results enter each record. #1 means the toughest schedule. Form runs from oldest to newest.</p>
 <details><summary>Recent weekly ranks</summary>
 ${table(['Date',name(a),name(b)],trend,'compare')}<p class="hint">Reconstructed from verified results. A dash means no qualifying games.</p></details>
 <h2 class="spaced">Head to head</h2>${head.length?head.map(g=>`<p>${date(g.date)} · ${name(a)} ${game(g)} ${name(b)}</p>`).join(''):'<p>No counted meetings this season.</p>'}
 <h2 class="spaced">Common opponents (${common.length})</h2>
 ${common.length?table(['Opponent',name(a),name(b)],common.map(t=>metric(name(t),r=>versus(r,t))).join(''),'compare'):'<p>These teams have no counted opponents in common.</p>'}`)
 for(const id of ['a','b'])$(id).onchange=()=>{
   let x=$('a').value,y=$('b').value
   if(x===y){x=b.team_id;y=a.team_id}
   location.hash='compare/'+x+'/'+y
 }
}
function historyPage(t){
 app.innerHTML=card(`<div class="flex"><h1>${DATA.year} cohort history</h1>${choice(t,'switch','Select club')}</div>
 <p>${name(t)} · U13 · ${DATA.season} · ${rank(t)} ${playing(t)}</p>
 ${t.saved?.length?`<h2 class="spaced">Saved updates</h2>
 ${table(['Saved (UTC)','Rank','Counted','Played'],[...t.saved].reverse().map(p=>`<tr><td>${p.time}</td><td>${rank(p)}</td><td>${p.games}</td><td>${p.played}</td></tr>`).join(''))}
 <h2 class="spaced">Weekly replay</h2>`:''}
 <p class="hint">Weekly ranks are reconstructed from games through each date. Teams join the numbered field after ${minimum} games. The count resets each season.</p>
 ${table(['Week ending','National rank','Counted','Ranked teams'],[...t.trend].reverse().map(p=>`<tr><td>${date(p.date)}, ${p.date.slice(0,4)}</td><td>${rank(p)}</td><td>${p.games}</td><td>${p.field}</td></tr>`).join(''))}
 <p class="hint">This preview keeps the published snapshots separate. <a href="https://patrickmee.github.io/mls-next-14-ranking/cohort.html" target="_blank" rel="noopener">Original history and downloads</a></p>`)
 $('switch').onchange=e=>location.hash='history/'+e.target.value
}
function method(){
 app.innerHTML=`<article class="card copy"><h1>How it works</h1>
 <p>Independent rankings for the 2014 cohort in MLS NEXT U13 Homegrown. This preview uses results through ${through}.</p>
 <h2>Why does a team have a P?</h2><p>Provisional teams have fewer than ${minimum} counted games this season. Their results count for both sides from day one. After ${minimum} games they get a number. Yellow rows marked P appear above the ranked teams, in alphabetical order. Use “Hide provisional teams” to see only numbered teams.</p>
 <h2>Which games count?</h2><p>Verified U13 Homegrown league and Fest results count equally, even within a conference. Fest is neutral and shootouts are ignored. A team playing up can count its U13 games here. Older age groups, Academy opponents and unverified entries are excluded. A missing score or disputed date stays outside played totals.</p>
 <p>Team profiles show the U13 games in our records. Select a score to open the source. A team may have played additional games outside these records.</p>
 <h2>Why can a team with fewer wins rank higher?</h2><p>Our model accounts for who each team played. We put three measures on the same scale and combine them before ranking eligible teams.</p>
 <p><b>50% · Scoring margins.</b> We adjust for opponent strength and home field. A six-goal win counts like a five-goal win.</p>
 <p><b>25% · Adjusted points per game.</b> Wins earn three points and draws earn one. We adjust the average using opponents’ records against other teams.</p>
 <p><b>25% · Wins, draws and losses.</b> We compare who beat whom, allowing for home field and ignoring goal margins.</p>
 <h2 id="confidence">How much can I trust a rank?</h2><p>Tap a team’s confidence label to see how much evidence we have and what could make its rank change.</p><p>We check the number of games, variety of opponents, links between regions and how much the order changes when we leave out or reweight results. The weakest check sets the confidence grade. It never changes the ranking.</p>
 <p><b>Higher</b> means all four checks are strong. <b>Moderate</b> means there are gaps. <b>Low</b> or <b>Very low</b> means the evidence is thin or the position is sensitive to individual games. Close ranks can change quickly.</p>
 <p>Grades use the full group of teams we track. A team’s 80% range shows the middle 800 of 1,000 trials with different weights on recorded games, numbered among eligible teams. It measures sensitivity to the results available today.</p>
 <h2>What do the extra numbers mean?</h2><p>Change compares consecutive weekly rankings, including teams that just qualified. W–L–D lists wins, losses and draws. The last five counted games run oldest to newest.</p>
 <p>Options shows a separate Elo comparison and schedule difficulty. We average opponent Elo ratings after removing their games against your team. #1 means the toughest schedule. Points per game uses unadjusted results.</p>
 <h2>How do I follow a team?</h2><p>Select a star to save one favorite in this browser. My team opens SVSA until you pick one. Use Compare to see shared opponents and History for weekly positions.</p>
 <p><a href="#rankings">← Back to rankings</a></p></article>`
}
function render(){
 if($('confidenceDialog').open) $('confidenceDialog').close()
 const [view,id,other]=location.hash.slice(1).split('/')
 const page=['team','compare','history','method'].includes(view)?view:'rankings'
 const t=get(id)||(page==='team'?home():last)
 if(page==='team')last=t
 const rival=get(other)
 document.querySelectorAll('nav a').forEach(a=>{
   if(a.hash==='#'+page)a.setAttribute('aria-current','page')
   else a.removeAttribute('aria-current')
 })
 document.title=(page==='team'?t.team:page[0].toUpperCase()+page.slice(1))+' · Homegrown'
 if(page==='team')profile(t)
 if(page==='rankings')leaderboard()
 if(page==='history')historyPage(t)
 if(page==='method')method()
 if(page==='compare')compare(t,rival&&rival!==t?rival:teams.find(r=>r.club_id==='de-anza-force'&&r!==t)||teams.find(r=>r!==t))
 window.scrollTo(0,0)
 if(page==='method'&&id==='confidence')$('confidence').scrollIntoView()
}
window.addEventListener('hashchange',render)
window.addEventListener('resize',()=>{if($('plot'))chart(last)})
render()
