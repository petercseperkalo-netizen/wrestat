const fs=require('fs'),R=require(process.env.RANKINGS_JS||'/mnt/project-files/wrestling-db/rankings/rankings.js');
const rd=f=>fs.readFileSync(f,'utf8').trim().split('\n').map(JSON.parse);
const EX=process.env.EXPORT_DIR?process.env.EXPORT_DIR.replace(/\/?$/,'/'):'/mnt/project-files/wrestling-db/export/';
const OUT=process.env.OUT_DIR?process.env.OUT_DIR.replace(/\/?$/,'/'):'/tmp/proto/';
const P=rd(EX+'placements.jsonl').filter(r=>r.style_group==='olympic'&&!r.is_team&&!/team/i.test(r.weight_label||'')), B=rd(EX+'bouts.jsonl').filter(b=>b.style_group==='olympic');
// a német Wikipédia életrajzaiból vett mérkőzések: a verseny listája nem teljes, veretlenségi sorozatba nem számít
for(const b of B)if(b.source==='dewiki')b.partial=1;
const OLDSRC=new Set(['wikipedia','olympedia','olympic_results_book']);
for(const b of B){if(!OLDSRC.has(b.source))continue;if(b.duration&&b.win_type)b.win_type=b.win_type+' '+b.duration;if(b.a_bad!=null&&b.b_bad!=null)b.cp='H '+b.a_bad+'–'+b.b_bad;else if(b.a_cp!=null&&b.b_cp!=null)b.cp='O '+b.a_cp+'–'+b.b_cp;if(b.judges&&!b.cp)b.cp='J '+b.judges}
const ORD={first:1,second:2,third:3,fourth:4,fifth:5,sixth:6,seventh:7,'1st':1,'2nd':2,'3rd':3,'4th':4,'5th':5,'6th':6};
function nround(x){if(x==null)return x;let r=String(x).trim().toLowerCase();if(!r)return null;
 const M={'round of 64':'r64','round of 32':'r32','1/16 finals':'r32','round of 16':'r16','1/8 finals':'r16','quarterfinals':'qf','quarterfinal':'qf','1/4 finals':'qf','semifinals':'sf','semifinal':'sf','1/2 finals':'sf','final':'final','finals':'final','bronze medal match':'bronze','bronze medal matches':'bronze','qualifications':'qualif','qualification':'qualif'};
 if(M[r])return M[r];let m=/^repechage round (\d+)/.exec(r);if(m)return 'repechage '+m[1];if(/repechage/.test(r))return 'repechage';
 m=/^(first|second|third|fourth|fifth|sixth|seventh|1st|2nd|3rd|4th|5th|6th) round$/.exec(r);if(m)return 'round '+ORD[m[1]];return r}
for(const b of B){if(b.source==='wikipedia')b.round=nround(b.round)}
for(const b of B)if(b.stage==='final')b.round='final'; // „gold”, „finals” stb. is döntő: a lista ugyanazt számolja, mint a kártya
for(const b of B){if(b.a_periods&&b.b_periods){const x=String(b.a_periods).split(',').map(v=>v.trim()),y=String(b.b_periods).split(',').map(v=>v.trim());b.per=x.map((v,i)=>v+'-'+(y[i]??'')).join(', ')}}

