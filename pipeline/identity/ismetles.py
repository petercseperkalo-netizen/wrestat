"""Betöltés utáni kettőzés-ellenőrzés (csak olvas).
Használat: python3 ismetles.py UJ.sqlite REGI.sqlite [KIMENET.json]
A REGI adatbázishoz képest új versenyt, súlycsoportot, mérkőzést és versenyzőt nézi végig: megvolt-e már az adatbázisban.
Kilépési kód 1, ha biztos kettőzés van; az „átnézni” tételeket csak kilistázza."""
import collections, json, sqlite3, sys
from felismero import Db
from verseny import Events

def new_ids(new, old, table):
    q = f'select id from {table}'
    return {i for i, in new.execute(q)} - {i for i, in old.execute(q)}

def check(path_new, path_old):
    new, old = (sqlite3.connect(f'file:{p}?mode=ro', uri=True) for p in (path_new, path_old))
    db = Db(path_new); V = Events(db, new); R = collections.defaultdict(list)
    N = {t: new_ids(new, old, t) for t in ('event', 'division', 'bout', 'athlete')}
    def add(kind, r, own, text):
        if r[0] != 'új': R[kind, r[0]].append(dict(uj=own, meglevo=r[1], ok=r[2], leiras=text))
    for i in N['event'] & set(V.E):
        e = V.E[i]; add('verseny', V.event(e['name'], e['year'], e['st'], e['ag'], e['level'], e['cont'], e['city'], e['date'], V.fit[i], skip={i}), i, f"{e['name']} {e['year']} {e['city'] or ''} {e['st']} {e['ag']}")
    for e in V.E.values():
        G = collections.defaultdict(list)
        for d, kg, up, vet, lab in V.div[e['id']]: G[kg, up, vet].append(d)
        for k, l in G.items():
            if len(l) > 1 and k[0] is not None and N['division'] & set(l): add('súlycsoport', ('átnézni', l, 'azonos súlyú csoport ugyanazon a versenyen'), max(l), f"{e['name']} {e['year']} {e['st']} {k[0]} kg")
    for (d, pair), X in V.pair.items():
        if d not in db.D or len(X) < 2 or not N['bout'] & {x['id'] for x in X}: continue
        a, b = pair
        for x in X:
            if x['id'] in N['bout']: add('mérkőzés', V.bout(d, a, b, x['w'], x['rd'], (x['sc'][a], x['sc'][b]), x['dur'], skip={x['id']}), x['id'], f'{db.name.get(a)} – {db.name.get(b)}, {db.D[d][2]}')
    nat = lambda E: next((x.nat for x in E if x.nat), None)
    for p in {db.p(a) for a in N['athlete']}:
        if p not in N['athlete'] or not db.ev[p]: continue     # régi személyhez kötött új rekord: nem új ember
        best = None
        for x in db.ev[p]:
            r = db.resolve(db.name[p], x.nat or nat(db.ev[p]), x.year, x.st, x.ag, x.kg, x.vet, birth=db.by.get(p), skip={p})
            if r[0] == 'azonos' and db.group_ok([(y.event, y.div, y.year, y.st, y.ag, y.vet) for y in db.ev[p]], r[1], p): r = ('átnézni', [r[1]], 'név egyezik, de egy másik eredmény kizárja')
            if best is None or ['azonos', 'átnézni', 'új'].index(r[0]) < ['azonos', 'átnézni', 'új'].index(best[0]): best = r
        add('versenyző', best, p, db.name[p])
    return {k: len(v) for k, v in N.items()}, R

if __name__ == '__main__':
    n, R = check(*sys.argv[1:3]); print('új sorok:', n)
    for k, l in sorted(R.items()):
        print(*k, len(l))
        for x in l[:15]: print('   ', x['uj'], '→', x['meglevo'], x['leiras'], '|', x['ok'])
    if len(sys.argv) > 3: json.dump({' / '.join(k): l for k, l in R.items()}, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
    sys.exit(any(k[1] == 'azonos' for k in R))
