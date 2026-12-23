"""Forrással igazolt, kétszer szereplő versenyek összevonása (Peter 2026-12-23: „ha egy verseny kétszer szerepel, akkor javítsd”).
A másolat event.duplicate_of-ot kap, mérkőzései és hiányzó helyezései átkerülnek a megmaradó versenyhez; minden lépés a change_log-ban. Használat: fix.py DB"""
import sqlite3,sys,datetime,difflib,unicodedata,re,collections
c=sqlite3.connect(sys.argv[1]);at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ");N=" [Peter 2026-12-23: kétszer szereplő verseny javítása]"
q=lambda s,*a:c.execute(s,a).fetchall()
log=lambda t,i,f,o,n:c.execute("insert into change_log(at,tbl,row_id,field,old,new,source_id) values(?,?,?,?,?,?,1)",(at,t,i,f,None if o is None else str(o),str(n)+N))
def upd(t,i,f,n):
    o=q(f"select {f} from {t} where id=?",i)[0][0]
    if o!=n: c.execute(f"update {t} set {f}=? where id=?",(n,i));log(t,i,f,o,n)
# megmaradó, másolat, átveendő helyezések ("all": minden hiányzó; "5+": csak az 5. helytől; None: semmi), a megmaradó verseny javított mezői, indok
PAIRS=[(3445,4128,"all",{},"a 2018-as eredménykönyv (felucha.com) minden helyezése ezzel egyezik"),
(3443,4130,"all",{},"mint fent"),(3444,4129,"all",{},"mint fent"),
(395,396,None,{},"a résztvevők ismert születési dátumai szerint U18-as verseny"),(393,394,None,{},"mint fent"),
(1296,1320,None,{},"a „Juniors” lista tagjai közt 26–40 évesek is vannak"),
(4584,4585,None,{},"UWW eredménykönyv: egyetlen acapulcói verseny, 2024-03-02/03"),
(1844,1853,None,{},"themat.com: a verseny 2010-03-05–07-én volt"),
(3599,5471,None,{"date":"2019-10-24"},"uww.org, 2019-10-22: a hétvégén következik"),
(4189,5514,None,{"date":"2022-01-29"},"en.wikipedia: 2022-01-29/30"),
(3476,5419,None,{"date":"2018-05-04"},"lada.kz: május 4-én kezdődik"),
(3356,5125,None,{"date":"2018-09-29","city":"Mladenovac"},"UWW Arena, 2018-09-28-án létrehozott eredménylap"),
(3160,5402,None,{},"en.wikipedia: 2017-09-24–26"),(3162,5401,None,{},"mint fent"),(3161,5400,None,{},"mint fent"),
(3583,3585,"5+",{},"themat.com: az elődöntős vesztesek a 3. helyért mérkőztek"),
(661,683,"all",{},"1991-ben nem volt Nemzetközösségi Játékok; Dunedin: Commonwealth-bajnokság (en.wikipedia)"),
(3891,5164,None,{},"ugyanaz a moszkvai Alrosa-kupa (2021-12-02); a másolat a hiányzó 74 kg-os döntő")]
pm=dict(q("select athlete_id,person_id from person_map"));P=lambda a:pm.get(a,a)
nk=lambda s:" ".join(sorted(re.findall("[a-z]+",unicodedata.normalize("NFKD",(s or "").lower().replace("ý","y").replace("ı","i")).encode("ascii","ignore").decode())))
def sim(x,y):
    a,b=nk(x),nk(y);A,B=a.split(),b.split()
    if not A or not B: return 0
    m=min(A,B,key=len);o=B if m is A else A
    return max(difflib.SequenceMatcher(None,a,b).ratio(),sum(max(difflib.SequenceMatcher(None,t,u).ratio() for u in o) for t in m)/len(m)-.05)