const YOUTH=['u23','u20','u18','u17','u16','u15','junior','espoir','cadet'];
const shortW=w=>String(w||'?').replace(/\.0 kg$/,'').replace(/ kg$/,'');
const W=r=>shortW(r.weight_label)+(r.vet_cat?'~'+r.vet_cat:'');
const VA={};for(const r of P)if(r.vet_cat&&r.vet_age)VA[r.vet_cat]=r.vet_age;
const divW=new Map();for(const r of P)if(r.division_id!=null)divW.set(r.division_id,W(r));
const sk=s=>{s=String(s).toLowerCase();return s.includes('greco')?'GR':(s.includes('female')||s.includes('women'))?'WW':'FS'};
const ageCat=a=>YOUTH.includes(a)?'up':a==='senior'?'senior':a==='veteran'?'vet':null;
// merged youth: engine groups by age_group; Peter wants only UP / senior / veteran
const merge=r=>r.age_group==='veteran'?{...r,vet_cat:null}:r;
const PM=P.map(merge), BM=B.map(merge);
const lists={};const AV={};const FULL={};const used=new Set();
const CC=['points','medalTable','worldTitles','titleStreak','careerSpan','olympicLegends','currentForm','versatility','nations'];
const BC=['unbeatenStreak','winRatio','elo','mostWins']; // finalsKing megszűnt (Peter 12-23)
for(const st of ['FS','GR','WW']){
  const rows=PM.filter(r=>sk(r.style)===st), bouts=BM.filter(b=>sk(b.style)===st);
  const cc=R.competitionCards(rows,null,CC,{limit:10});const bc=[];for(const pp of R.boutCards(bouts,BC,{placements:rows})){if(!['senior_world','senior_other','youth','veteran'].includes(pp.list))continue;const k=st+':'+pp.list;AV[k]=AV[k]||{};
   FULL[k]=FULL[k]||{};for(const c in pp.cards){AV[k][c]=pp.cards[c].length;FULL[k][c]=pp.cards[c];pp.cards[c]=pp.cards[c].slice(0,10)}bc.push(pp)}
  for(const p of cc){const k=st+':'+p.list;lists[k]=lists[k]||{};Object.assign(lists[k],p.cards)}
  for(const p of bc){const k=st+':'+p.list;lists[k]=lists[k]||{};Object.assign(lists[k],p.cards)}
}
const slim={};
const slimE=(c,mark)=>e=>{const o={r:e.rank,v:e.value};if(e.person_id!=null&&!String(e.person_id).startsWith('N:')){o.p=e.person_id;if(mark)used.add(e.person_id)}else o.n=e.nation||e.name;
 if(e.golds!=null){o.m=[e.golds,e.silvers,e.bronzes]}else if(e.g!=null)o.m=[e.g,e.s,e.b];
 if(e.from)o.f=e.from;if(e.to)o.t=e.to;if(e.years)o.y=e.years;if(e.bouts)o.bo=e.bouts;if(e.won!=null)o.w=e.won;if(c==='winRatio'){o.w=e.wins;o.l=e.losses;o.ra=e.ratio}if(e.ids)o.ids=e.ids;if(e.finals)o.fi=e.finals;if(e.peak)o.pk=e.peak;if(e.n!=null&&c!=='elo')o.nb=e.n;return o};
for(const k in lists){slim[k]={};for(const c in lists[k])slim[k][c]=lists[k][c].map(slimE(c,true))}

// cross-age careers: world-level medals (level 1-3) in >=2 age categories
const byP=new Map();for(const r of P){if(!byP.has(r.person_id))byP.set(r.person_id,[]);byP.get(r.person_id).push(r)}
const cross=[];
for(const [pid,rs] of byP){const med=rs.filter(r=>r.rank>=1&&r.rank<=3&&r.level<=3&&ageCat(r.age_group));const cats=new Set(med.map(r=>ageCat(r.age_group)));if(cats.size<2)continue;
 const sw=R.leaderboards(rs.map(merge),null);const g=l=>{const x=sw.find(p=>p.list===l);return x&&x.entries[0]?x.entries[0].points:0};
 const fy=c=>Math.min(...med.filter(r=>ageCat(r.age_group)===c).map(r=>r.year));
 cross.push({p:pid,cats:[...cats],sp:g('senior_world'),up:g('youth'),vp:g('veteran'),fu:cats.has('up')?fy('up'):null,fs:cats.has('senior')?fy('senior'):null,fv:cats.has('vet')?fy('vet'):null,st:[...new Set(med.map(r=>sk(r.style)))]})}
