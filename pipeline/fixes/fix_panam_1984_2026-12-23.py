"""Az 1984-05-20-i pánamerikai kötöttfogású bajnokság (event 453) az 1994-05-20-i (event 772) másolata rossz évszámmal.
453 -> duplicate_of=772; a 772-ből hiányzó 7. és rosszabb helyezések átmásolva a 453-ból. Használat: fix.py DB"""
import sqlite3,sys,datetime
c=sqlite3.connect(sys.argv[1]);at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ");N=" [Peter 2026-12-23: kétszer szereplő verseny javítása]"
log=lambda t,i,f,o,n:c.execute("insert into change_log(at,tbl,row_id,field,old,new,source_id) values(?,?,?,?,?,?,1)",(at,t,i,f,None if o is None else str(o),str(n)+N))
q=lambda s,*a:c.execute(s,a).fetchall()
assert q("select date from event where id=453")==[("1984-05-20",)] and q("select duplicate_of from event where id=453")==[(None,)]
D={w:i for i,w in q("select id,weight_label from division where event_id=772")}
top={w:m for w,m in q("select weight_label,max(rank) from placement p join division v on v.id=p.division_id where event_id=772 group by 1")}
n=0
for wl,a,r,na,s,cf in q("select weight_label,athlete_id,rank,p.nation,source_id,confirmed from placement p join division v on v.id=p.division_id where event_id=453 order by v.id,rank"):
    if r>top[wl]:
        i=c.execute("insert into placement(division_id,athlete_id,rank,nation,source_id,confirmed) values(?,?,?,?,?,?)",(D[wl],a,r,na,s,cf)).lastrowid;log("placement",i,"insert",None,f"event 772 {wl} {r}. hely, athlete {a}, a 453-as példányból");n+=1
assert n==29,n
for wl,i in D.items():
    o=q("select n_ranked from division where id=?",i)[0][0];k=q("select count(*) from placement where division_id=?",i)[0][0]
    if o!=k: c.execute("update division set n_ranked=? where id=?",(k,i));log("division",i,"n_ranked",o,k)
c.execute("update event set duplicate_of=772 where id=453");log("event",453,"duplicate_of",None,772)
for fld,agg in (("date_from","min"),("date_to","max")):
  for rid,a,na,o in q(f"select rowid,athlete_id,nation,{fld} from athlete_nation where {fld}='1984-05-20' and athlete_id in(select athlete_id from placement p join division v on v.id=p.division_id where event_id=453)"):
    m=q(f"""select {agg}(d) from (select e.date d from placement p join division v on v.id=p.division_id join event e on e.id=v.event_id where athlete_id=?1 and p.nation=?2 and e.duplicate_of is null
      union all select e.date from bout b join division v on v.id=b.division_id join event e on e.id=v.event_id where e.duplicate_of is null and ((athlete_a=?1 and a_nation=?2) or (athlete_b=?1 and b_nation=?2)))""",a,na)[0][0] or "1994-05-20"
    if m!=o: c.execute(f"update athlete_nation set {fld}=? where rowid=?",(m,rid));log("athlete_nation",a,fld,o,m)
c.commit();print("áthozott",n,"napló",q("select tbl,field,count(*) from change_log where at=? group by 1,2",at),q("pragma integrity_check"))
print(q("select date_from,date_to,count(*) from athlete_nation where date_from>date_to group by 1,2"))
