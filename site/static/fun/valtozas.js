/* Érdekességek: „Így változott a birkózás” kártya (Peter jóváhagyta 2026-12-23).
   IVB.html(hu) adja a kártya HTML-jét; az események a dokumentumon delegáltak, így az oldal újrarajzolása után is működnek.
   A súlycsoportok és a tusarány a Wrestat adatbázisából, a szabályok a kártyán megadott forrásokból. */
{
/* a számok felső határok kg-ban; utolsó tag: 0 = nincs felső határ */
const E={
GR:[["1896",[0]],["1908",[66.6,73,93,0]],["1912",[60,67.5,75,82.5,0]],["1920",[62,67.5,75,82.5,0]],["1924–1928",[58,62,67.5,75,82.5,0]],["1932–1936",[56,61,66,72,79,87,0]]],
FS:[["1904",[47.6,52.1,56.7,61.2,65.2,71.6,0]],["1908",[54,60.3,66.6,73,0]],["1920",[60,67.5,75,82.5,0]],["1924–1936",[56,61,66,72,79,87,0]]],
WW:[["1987–1996",[44,47,50,53,57,61,65,70,75]],["1997–2001",[46,51,56,62,68,75]],["2002–2013",[48,51,55,59,63,67,72]],["2014–2017",[48,53,55,58,60,63,69,75]],["2018–",[50,53,55,57,59,62,65,68,72,76]],["2024, olimpia",[50,53,57,62,68,76]]]};
const M=[["1948–1961",[52,57,62,67,73,79,87,0]],["1962–1968",[52,57,63,70,78,87,97,0]],["1969–1984",[48,52,57,62,68,74,82,90,100,0]],["1985–1996",[48,52,57,62,68,74,82,90,100,130]],["1997–2001",[54,58,63,69,76,85,97,130]],["2002–2013",[55,60,66,74,84,96,120]]];
E.GR.push(...M,["2014–2017",[59,66,71,75,80,85,98,130]],["2018–",[55,60,63,67,72,77,82,87,97,130]],["2024, olimpia",[60,67,77,87,97,130]]);
E.FS.push(...M,["2014–2017",[57,61,65,70,74,86,97,125]],["2018–",[57,61,65,70,74,79,86,92,97,125]],["2024, olimpia",[57,65,74,86,97,125]]);
const T={hu:[["1896",["inf"],"Nincs időkorlát. A Schuhmann–Tsitas döntőt 40 perc után sötétedés miatt félbeszakították, másnap fejezték be."],
["1908",[20],"Szabadfogásban 15 perc."],
["1912",["inf"],"30 perces menetek, számuk nincs korlátozva."],
["1924",[20],"Döntetlen állásnál 6 perc lenti küzdelem. 1932-ben szabadfogásban 15 perc."],
["1953–1956",[6,-3,-3,3],"15 perc, közben mindkét birkózó 3 percre lentre kerül."],
["1957–1961",[6,-2,-2,2],"12 perc. Később 3 + 3 + 3 + 3 perces felosztásban."],
["1961/62-től",[5,5],"Megszűnik a kötelező lenti rész."],
["1968–1980",[3,3,3],"Kilenc perc, a menetek között egy perc szünet."],
["1981–1988",[3,3],"Hat perc."],
["1989–1997",[5],"Egyetlen ötperces menet, szükség esetén hosszabbítással."],
["1998–2004",[3,3],"Szükség esetén 3 perc hosszabbítás."],
["2005–2013",[2,2,2],"Két megnyert menet kell a győzelemhez, a pontok menetenként nulláról indulnak. Kötöttfogásban a menet végén lenti helyzet is volt, ennek hossza változott."],
["2013-tól",[3,3],"A két menet pontjai összeadódnak, köztük 30 másodperc szünet."]],
en:[["1896",["inf"],"No time limit. The Schuhmann–Tsitas final was stopped by darkness after 40 minutes and finished the next day."],
["1908",[20],"15 minutes in freestyle."],
["1912",["inf"],"30-minute rounds, with no limit on their number."],
["1924",[20],"If level, 6 more minutes of ground wrestling. In 1932, 15 minutes in freestyle."],
["1953–1956",[6,-3,-3,3],"15 minutes, with each wrestler spending 3 minutes underneath in par terre."],
["1957–1961",[6,-2,-2,2],"12 minutes. Later divided 3 + 3 + 3 + 3."],
["From 1961/62",[5,5],"Compulsory par terre is dropped."],
["1968–1980",[3,3,3],"Nine minutes, with a one-minute break between periods."],
["1981–1988",[3,3],"Six minutes."],
["1989–1997",[5],"A single five-minute period, with overtime if needed."],
["1998–2004",[3,3],"3 minutes of overtime if needed."],
["2005–2013",[2,2,2],"Two periods had to be won, and each started again from zero. Greco-Roman periods also ended in par terre, for a length that changed over the years."],
["Since 2013",[3,3],"Points from both periods are added together, with a 30-second break between them."]]};
const F=[[1908,69],[1932,43],[1936,55],[1948,44],[1952,35],[1956,36],[1960,38],[1964,24],[1968,32],[1976,34],[1980,35],[1984,18],[1988,18],[1992,9],[1996,6],[2000,5],[2004,4],[2008,6],[2012,2],[2016,5],[2020,4],[2024,4]];
const O="https://www.olympedia.org/",BL="https://www.ail-lutte.com/document-download/5fd9ec6099108_RetrospectivedelaLuttenumro7.pdf",UW="https://content.usawmembership.com/articles/",RB="https://cdn.uww.org/2026-01/wrestling_rules.pdf";
const HU="https://uww.org/about-uww/history-wrestling-uww",F75="https://jerzylipski.pl/wp-content/uploads/2020/06/HF01-75-lecie-FILA-ang-2.pdf",N14="https://uww.org/article/top-five-stories-2014-no1-united-world-wrestling-formed-federation-overhauled";
const L={hu:[["1921","Megalakul a nemzetközi szövetség","A lausanne-i olimpiai kongresszuson létrejön a birkózók önálló szövetsége, az IAWF, a mai UWW elődje. Addig a birkózás és a súlyemelés közös szervezethez tartozott. Az 1904 és 1920 közötti világbajnokságok nem számítanak hivatalosnak, az első hivatalos az 1921-es helsinki. Az Európa-bajnokságoknál később van a határ: ott az 1925-ös milánói az első hivatalos. A korábbi vb-ket és Eb-ket az oldalon csillag (*) jelöli.",[["UWW, a szövetség története",HU],["Olympedia, UWW",O+"organizations/124"],["FILA, 75 Years (PDF, 70 MB)",F75],["UWW eredménytár",""]]],
["1928","Büntetik, aki nem tussal nyer","Kötöttfogásban bevezetik a hibapontot: a pontozásos győzelem is egy rossz pont, öt után kiesés. 1932-ben a német Ehrl veretlen maradt, még a későbbi bajnok Gozzit is legyőzte, de mivel mindig csak pontozással nyert, kiesett, és ezüstérmes lett.",[["Olympedia, 1928",O+"editions/9/sports/WRE"],["Olympedia, 1932",O+"results/122039"]]],
["1960","Döntetlen és pontozott fogások","Az olimpián megjelenik a döntetlen, mindkét félnek két hibaponttal. Adatbázisunkban 61 ilyen meccs van 1960-ból, 86 pedig 1964-ből. Ugyanekkortól a fogások 1, 2 vagy 3 pontot érnek.",[["Olympedia, 1960",O+"editions/15/sports/WRE"],["G. Ballery, AIL",BL]]],
["1978","Négypontos dobás, piros zóna","A nagy ívű dobás 4 pontot ér, 1986-tól ötöt. A szőnyeg szélén egyméteres piros sáv jelöli a passzivitási zónát.",[["G. Ballery, AIL",BL]]],
["1985","Felső határ a nehézsúlyban","130 kg lesz a plafon. Előtte bárki indulhatott: az amerikai Chris Taylor 1972-ben több mint 182 kilósan lett olimpiai érmes.",[["Olympedia, 1988",O+"editions/22/sports/WRE"],["Wrestat adatbázis",""]]],
["1987, 2004","Nők a szőnyegen","1987-ben rendezik az első női világbajnokságot, 2004-ben a női birkózás az olimpiára is felkerül. A férfiaknál ezért nyolcról hétre csökken a súlycsoportok száma.",[["Olympedia, 2004",O+"editions/26/sports/WRE"],["USA Wrestling / FILA",UW+"4179"]]],
["2005","Menetgyőzelem és golyóhúzás","Három kétperces menetből kettőt kell nyerni. A pont nélküli menetet kapaszkodás dönti el, a kedvezményezettet sorsolják. 2008-ban a bíró már egy fekete zsákból húz piros vagy kék golyót.",[["FILA-kongresszus, 2004",UW+"10529"],["TheMat, 2008","https://www.themat.com/news/2008/march/01/pan-am-notes--asgari-builds-sp-18185"]]],
["2013","Hét hónap az olimpiáért","Februárban a NOB vezetése kivenné a birkózást a programból. Májusban új szabályok jönnek: összesített pontszám, a sorsolásos kapaszkodás eltörlése, a lehozás egy helyett két pontot ér. Szeptemberben a birkózás visszakapja a helyét.",[["UWW","https://cms.uww.org/article/wrestling-introduces-new-weight-categories-gender-equity-and-ranking-series"],["USA Wrestling",UW+"26490"]]],
["2014","A FILA új neve: United World Wrestling","A taskenti kongresszus egyhangúlag megszavazza az új nevet, és több mint ötven év után eltűnik a FILA rövidítés. A szabályokon ez nem változtat, a szövetség viszont új névvel és arculattal folytatja az olimpiai program körüli küzdelem után.",[["UWW, 2014",N14]]],
["2018","Tíz súlycsoport","A világbajnokságon fogásnemenként nyolc helyett tíz súlycsoport van, és egy súlycsoport két napig tart.",[["UWW","https://cms.uww.org/article/wrestling-introduces-new-weight-categories-gender-equity-and-ranking-series"]]],
["2026","Aki először szerez pontot","Kötöttfogásban 1–1-nél már az első pont szerzője nyer, nem az utolsóé. A 2025-ös Európa-bajnokságon próbálták ki, mert a régi szabály a meccs elején passzivitásra ösztönözhetett.",[["UWW, 2025","https://uww.org/article/uww-test-new-greco-rule-2025-european-championships"],["UWW szabálykönyv, 2026",RB]]]],
en:[["1921","An international federation is founded","The Olympic Congress in Lausanne creates a separate federation for wrestling, the IAWF, forerunner of today's UWW. Until then wrestling and weightlifting shared one body. The World Championships held between 1904 and 1920 do not count as official; the first official ones were in Helsinki in 1921. For the European Championships the line comes later, with Milan in 1925 as the first official edition. Earlier World and European Championships are marked with an asterisk (*) on this site.",[["UWW, federation history",HU],["Olympedia, UWW",O+"organizations/124"],["FILA, 75 Years (PDF, 70 MB)",F75],["UWW results database",""]]],
["1928","A penalty for not winning by fall","Greco-Roman introduces bad points: even a win on points costs one, and five put you out. In 1932 Germany's Ehrl stayed unbeaten and even defeated Gozzi, the eventual champion, but because he only ever won on points he was eliminated and took silver.",[["Olympedia, 1928",O+"editions/9/sports/WRE"],["Olympedia, 1932",O+"results/122039"]]],
["1960","Draws, and points for holds","The draw appears at the Olympics, costing each wrestler two bad points. Our database has 61 of them from 1960 and 86 from 1964. From about the same time, holds score 1, 2 or 3 points.",[["Olympedia, 1960",O+"editions/15/sports/WRE"],["G. Ballery, AIL",BL]]],
["1978","Four-point throws and a red zone","A grand amplitude throw is worth 4 points, and 5 from 1986. A one-metre red band near the edge of the mat marks the passivity zone.",[["G. Ballery, AIL",BL]]],
["1985","A ceiling for the heavyweights","The limit is set at 130 kg. Until then anyone could enter: the American Chris Taylor weighed over 182 kg when he won an Olympic medal in 1972.",[["Olympedia, 1988",O+"editions/22/sports/WRE"],["Wrestat database",""]]],
["1987, 2004","Women on the mat","The first women's World Championships are held in 1987, and women's wrestling joins the Olympics in 2004. To make room, the men go from eight weight classes to seven.",[["Olympedia, 2004",O+"editions/26/sports/WRE"],["USA Wrestling / FILA",UW+"4179"]]],
["2005","Winning periods and drawing balls","Two of three two-minute periods must be won. A scoreless period is settled by a clinch, with the advantage decided by lot. In 2008 the referee is pulling a red or blue ball out of a black bag.",[["FILA Congress, 2004",UW+"10529"],["TheMat, 2008","https://www.themat.com/news/2008/march/01/pan-am-notes--asgari-builds-sp-18185"]]],
["2013","Seven months to save an Olympic sport","In February the IOC leadership recommends dropping wrestling. New rules follow in May: cumulative scoring, no more clinch by lot, and two points for a takedown instead of one. In September wrestling wins back its place.",[["UWW","https://cms.uww.org/article/wrestling-introduces-new-weight-categories-gender-equity-and-ranking-series"],["USA Wrestling",UW+"26490"]]],
["2014","FILA becomes United World Wrestling","The congress in Tashkent approves the new name unanimously, and the acronym FILA disappears after more than fifty years. The rules stay the same, but the federation carries on with a new name and look after the fight over the Olympic programme.",[["UWW, 2014",N14]]],
["2018","Ten weight classes","The World Championships go from eight to ten classes per style, and each class is spread over two days.",[["UWW","https://cms.uww.org/article/wrestling-introduces-new-weight-categories-gender-equity-and-ranking-series"]]],
["2026","First to score","In Greco-Roman, a 1–1 bout now goes to whoever scored first, not last. It was tested at the 2025 European Championships because the old rule could encourage passivity early in a bout.",[["UWW, 2025","https://uww.org/article/uww-test-new-greco-rule-2025-european-championships"],["UWW rulebook, 2026",RB]]]]};
const PL="https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0282952";
const ln=([t,u])=>u?`<a href="${u}" target="_blank" rel="noopener">${t}</a>`:t;
const X={hu:{
 title:"Így változott a birkózás",lead:"1912-ben az olimpián Klein és Asikainen 11 órán át birkózott, mert nem volt időkorlát. Ma hat perc után mindenképp vége. Közben átrajzolták a súlycsoportokat, a pontozást, és a tus szinte eltűnt a férfiaknál.",
 h1:"Melyik súlycsoportban indultál volna?",s1:"Állítsd be a testsúlyt, és minden korszakban kékkel látszik, hova sorolták volna.",kg:"Testsúly",N:{GR:"Kötöttfogás",FS:"Szabadfogás",WW:"Női"},
 none:"nincs ilyen súlycsoport",free:"nincs súlycsoport",oly:"2024, olimpia",
 nW:"A női birkózásnak 1987 óta van világbajnoksága, 2004 óta szerepel az olimpián. A 2004–2012-es olimpiákon a hét súlycsoportból csak négyben (48, 55, 63, 72 kg) rendeztek versenyt.",
 nM:"1936-ig az olimpiák, 1948-tól az olimpiák és a világbajnokságok súlycsoportjai a Wrestat adatbázisából. 2016 óta az olimpián hat súlycsoport van, a világbajnokságon nyolc, majd tíz.",
 h2:"Meddig tartott egy meccs?",s2:"A rendes mérkőzésidő percben. Egy téglalap egy menet vagy szakasz.",k1:"állásból induló küzdelem",k2:"kötelező lenti helyzet",
 n2:"Az évszámoknál a források egy-két évvel eltérhetnek egymástól. Ahol lehetett, a saját mérkőzésidőinkkel ellenőriztük: 1972-ben, 1976-ban és 1980-ban az olimpián még 8 perc 50 másodperc körüli meccsek is voltak, 1984-ben már egyik sem ment 6 perc fölé.",
 h3:"Hová tűnt a tus?",s3:"A tussal végződő meccsek aránya az olimpiák férfi mezőnyében, százalékban, a Wrestat mérkőzésadataiból.",fa:"A tusok aránya: ",
 n3:"A nőknél a tus gyakoribb maradt: 2004-ben 22%, 2024-ben 17%. Kimaradt 1896 és 1904 (kevés meccs, illetve szinte csak amerikai indulók), valamint 1912–1928 és 1972, mert ezeknél a győzelem módja nagyrészt hiányzik az adatbázisból.",
 h4:"Fontos változások",src:"Forrás",h5:"Források és bizonytalan pontok",
 S:[`Mérkőzésidők: ${ln(["Olympedia",O+"sports/WRE"])} (1896–1932), ${ln(["Georges Ballery visszatekintése",BL])} (francia válogatottak egyesülete), ${ln(["PLOS ONE, 2023",PL])}, ${ln(["UWW szabálykönyv, 2026",RB])}.`,
 "Ballery maga is jelzi, hogy az évszámai egy-két évet tévedhetnek. Az 1953-as, 1960-as, 1978-as és 1986-os pontozási és szőnyegváltozásra csak ő a forrás.",
 "1968–1980: a PLOS ONE szerint a kilencperces meccs 1969-ben jött és 1977-ig tartott. A saját olimpiai időadataink Balleryt támasztják alá (1968–1980), ezért az ő éveit használjuk.",
 "Az ötperces menet végét a PLOS ONE 1997-re, Ballery 1996-ra teszi. A PLOS ONE évét írtuk ki, saját adatunk erre az időszakra nincs.",
 "A szövetség alapításának helyszíne az UWW és az Olympedia szerint Lausanne, az angol Wikipédia szerint Stockholm. Az 1911-es, 1921-es és 1924-es Európa-bajnokságot az angol Wikipédia hivatalosnak írja, mi az UWW eredménytárát követjük.",
 "Az 1913-as mérkőzésidőről ellentmondanak a források, ezért kimaradt. Az 1920-as olimpián menet közben változtattak az időn, ez is kimaradt.",
 "A Klein–Asikainen meccs hossza az Olympedia szövege szerint 11 óra, az eredménysorában 11:40 szerepel."]},
en:{
 title:"How wrestling changed",lead:"At the 1912 Olympics, Klein and Asikainen wrestled for 11 hours because there was no time limit. Today it is over after six minutes, whatever happens. Along the way the weight classes and the scoring were redrawn, and the fall all but vanished from men's wrestling.",
 h1:"Which class would you have wrestled in?",s1:"Set a body weight, and the blue block shows where it would have placed you in each era.",kg:"Body weight",N:{GR:"Greco-Roman",FS:"Freestyle",WW:"Women"},
 none:"no such class",free:"no classes",oly:"2024 Olympics",
 nW:"Women have had World Championships since 1987 and Olympic wrestling since 2004. At the 2004–2012 Games only four of the seven classes (48, 55, 63, 72 kg) were contested.",
 nM:"Classes at the Olympics up to 1936, and at the Olympics and World Championships from 1948, from the Wrestat database. Since 2016 the Olympics have had six classes, and the World Championships eight, then ten.",
 h2:"How long did a bout last?",s2:"Regular bout time in minutes. Each block is one period or phase.",k1:"wrestling from standing",k2:"compulsory par terre",
 n2:"Sources can differ by a year or two on the dates. Where possible we checked them against our own bout times: at the 1972, 1976 and 1980 Olympics some bouts still ran to about 8 minutes 50 seconds, while in 1984 none went past 6 minutes.",
 h3:"Where did the fall go?",s3:"Share of men's Olympic bouts won by fall, in per cent, from Wrestat bout data.",fa:"Share of falls: ",
 n3:"Falls stayed more common among women: 22% in 2004 and 17% in 2024. Left out: 1896 and 1904 (few bouts, and almost only American entrants, respectively), and 1912–1928 and 1972, where the database mostly lacks the type of victory.",
 h4:"Key changes",src:"Source",h5:"Sources and open questions",
 S:[`Bout times: ${ln(["Olympedia",O+"sports/WRE"])} (1896–1932), ${ln(["Georges Ballery's retrospective",BL])} (French internationals' association), ${ln(["PLOS ONE, 2023",PL])}, ${ln(["UWW rulebook, 2026",RB])}.`,
 "Ballery himself notes that his dates may be a year or two out. He is our only source for the 1953, 1960, 1978 and 1986 changes to scoring and the mat.",
 "1968–1980: PLOS ONE dates the nine-minute bout from 1969 to 1977. Our own Olympic bout times support Ballery (1968–1980), so we use his years.",
 "PLOS ONE puts the end of the five-minute period in 1997, Ballery in 1996. We show the PLOS ONE year, as we have no data of our own for that time.",
 "UWW and Olympedia say the federation was founded in Lausanne, English Wikipedia says Stockholm. English Wikipedia also lists the 1911, 1921 and 1924 European Championships as official; we follow the UWW results database.",
 "Sources contradict each other on bout length in 1913, so it is left out. At the 1920 Olympics the times were changed during the event, so that is left out too.",
 "Olympedia's text gives the Klein–Asikainen bout as 11 hours, while its result line says 11:40."]}};
const A=40,B=140,p=x=>(x-A)/(B-A)*100;let st="GR",w=74,lang="hu";
function rows(){const t=X[lang],h=x=>lang==="hu"?String(x).replace(".",","):String(x);
 return E[st].map(([y,c])=>{const i=c.findIndex(x=>!x||w<=x);
  const seg=c.map((x,j)=>`<i class="${j===i?"on":""}" style="width:${p(x||B)-(j?p(c[j-1]):0)}%"></i>`).join("");
  const r=i<0?t.none:c.length===1?t.free:c[i]?`–${h(c[i])} kg`:`+${h(c[i-1])} kg`;
  return `<div class="er${i<0||c.length===1?" no":""}"><b>${y.includes("olimpia")?t.oly:y}</b><div class="tr">${seg}<u style="left:${p(w)}%"></u></div><span>${r}</span></div>`}).join("")
  +`<div class="er x"><b></b><div class="ax">${[60,80,100,120].map(x=>`<span style="left:${p(x)}%">${x} kg</span>`).join("")}</div><span></span></div>`}
const seg=()=>Object.entries(X[lang].N).map(([k,n])=>`<button type="button" data-ivb="${k}" aria-pressed="${k===st}">${n}</button>`).join("");
const note=()=>st==="WW"?X[lang].nW:X[lang].nM;
window.IVB={html(hu){lang=hu?"hu":"en";const t=X[lang];
 return `<article class="funcard ivb"><header><h2>${t.title}</h2><p>${t.lead}</p></header>
<section><h3 class="t">${t.h1}</h3><p class="sub">${t.s1}</p>
<div class="ctl"><div class="seg" id="ivbS">${seg()}</div><label class="sl"><span>${t.kg}</span><input type="range" id="ivbK" min="41" max="139" value="${w}"><output id="ivbO" for="ivbK">${w} kg</output></label></div>
<div class="rows" id="ivbR">${rows()}</div><p class="nt" id="ivbN">${note()}</p></section>
<section><h3 class="t">${t.h2}</h3><p class="sub">${t.s2}</p>
<div class="key"><span><i style="background:var(--acc)"></i>${t.k1}</span><span><i style="background:#0b7f8a"></i>${t.k2}</span></div>
<div class="bt">${T[lang].map(([y,s,d])=>`<div class="br"><b>${y}</b><div class="ps">${s.map(x=>x==="inf"?`<i class="inf" style="width:100%"></i>`:`<i class="${x<0?"g":""}" style="width:${Math.abs(x)*5}%">${Math.abs(x)}</i>`).join("")}</div><small>${d}</small></div>`).join("")}</div><p class="nt">${t.n2}</p></section>
<section><h3 class="t">${t.h3}</h3><p class="sub">${t.s3}</p>
<div class="fc" role="img" aria-label="${t.fa}${F.map(([y,v])=>y+": "+v+"%").join(", ")}">${F.map(([y,v])=>`<div title="${y}: ${v}%"><b>${v}</b><i style="height:${v*1.25}%"></i></div>`).join("")}</div>
<div class="fx" aria-hidden="true">${F.map(([y])=>`<span><s>${String(y).slice(0,2)}</s>${String(y).slice(2)}</span>`).join("")}</div><p class="nt">${t.n3}</p></section>
<section><h3 class="t">${t.h4}</h3><ol class="tl">${L[lang].map(([y,a,b,s])=>`<li><div class="y">${y}</div><div><h3>${a}</h3><p>${b}</p><p class="s">${t.src}: ${s.map(ln).join(" · ")}</p></div></li>`).join("")}</ol></section>
<details><summary>${t.h5}</summary><ul class="nt">${t.S.map(x=>`<li>${x}</li>`).join("")}</ul></details></article>`}};
const $=i=>document.getElementById(i);
const upd=()=>{$("ivbR").innerHTML=rows();$("ivbO").textContent=w+" kg";$("ivbN").textContent=note()};
document.addEventListener("input",e=>{if(e.target.id==="ivbK"){w=+e.target.value;upd()}});
document.addEventListener("click",e=>{const b=e.target.closest&&e.target.closest("[data-ivb]");if(!b)return;st=b.dataset.ivb;document.querySelectorAll("[data-ivb]").forEach(x=>x.setAttribute("aria-pressed",x.dataset.ivb===st));upd()});
document.head.insertAdjacentHTML("beforeend",`<style>.ivb section{margin-top:34px;padding-top:26px;border-top:1px solid var(--line)}
.ivb section h3.t{font-size:clamp(21px,3.2vw,28px)}
.ivb .sub{color:var(--mute);margin:6px 0 16px;max-width:70ch;font-size:16px}
.ivb .nt{font-size:14px;color:var(--mute);margin:14px 0 0;max-width:76ch}
.ivb a{text-underline-offset:3px;text-decoration-color:var(--acc)}
.ivb .ctl{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;margin-bottom:16px}
.ivb .seg{display:flex;flex-wrap:wrap;gap:6px}
.ivb .seg button{font:600 15px var(--body);color:var(--ink);border:1.5px solid var(--line);background:#fff;border-radius:999px;padding:8px 14px;min-height:44px;cursor:pointer}
.ivb .seg button[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
.ivb .sl{flex:1 1 280px;display:flex;align-items:center;gap:14px}
.ivb .sl input{flex:1;height:44px;accent-color:var(--acc)}
.ivb .sl output{font-weight:900;font-size:28px;white-space:nowrap;width:4.2em;text-align:right}
.ivb .rows{display:grid;gap:7px}
.ivb .er{display:grid;grid-template-columns:128px minmax(0,1fr) 118px;gap:12px;align-items:center}
.ivb .er b{font-weight:600;font-size:15px}
.ivb .er>span:last-child{font-weight:800;font-size:15px}
.ivb .er.no>span:last-child{font-weight:400;color:var(--mute);font-size:14px;line-height:1.2}
.ivb .tr{display:flex;height:26px;position:relative}
.ivb .tr i{background:var(--bg2);display:block;flex:none;border-right:2px solid var(--card)}.ivb .tr i:first-child{border-radius:6px 0 0 6px}.ivb .tr i:last-of-type{border-radius:0 6px 6px 0}.ivb .tr i.on{background:var(--acc)}
.ivb .tr u{position:absolute;top:-4px;bottom:-4px;width:2px;margin-left:-1px;background:var(--ink)}
.ivb .ax{position:relative;height:20px;font-size:13px;color:var(--mute)}.ivb .ax span{position:absolute;transform:translateX(-50%)}
.ivb .bt{display:grid;gap:12px}
.ivb .br{display:grid;grid-template-columns:128px minmax(0,1fr);gap:4px 12px;align-items:center}
.ivb .br b{font-weight:600;font-size:15px}
.ivb .br .ps{display:flex;gap:3px;height:28px}
.ivb .ps i{background:var(--acc);border-radius:4px;color:#fff;font:600 13px/28px var(--body);text-align:center;overflow:hidden}
.ivb .ps i.g{background:#0b7f8a}
.ivb .ps i.inf{background:linear-gradient(90deg,var(--acc),#1f6fd100)}
.ivb .br small{grid-column:2;font-size:14px;color:var(--mute);line-height:1.4}
.ivb .key{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;color:var(--mute);margin-bottom:14px}.ivb .key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.ivb .fc{display:flex;align-items:flex-end;gap:4px;height:230px;border-bottom:1.5px solid var(--ink)}
.ivb .fc div{flex:1;display:flex;flex-direction:column;justify-content:flex-end;height:100%;text-align:center;font:800 14px/1.3 var(--body)}
.ivb .fc div i{background:var(--acc);border-radius:4px 4px 0 0;display:block}
.ivb .fx{display:flex;gap:4px;font-size:13px;color:var(--mute);margin-top:4px}.ivb .fx span{flex:1;text-align:center}
.ivb .tl{list-style:none;margin:20px 0 0;padding:0}
.ivb .tl li{display:grid;grid-template-columns:104px minmax(0,1fr);gap:16px;padding:16px 0;border-top:1px solid var(--line)}
.ivb .tl li:first-child{border:0;padding-top:0}
.ivb .tl .y{font-weight:900;font-size:26px;line-height:1.1;color:var(--acc)}
.ivb .tl h3{font-size:18px;font-weight:800}.ivb .tl p{margin:4px 0 0;max-width:68ch}.ivb .tl .s{font-size:14px;color:var(--mute)}
.ivb details{margin-top:34px;border-top:1px solid var(--line);padding-top:16px}.ivb summary{font-weight:800;cursor:pointer;min-height:44px;display:flex;align-items:center}
.ivb details li{margin:6px 0}
@media(max-width:640px){
 .ivb .er{grid-template-columns:minmax(0,1fr) auto;gap:3px 10px}.ivb .er .tr,.ivb .er .ax{grid-column:1/-1;grid-row:2}.ivb .er.x b,.ivb .er.x>span:last-child{display:none}.ivb .rows{gap:13px}
 .ivb .sl output{width:auto;font-size:24px}
 .ivb .br{grid-template-columns:minmax(0,1fr)}.ivb .br small{grid-column:1}
 .ivb .fc,.ivb .fx{gap:2px}.ivb .fc div{font-size:12px}.ivb .fc div:nth-child(even) b{visibility:hidden}.ivb .fx span{font-size:12px}.ivb .fx span:nth-child(even){visibility:hidden}
 .ivb .tl li{grid-template-columns:minmax(0,1fr);gap:4px}
}
.ivb .fx s{text-decoration:none}@media(max-width:640px){.ivb .fx s{display:none}.ivb .fx span::before{content:"’"}}</style>`);
}