cross.sort((a,b)=>b.sp-a.sp||b.up-a.up);
const crossTop=cross.filter(x=>x.cats.includes('up')&&x.cats.includes('senior')).slice(0,40).concat(cross.filter(x=>x.cats.includes('vet')).sort((a,b)=>(b.sp+b.vp)-(a.sp+a.vp)).slice(0,12));
crossTop.forEach(x=>used.add(x.p));
// Hungarians
const hun=[...byP].filter(([p,rs])=>rs.some(r=>r.nation==='HUN'));
const hs=hun.map(([p,rs])=>{const l=R.leaderboards(rs.map(merge),null).find(x=>x.list==='senior_world');return [p,l&&l.entries[0]?l.entries[0].points:0]}).sort((a,b)=>b[1]-a[1]).slice(0,30);
hs.forEach(([p])=>used.add(p));
// nation top lists (senior world-level points) per style
const natTop={};const byNat=new Map();for(const r of PM){if(!r.nation)continue;if(!byNat.has(r.nation))byNat.set(r.nation,[]);byNat.get(r.nation).push(r)}
for(const [n,rs] of byNat){for(const st of ['FS','GR','WW']){const lb=R.leaderboards(rs.filter(r=>sk(r.style)===st&&r.age_group==='senior'),null).find(x=>x.list==='senior_world');if(!lb||!lb.entries.length)continue;
 const lim=n==='HUN'?10:5;(natTop[n]=natTop[n]||{})[st]=lb.entries.slice(0,lim).map(e=>{used.add(e.person_id);return [e.person_id,e.points,e.golds,e.silvers,e.bronzes]})}}
const EM=JSON.parse(fs.readFileSync(OUT+'evmeta.json','utf8'));

// athletes, placements, events
const evRow=r=>[r.event_name,r.date,sk(r.style),r.age_group,r.level,r.continent,...(EM[r.event_id]||['','']),r.age_label||''];
const ev={},ath={},pl=[],mr=[];
// csillagos versenyek: a nem hivatalos korai vb-k és Eb-k, valamint az 1906-os athéni játékok; az adatlapon ezeknek minden helyezése látszik
const starred=(name,level)=>/^unoff\w+ (World|European) Championship$/i.test(name)||(name==='Olympic Games'&&level===6);
const addA=(p,r)=>{if(!ath[p])ath[p]={n:r.name,c:[]};if(r.nation&&!ath[p].c.includes(r.nation))ath[p].c.push(r.nation)};
for(const p of used){const rs=byP.get(p);if(!rs)continue;
 for(const r of rs){addA(p,r);if(!(r.level<=5||r.rank<=3||starred(r.event_name,r.level)))continue;ev[r.event_id]=ev[r.event_id]||evRow(r);pl.push([p,r.event_id,W(r),r.rank,r.nation])}}
for(const r of P){if(!(r.rank>=1&&r.rank<=3)||used.has(r.person_id))continue;addA(r.person_id,r);ev[r.event_id]=ev[r.event_id]||evRow(r);mr.push([r.person_id,r.event_id,W(r),r.rank,r.nation])}
for(const r of P){if((r.level<=4||starred(r.event_name,r.level))&&!ev[r.event_id])ev[r.event_id]=evRow(r)}
for(const b of B){if(!ev[b.event_id])ev[b.event_id]=evRow(b)} // helyezés nélküli, de mérkőzéses versenyek: a kártyák számolják, tehát a listában is látszaniuk kell
for(const r of P){if(ev[r.event_id]&&r.person_id!=null)addA(r.person_id,r)}
const ry={};for(const r of P){if(!ev[r.event_id]||r.person_id==null||used.has(r.person_id))continue;const y=+r.date.slice(0,4);(ry[r.person_id]=ry[r.person_id]||new Set()).add(y)}for(const p in ry)ry[p]=[...ry[p]].sort();
// a nem hivatalos korai vb-k és Eb-k, valamint az 1906-os athéni játékok is szerepeljenek a versenylistában, a „Felnőtt egyéb” között, csillaggal
const evList=Object.keys(ev).map(Number).filter(id=>ev[id][4]<=4||starred(ev[id][0],ev[id][4]));
const NM=[],NI=new Map();const ni=n=>{if(!NI.has(n)){NI.set(n,NM.length);NM.push(n)}return NI.get(n)};
// per-year full results + bouts (lazy files)
const res={},evi={};
for(const r of P){if(!ev[r.event_id])continue;const y=+r.date.slice(0,4),k=r.event_id+'|'+W(r);const Y=(res[y]=res[y]||{});const d=(Y[k]=Y[k]||{r:[],b:[]});d.r.push([r.rank,ath[r.person_id]?r.person_id:r.name,r.nation])}
for(const b of B){if(!ev[b.event_id])continue;const y=+String(b.date).slice(0,4),k=b.event_id+'|'+(divW.get(b.division_id)||(shortW(b.weight_label)+(b.vet_cat?'~'+b.vet_cat:'')));const Y=(res[y]=res[y]||{});const d=(Y[k]=Y[k]||{r:[],b:[]});if(b.partial)d.p=1;
 const sd=(p,n)=>p!=null&&ath[p]?p:n;d.b.push([b.round,sd(b.a_person,b.a_name),b.a_nation,sd(b.b_person,b.b_name),b.b_nation,b.winner,b.a_pts,b.b_pts,b.win_type,b.cp||null,b.per||null,b.bout_id])}