name=lambda a:q("select display_name from athlete where id=?",a)[0][0]
def pl(e): return q("select p.id,cast(v.weight_kg as int),p.rank,p.athlete_id,p.nation,v.id,v.is_team,p.source_id,p.confirmed,v.weight_label from placement p join division v on v.id=p.division_id where v.event_id=? order by 2,3",e)
st=collections.Counter()
for i, in q("select id from division where event_id=3891 and weight_kg=740"): upd("division",i,"weight_kg",74.0);upd("division",i,"weight_label","74 kg")
FORCE={(30833,37924)}  # AIMAG 2017 FS 97 kg: az UWW Arena és az en.wikipedia szerint is Noor Ahmad Ahmadi
for K,D,take,fix,why in PAIRS:
    assert q("select duplicate_of from event where id in(?,?)",K,D)==[(None,),(None,)]
    old={q("select date from event where id=?",e)[0][0] for e in(K,D)}
    div={int(w):i for i,w in q("select id,weight_kg from division where event_id=? and is_team=0",K) if w}
    def getdiv(v):
        r=q("select weight_label,weight_kg,is_team,vet_cat from division where id=?",v)[0];w=int(r[1])
        if w not in div:
            i=c.execute("insert into division(event_id,uww_gkl,weight_label,weight_kg,n_ranked,is_team,vet_cat,bouts_status) values(?,null,?,?,0,?,?,'none')",(K,*r)).lastrowid;div[w]=i;log("division",i,"insert",None,f"event {K} {r[0]}");st["új súlycsoport"]+=1
        return div[w]
    def others(a): return sum(q(f"select count(*) from placement p join division v on v.id=p.division_id where p.athlete_id in(select athlete_id from person_map where person_id=?1 union select ?1) and v.event_id not in({K},{D})",P(a))[0])+sum(q(f"select count(*) from bout b join division v on v.id=b.division_id where (athlete_a=?1 or athlete_b=?1) and v.event_id not in({K},{D})",a)[0])
    A=[r for r in pl(K) if not r[6]];B=[r for r in pl(D) if not r[6]]
    have={(r[1],P(r[3])) for r in A};hb={(r[1],P(r[3])) for r in B}
    ra=[r for r in A if (r[1],P(r[3])) not in hb];rb=[r for r in B if (r[1],P(r[3])) not in have];swap={}
    cand=sorted(((1 if (x[3],y[3]) in FORCE else sim(name(x[3]),name(y[3])),x,y) for x in ra for y in rb if x[1]==y[1] and x[2]==y[2]),key=lambda t:-t[0]);ua=set();ub=set()
    print(f"\n== {K} <- {D}: {len(A)}/{len(B)} közös {len(have&hb)}")
    for s,x,y in cand:
        if x[0] in ua or y[0] in ub or s<.8: continue
        ua.add(x[0]);ub.add(y[0]);keepy=others(y[3])>others(x[3])
        print(f"   ={x[1]} {x[2]}. {name(x[3])} ({x[4]}) ~ {name(y[3])} ({y[4]}) {s:.2f} -> {'B' if keepy else 'A'}")
        if keepy: upd("placement",x[0],"athlete_id",y[3]);swap[x[3]]=y[3];st["helyezés a gazdagabb rekordhoz"]+=1
        else: swap[y[3]]=x[3]
    for y in rb:
        if y[0] in ub: continue
        free=not any(x[1]==y[1] and x[2]==y[2] and x[0] not in ua for x in ra)
        ok=take and (take=="all" or (y[2] or 99)>=5) and y[2] is not None and free
        print(f"   {'+' if ok else '?'}B {y[1]} {y[2]}. {name(y[3])} ({y[4]})")
        if ok:
            i=c.execute("insert into placement(division_id,athlete_id,rank,nation,source_id,confirmed) values(?,?,?,?,?,?)",(getdiv(y[5]),y[3],y[2],y[4],y[7],y[8])).lastrowid;log("placement",i,"insert",None,f"event {K} {y[9]} {y[2]}. hely, athlete {y[3]}, a {D} példányból");st["átvett helyezés"]+=1
    for x in ra:
        if x[0] not in ua and (x[2] or 99)<=5 and len(A)<=len(B)+12: print(f"   ?A {x[1]} {x[2]}. {name(x[3])} ({x[4]})")
    for v,bs in q("select id,bouts_status from division where event_id=? and is_team=0",D):
        bb=q("select id,athlete_a,athlete_b,winner from bout where division_id=?",v)
        if not bb: continue
        k=getdiv(v)
        assert not q("select 1 from bout where division_id=?",k),(K,D,v)
        for i,*xs in bb:
            c.execute("update bout set division_id=? where id=?",(k,i));log("bout",i,"division_id",v,k);st["áthelyezett mérkőzés"]+=1
            for f,x in zip(("athlete_a","athlete_b","winner"),xs):
                if x in swap: upd("bout",i,f,swap[x])
        upd("division",k,"bouts_status",bs)
    for i, in q("select id from division where event_id=? and is_team=0",K):
        n=q("select count(*) from placement where division_id=? and rank is not null",i)[0][0]
        if n>(q("select n_ranked from division where id=?",i)[0][0] or 0): upd("division",i,"n_ranked",n)
    if fix.get("date"): assert fix["date"][:4]==q("select date from event where id=?",K)[0][0][:4]
    for f,v in fix.items(): upd("event",K,f,v)
    upd("event",D,"duplicate_of",K);log("event",D,"indok",None,why)
    who={a for a, in q("select athlete_id from placement p join division v on v.id=p.division_id where v.event_id in(?1,?2) union select athlete_a from bout b join division v on v.id=b.division_id where v.event_id=?1 union select athlete_b from bout b join division v on v.id=b.division_id where v.event_id=?1",K,D)}
    for fld,agg in (("date_from","min"),("date_to","max")):
        for d0 in old:
            for rid,a,na,o in q(f"select rowid,athlete_id,nation,{fld} from athlete_nation where {fld}=?",d0):
                if a not in who: continue
                m=q(f"""select {agg}(d) from (select e.date d from placement p join division v on v.id=p.division_id join event e on e.id=v.event_id where athlete_id=?1 and p.nation=?2 and e.duplicate_of is null
                  union all select e.date from bout b join division v on v.id=b.division_id join event e on e.id=v.event_id where e.duplicate_of is null and ((athlete_a=?1 and a_nation=?2) or (athlete_b=?1 and b_nation=?2)))""",a,na)[0][0]
                if m and m!=o: c.execute(f"update athlete_nation set {fld}=? where rowid=?",(m,rid));log("athlete_nation",a,fld,o,m)
# női verseny 59 kg 7. hely: a megmaradó példányban egy görög férfi versenyző neve állt, a másolatban a lett Grigorjeva
r=q("select p.id,athlete_id,p.nation from placement p join division v on v.id=p.division_id join athlete a on a.id=p.athlete_id where event_id=1844 and weight_kg=59 and rank=7 and display_name like 'Grigorakis%'")
g=q("select athlete_id,p.nation from placement p join division v on v.id=p.division_id join athlete a on a.id=p.athlete_id where event_id=1853 and weight_kg=59 and rank=7 and display_name like 'Grigorjeva%'")
if r: upd("placement",r[0][0],"athlete_id",g[0][0]);upd("placement",r[0][0],"nation",g[0][1])
c.commit();print("\n",dict(st),q("select tbl,field,count(*) from change_log where at=? group by 1,2",at),q("pragma integrity_check"),q("select count(*) from athlete_nation where date_from>date_to"))