fs.mkdirSync(OUT+'res',{recursive:true});
for(const y in res){for(const k in res[y]){res[y][k].r.sort((a,b)=>(a[0]??999)-(b[0]??999));const e=+k.split('|')[0];evi[e]=evi[e]||[0,0];evi[e][0]++;if(res[y][k].b.length)evi[e][1]=1}
 fs.writeFileSync(OUT+'res/'+y+'.json',JSON.stringify(res[y]))}
// bouts of profile athletes (athlete page)
const bo=[];for(const b of B){if(!(used.has(b.a_person)||used.has(b.b_person)))continue;if(!ev[b.event_id])continue;const ap=b.a_person!=null&&ath[b.a_person]?b.a_person:-ni(b.a_name)-1,bp=b.b_person!=null&&ath[b.b_person]?b.b_person:-ni(b.b_name)-1;bo.push([b.event_id,divW.get(b.division_id)||(shortW(b.weight_label)+(b.vet_cat?'~'+b.vet_cat:'')),b.round,ap,b.a_nation,bp,b.b_nation,b.winner,b.a_pts,b.b_pts,b.win_type,b.cp||null,b.per||null])}
// global stats
const perYear={};for(const r of P)perYear[r.year]=(perYear[r.year]||0)+1;const evYear={};const seen=new Set();for(const r of P){if(seen.has(r.event_id))continue;seen.add(r.event_id);evYear[r.year]=(evYear[r.year]||0)+1}
const stats={perYear,evYear,placements:P.length,athletes:new Set(P.map(r=>r.person_id)).size,events:new Set(P.map(r=>r.event_id)).size,bouts:B.length,years:P.reduce((a,r)=>[Math.min(a[0],r.year),Math.max(a[1],r.year)],[9999,0]),nations:new Set(P.map(r=>r.nation)).size,
 cov:R.boutCoverage(P.filter(r=>r.year>=2017&&r.level<=5),B)};
const by={};for(const b of B){if(!ev[b.event_id])continue;const y=+String(b.date).slice(0,4);for(const p of [b.a_person,b.b_person])if(p!=null&&ath[p]){(by[p]=by[p]||new Set()).add(y)}}for(const p in by)by[p]=[...by[p]].sort();

// year-filterable bout cards: compact bout tables per style
for(const st of ['FS','GR','WW']){const E={},rows=[],seen=new Set();
 for(const b of BM){if(sk(b.style)!==st)continue;if(!R.categorize(b))continue;E[b.event_id]=E[b.event_id]||[b.event_name,b.date.slice(0,10),b.age_group,b.level];
  if(b.a_person!=null)seen.add(b.a_person+'|'+b.event_id);if(b.b_person!=null)seen.add(b.b_person+'|'+b.event_id);
  rows.push([b.event_id,b.date.slice(0,10),b.stage??null,b.round??null,b.round_no??null,b.match_no??null,b.bout_id??null,b.a_person??null,b.b_person??null,b.a_person==null?b.a_name:0,b.b_person==null?b.b_name:0,b.a_nation||0,b.b_nation||0,b.winner||0,b.a_pts??null,b.b_pts??null,b.win_type||0,b.duration_s??null,shortW(b.weight_label),...(b.partial?[1]:[])])}
 const gaps=[];for(const r of PM){if(sk(r.style)!==st||!R.categorize(r)||r.person_id==null)continue;if(seen.has(r.person_id+'|'+r.event_id))continue;E[r.event_id]=E[r.event_id]||[r.event_name,r.date.slice(0,10),r.age_group,r.level];gaps.push([r.person_id,r.event_id,r.rank,shortW(r.weight_label)])}
 fs.writeFileSync(OUT+'res/bb_'+st+'.json',JSON.stringify({E,b:rows,g:gaps}))}

// all-time ranks per style+list (filter independent), international and within nation; only ranks <=100 stored
const RK={};
for(const st of ['FS','GR','WW']){const lbs=R.leaderboards(PM.filter(r=>sk(r.style)===st),null);
 for(const lb of lbs){if(!['senior_world','senior_other','youth','veteran'].includes(lb.list))continue;const es=lb.entries.slice().sort((a,b)=>b.points-a.points);
  let rk=0,pv=null;const natC={},natPrev={},natRk={};
  es.forEach((e,i)=>{if(e.points!==pv){rk=i+1;pv=e.points}const n=(ath[e.person_id]&&ath[e.person_id].c[0])||(e.nations||[])[0]||'';
   natC[n]=(natC[n]||0)+1;if(natPrev[n]!==e.points){natRk[n]=natC[n];natPrev[n]=e.points}const rn=natRk[n];
   if(rk<=100||rn<=100){(RK[e.person_id]=RK[e.person_id]||[]).push([st,lb.list,rk<=100?rk:0,rn<=100?rn:0,n])}})}}
for(const k in slim)for(const c in slim[k])slim[k][c].forEach((o,i)=>{if(o.p!=null&&!ath[o.p]){delete o.p;o.n=lists[k][c][i].name||'?'}}); // adatlap nélküli név ne legyen halott hivatkozás
{const full={};for(const k in FULL){full[k]={};for(const c in FULL[k])full[k][c]=FULL[k][c].map(e=>{const o=slimE(c,false)(e);o.c=(e.nations||[]).filter(Boolean);if(o.p!=null&&!ath[o.p]){delete o.p;o.n=e.name||'?'}return o})}fs.writeFileSync(OUT+'res/boutfull.json',JSON.stringify(full))}
// olimpikonok: tényleges részvétel felnőtt olimpián (helyezés vagy mérkőzés); kvalifikáció, ifjúsági olimpia és az 1906-os, NOB által el nem ismert játékok nem számítanak
const OGE=new Set(P.filter(r=>r.level===1&&r.age_group==='senior'&&r.event_name==='Olympic Games'&&r.year!==1906).map(r=>r.event_id));
const ogS=new Set();for(const r of P)if(OGE.has(r.event_id)&&r.person_id!=null&&ath[r.person_id])ogS.add(r.person_id);
for(const b of B)if(OGE.has(b.event_id))for(const p of [b.a_person,b.b_person])if(p!=null&&ath[p])ogS.add(p);
const og=[...ogS].sort((a,b)=>a-b);
// születési dátum (vagy csak évszám) a felnőtt érmeseknél: a legidősebb / legfiatalabb érmesek kártyához. Ma 18 év alattiaké nem kerül ki.
const bh=[...new Set(P.filter(r=>r.age_hold).map(r=>r.person_id+'|'+r.event_id))]; // kétes eredmények, amelyek az életkor-kártyákon nem számítanak
const LIM=new Date();LIM.setUTCFullYear(LIM.getUTCFullYear()-18);const lim=LIM.toISOString().slice(0,10);const bd={};
for(const r of P)if(r.birth_date&&r.age_group==='senior'&&r.rank>=1&&r.rank<=3&&ath[r.person_id]&&(r.birth_date.length===4?r.birth_date+'-12-31':r.birth_date)<=lim)bd[r.person_id]=r.birth_date;
fs.writeFileSync(OUT+'data.json',JSON.stringify({stats,nm:NM,ath,prof:[...used],ev,evi,pl,mr,by,lists:slim,av:AV,ry,rk:RK,minCard:R.MIN_CARD_ENTRIES,cross:crossTop,hun:hs.map(x=>x[0]),natTop,evList,va:VA,og,bd,bh}));
console.log(Object.keys(ath).length,pl.length,mr.length,bo.length,evList.length,Object.keys(ev).length);
