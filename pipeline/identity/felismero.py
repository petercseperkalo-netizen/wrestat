"""Versenyzőfelismerő (csak olvas). Peter 2026-12-26-án jóváhagyta. Leírás: https://claude.ai/artifact/FQW6YJ8eAjeyWrVFNKThnd
Bemenet: név, ország, év, fogásnem, korosztály, súly (kg), ha van: verseny, súlycsoport, születési dátum, UWW-azonosító.
Kimenet: ('azonos', személy, ok) | ('átnézni', [jelöltek], ok) | ('új', None, ok)"""
import sqlite3, collections, re, unicodedata, functools, csv, os

NG = {'ROU':'ROM','TCH':'CSR','TCH ':'CSR','FRG':'GER','GDR':'GER','ALL':'GER','EUA':'GER','IRN':'IRI','YUG':'SRB','SCG':'SRB','MNE':'SRB','SER':'SRB','BOH':'CSR','CZE':'CSR','SVK':'CSR','UAR':'EGY'}
SOV = set('RUS UKR BLR GEO ARM AZE KAZ UZB KGZ TJK TKM MDA LTU LAT EST'.split())
YUG = set('CRO SLO MKD BIH KOS SRB'.split())
NEUTRAL = {'AIN','UWW','OAR','ROC','RWF','EUN','ROT','IOC'}
def ng(n): return NG.get(n, n)
def nat_ok(a, b):
    """0 = nem egyezik, 1 = jogutód ország vagy semleges zászló, 2 = azonos (vagy az egyik hiányzik: 1)"""
    if not a or not b: return 1
    a, b = ng(a), ng(b)
    if a == b: return 2
    S = lambda x: x in SOV or x == 'URS'
    if ('URS' in (a, b) or 'EUN' in (a, b)) and (S(a) or a in NEUTRAL) and (S(b) or b in NEUTRAL): return 1
    if (a in NEUTRAL and S(b)) or (b in NEUTRAL and S(a)): return 1
    if 'SRB' in (a, b) and a in YUG and b in YUG: return 1
    return 0
TR = str.maketrans({'ø':'o','Ø':'O','ł':'l','Ł':'L','ı':'i','ß':'ss','đ':'d','Đ':'D','æ':'ae','Æ':'Ae','ð':'d','þ':'th','ə':'a','Ə':'A','’':'','`':'',"'":'','ʹ':''})
DROP = {'jr','sr','junior','senior','ii','iii','iv'}
@functools.lru_cache(None)
def plain(s):
    s = re.sub(r'[?\ufffd]', '', s or '')
    s = re.sub(r'\(.*?\)', ' ', s or '').translate(TR)
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return tuple(t for t in re.sub(r'[^a-z ]', '', re.sub(r'[-.,_/]', ' ', s)).split() if t not in DROP)
RULES = (('dzh','j'),('dsch','j'),('dj','j'),('tsch','s'),('tch','s'),('sch','s'),('shch','s'),('sh','s'),('zh','s'),('cz','s'),('sz','s'),('tz','s'),('ts','s'),('kh','h'),('ph','f'),('th','t'),('ck','k'),('x','ks'),('q','k'),('w','v'),('oe','o'),('ae','a'),('ue','u'),('ou','u'),('oo','u'),('ee','i'),('y','i'),('z','s'))
@functools.lru_cache(None)
def fold(t):
    """egy névelem lehetséges „hangalakjai”: átírástól független kulcsok"""
    for a, b in RULES: t = t.replace(a, b)
    out = set()
    for ch in (('ch','h'), ('ch','s')):
        u = t.replace(*ch)
        for cc in ('k', 's'):
            v = u.replace('c', cc)
            for jj in (('j','i'), ('j','j')):
                w = v.replace(*jj); w = re.sub(r'i+(?=[aeou])', '', w); w = re.sub(r'(.)\1+', r'\1', w)
                w = re.sub(r'(?<=[a-z]{2})der$', 'dr', w); w = re.sub(r'(?<=.)h(?=[bdfgklmnprstv]|$)', '', w)
                out.add(re.sub(r'[ij]+$', 'i', w))
            if 'c' not in u: break
        if 'ch' not in t: break
    return frozenset(out)
def dels(k): return {k} | {k[:i] + k[i+1:] for i in range(len(k))} if len(k) >= 5 else {k}
@functools.lru_cache(200000)
def ed1(a, b):
    if a == b: return True
    if abs(len(a) - len(b)) > 1: return False
    if len(a) > len(b): a, b = b, a
    i = next((i for i in range(len(a)) if a[i] != b[i]), len(a))
    if len(a) == len(b): return a[i+1:] == b[i+1:] or (a[i+2:] == b[i+2:] and a[i:i+2] == b[i:i+2][::-1])
    return a[i:] == b[i+1:]
@functools.lru_cache(400000)
def name_match(x, y):
    """A = minden névelem egyezik; B = az egyikben több névelem van; C = egy betű eltérés; D = csak családnév, illetve kezdőbetű; None = nem egyezik"""
    s, l = sorted((x, y), key=len)
    if not s: return None
    used = set(); e = m = ini = 0
    for t in sorted(s, key=len, reverse=True):
        ft = fold(t); hit = None
        for i, u in enumerate(l):
            if i in used: continue
            if ft & fold(u): hit = (0, i); break
            if min(len(t), len(u)) >= 5 and hit is None and any(ed1(f, g) for f in ft for g in fold(u)): hit = (1, i)
        if hit is None:
            i = next((i for i, u in enumerate(l) if i not in used and min(len(t), len(u)) == 1 and t[0] == u[0]), None)
            if i is None: return None
            ini += 1; used.add(i); continue
        e += hit[0]; used.add(hit[1]); m += 1
    if m == 1 and len(l) == 1 and len(s) == 1: return 'A' if not e else 'C'
    if m < 2: return 'D' if m == 1 and not e and len(l[0]) else None
    if ini: return 'D' if not e else None
    return ('A' if len(s) == len(l) else 'B') if not e else ('C' if e == 1 else None)
@functools.lru_cache(1000000)
def sim(a, b):
    """0–1: két névelem hasonlósága a hangalakok szerkesztési távolságából"""
    if abs(len(a) - len(b)) > 5: return 0
    best = 0
    for f in fold(a):
        for g in fold(b):
            q = list(range(len(g) + 1))
            for i, x in enumerate(f, 1):
                z = [i]
                for j, y in enumerate(g, 1): z.append(min(q[j] + 1, z[-1] + 1, q[j-1] + (x != y)))
                q = z
            best = max(best, 1 - q[-1] / max(len(f), len(g), 1))
    return best
@functools.lru_cache(200000)
def loose(x, y):
    """E = laza egyezés: egyik névelem (majdnem) azonos, a másik hasonló vagy azonos kezdetű. Önmagában sosem dönt."""
    x = [t for t in x if len(t) > 1]; y = [t for t in y if len(t) > 1]
    if len(x) < 2 or len(y) < 2: return False
    if not any(fold(t) & fold(u) or ed1(t, u) for t in x for u in y): return False
    v = [max(sim(t, u) if t[:3] != u[:3] else max(sim(t, u), .75) for u in y) for t in (x if len(x) <= len(y) else ())] or [max(sim(t, u) if t[:3] != u[:3] else max(sim(t, u), .75) for u in x) for t in y]
    v.sort(); return v[-1] >= .85 and v[0] >= .6
VC = {'A':(35,40),'B':(41,45),'C':(46,50),'D':(51,55),'E':(56,60),'F':(61,65),'G':(66,99)}
LIM = {'u13':13,'u15':15,'u16':16,'u17':17,'u18':18,'cadet':18,'u20':20,'junior':20,'espoir':20,'u23':23}
BADAGE = {(2022,'ISF Gymnasiade'), (2011,'Central American and Caribean Games')}   # hibás korosztály a forrásban
def born(year, ag, vet):
    """a korosztályból számítható születési év (legkorábbi, legkésőbbi)"""
    if ag in LIM: return year - LIM[ag] - (1 if year >= 1997 else 3), year - 9
    if ag == 'veteran':
        if vet in VC: a, b = VC[vet]; return year - b - 1, year - a + 1
        return 0, year - 34
    return 0, year - 14
Ev = collections.namedtuple('Ev', 'event div year kg st ag vet nat')

class Db:
    def __init__(s, path):
        c = sqlite3.connect(f'file:{path}?mode=ro', uri=True); s.pm = dict(c.execute('select athlete_id,person_id from person_map'))
        s.D = {}
        for d, e, kg, vet, y, st, ag, nm in c.execute("select d.id,e.id,d.weight_kg,d.vet_cat,e.year,e.style,e.age_group,e.name from division d join event e on e.id=d.event_id where e.duplicate_of is null and d.is_team=0 and e.style in('Greco-Roman','Freestyle','Female wrestling')"):
            s.D[d] = (e, d, y, kg, {'G':'GR','F':'FS'}[st[0]] if st[1] != 'e' else 'WW', 'u18' if (y, nm) in BADAGE else ag, vet)
        s.name = {}; s.off = {}; s.spid = {}; isp = set()
        for i, n, sp, t, dn in c.execute('select id,canonical_name,uww_spid,is_team,display_name from athlete'):
            if t: continue
            isp.add(i); s.name[i] = n or ''; s.off[i] = {plain(n), plain(dn)} - {()}
            if sp: s.spid[sp] = s.p(i)
        s.ev = collections.defaultdict(set); s.names = collections.defaultdict(lambda: collections.defaultdict(set)); s.opp = collections.defaultdict(lambda: collections.defaultdict(set))
        s.roster = collections.defaultdict(set); s.rank = {}
        for d, a, n, r in c.execute('select division_id,athlete_id,nation,rank from placement'):
            if d in s.D and a in isp:
                p = s.p(a); s.ev[p].add(Ev(*s.D[d], n)); [s.names[p][t].add(s.D[d][0]) for t in s.off[a]]; s.roster[d].add(p); s.rank[d, p] = r
        s.bouts = []
        for i, d, a, b, an, bn, ann, bnn, k, w, rd in c.execute("select b.id,b.division_id,athlete_a,athlete_b,a_name,b_name,a_nation,b_nation,s.kind,winner_side,round from bout b join source s on s.id=b.source_id"):
            if d not in s.D: continue
            e = s.D[d][0]
            for x, o, rn, n in ((a, b, an, ann), (b, a, bn, bnn)):
                if x in isp:
                    p = s.p(x); s.ev[p].add(Ev(*s.D[d], n)); [s.names[p][t].add(e) for t in s.off[x]]; t = plain(rn)
                    # a mérkőzéslap neve csak akkor tanult névalak, ha a hivatalos névhez illik (testvér, rossz kötés kiszűrése)
                    if t and any(name_match(t, u) or loose(t, u) for u in s.off[x]): s.names[p][t].add(e)
                    if o in isp: s.opp[p][s.p(o)].add(e)
            s.bouts.append((i, d, a if a in isp else None, b if b in isp else None, an, bn, ann, bnn, k, w, rd))
        s.by = {i: int(d[:4]) for i, d in c.execute("select athlete_id,birth_date from athlete_birth where status='ok'")}
        s.ix = collections.defaultdict(set); s.freq = collections.Counter(); s.n = collections.Counter()
        for p, E in s.ev.items():
            N = {ng(x.nat) for x in E}
            for n in N: s.n[n] += 1
            K = {f for t in s.names[p] for w in t if len(w) > 1 for f in fold(w)}
            for f in K:
                for n in N: s.freq[n, f] += 1
                for g in dels(f): s.ix[g].add(p)
        s.sep = collections.defaultdict(set)   # párok, amelyekről már eldőlt, hogy két külön ember
        for r in list(csv.reader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kulon_parok.csv'))))[1:]:
            a, b = s.p(int(r[0])), s.p(int(r[1]))
            if a != b: s.sep[a].add(b); s.sep[b].add(a)
    def p(s, a): return s.pm.get(a, a)
    def common(s, t, nat):
        """várhatóan hány véletlen névrokon él ugyanebben az országban"""
        nat = ng(nat); f = sorted(max((s.freq[nat, k] for k in fold(w)), default=0) for w in t if len(w) > 1)[:2]
        return 9 if len(f) < 2 else f[0] * f[1] / max(s.n[nat], 1)
    def alone(s, t, u, nat):
        """a két eltérő névelem mindkettő önállóan is gyakori név az országban (Nazarian / Kazarian): két külön ember"""
        nat = ng(nat)
        a = [w for w in t if not any(fold(w) & fold(v) for v in u)]; b = [w for w in u if not any(fold(w) & fold(v) for v in t)]
        if not a or not b: return False
        if a[0][0] != b[0][0]: return True
        q = lambda L: max(s.freq[nat, k] for w in L for k in fold(w))
        return min(q(a), q(b)) >= 3
    def resolve(s, *a, **k):
        """Egy forrássor versenyzője; a paramétereket lásd: _resolve."""
        s.last, s.two = [], set(); r = s._resolve(*a, **k)
        if r[0] != 'azonos' or 'rajta van' in r[2] or 'azonosító' in r[2]: return r
        if r[1] in s.two: return 'átnézni', [r[1]], '1920-ig: ugyanazon a versenyen más súlyban is szerepel'
        twin = [q for q in s.last if q in s.sep[r[1]]]
        return ('átnézni', [r[1]] + twin, 'ismert névrokonok, külön emberek') if twin else r
    def _resolve(s, name, nat, year, st, ag, kg=None, vet=None, event=None, div=None, birth=None, spid=None, mask=None, maskroster=False, rank=None, taken=(), opponent=None, skip=()):
        """A súlycsoport már meglévő listáját (div) alapból használja; rank: a forrás szerinti helyezés, ha van.
        maskroster=True: a listát is eltakarja (csak próbához). mask: ennek a versenynek az adatait nem láthatja (próbához)"""
        t = plain(name); full = [w for w in t if len(w) > 1]
        if not full: return 'átnézni', [], 'nincs használható név'
        lo, hi = born(year, ag, vet)
        if spid and spid in s.spid:   # erős jel, de nem bizonyíték: névnek és életkornak is illenie kell
            p = s.spid[spid]; l, h = lo, hi
            for x in s.ev[p]: a, b = born(x.year, x.ag, x.vet); l, h = max(l, a), min(h, b)
            if l <= h + 1 and any(name_match(t, n) or loose(t, n) for n in s.names[p]): return 'azonos', p, 'UWW-azonosító, név és kor is illik'
            return 'átnézni', [p], 'az UWW-azonosító egyezik, de a név vagy a kor nem illik'
        if birth: lo, hi = max(lo, birth - 1), min(hi, birth + 1)
        C = set()
        for w in full:
            for f in fold(w):
                for g in dels(f): C |= s.ix.get(g, set())
        L = []; why = collections.Counter(); susp = []; order = 'ABCDE'
        def age(p, lev, E, q):
            why['kor'] += 1
            if lev in 'AB' and q and any(abs(x.year - year) <= 5 and (not kg or not x.kg or abs(x.kg - kg) <= 14) for x in E): susp.append(p)
        for p in C:
            if p in skip: continue
            E = [x for x in s.ev[p] if x.event != mask]
            onlist = div is not None and not maskroster and p in s.roster[div]
            if not E and not onlist: continue
            if not any((x.st == 'WW') == (st == 'WW') for x in E or [Ev(*s.D[div], nat)]): continue
            q = max((nat_ok(nat, x.nat) for x in E), default=2)
            if onlist: q = max(q, 1)
            lev = None; nmx = None
            for n, evs in s.names[p].items():
                if evs <= {mask} and not onlist: continue
                g = name_match(t, n)
                if not g and lev is None and q == 2 and loose(t, n): g = 'E'
                # egyetlen név egy betű eltéréssel (Sneijders = Snijders): csak jelölt, soha nem dönt lista nélkül
                if not g and lev is None and q and len(full) == 1 and len(full[0]) >= 5 and any(len(u) >= 5 and ed1(f, h) for u in n for f in fold(full[0]) for h in fold(u)): g = 'E'
                if g and (lev is None or order.index(g) < order.index(lev)): lev, nmx = g, n
            if onlist and lev: L.append(('L', lev, 0, True, q, p, nmx)); continue
            if not lev: continue
            if p in taken: why['foglalt'] += 1; continue
            if any(x.event == event and x.st == st and x.ag == ag and x.vet == vet and x.div != div and x.kg != kg for x in E):
                if year <= 1920: s.two.add(p)
                else: why['más súly ugyanott'] += 1; continue
            if p == opponent: continue
            l, h = lo, hi
            for x in E: a, b = born(x.year, x.ag, x.vet); l, h = max(l, a), min(h, b)
            if p in s.by and not birth:
                if not lo - 1 <= s.by[p] <= hi + 1: age(p, lev, E, q); continue
            elif p in s.by and abs(s.by[p] - birth) > 1: why['születés'] += 1; continue
            if l > h + 1: age(p, lev, E, q); continue
            gap = min(abs(x.year - year) for x in E); near = [x for x in E if x.kg and abs(x.year - year) <= max(gap, 1)]
            def fit(x):
                y1, k1, g1, y2, k2 = (x.year, x.kg, x.ag, year, kg) if x.year <= year else (year, kg, ag, x.year, x.kg)
                return abs(k1 - k2) <= 10 + (min(14, 4 * (y2 - y1)) if g1 in LIM and g1 != 'u23' and k2 > k1 else 0) or min(k1, k2) >= 96
            w = None if not kg or not near else any(map(fit, near))
            L.append(('N', lev, gap, w, q, p, nmx))
        if div is not None and not maskroster and not any(x[0] == 'L' for x in L):
            # a lista ugyanazon országbeli indulója: soha nem lehet „új”, legfeljebb átnézendő
            z = [p for p in s.roster[div] if p not in taken and p not in skip and p != opponent and any(x.div == div and nat_ok(nat, x.nat) == 2 for x in s.ev[p])] if nat else []
            near = {p: max((sim(a, b) for n in s.names[p] for a in full for b in n), default=0) for p in z}
            if len(z) == 1 and rank and s.rank.get((div, z[0])) == rank and near[z[0]] >= .6: return 'azonos', z[0], 'azonos helyezés, ország és hasonló név a listán'
            if z: return 'átnézni', sorted(z, key=lambda p: -near[p]), 'azonos országból van valaki a listán, más néven'
        if not L and susp: return 'átnézni', susp, 'azonos név, közeli év és súly, de az életkor ellentmond'
        if not L: return 'új', None, 'nincs hasonló nevű' if not why else 'csak kizárt jelölt: ' + ', '.join(sorted(why))
        s.last = [x[5] for x in L if x[1] in 'ABC']
        ros = [x for x in L if x[0] == 'L' and x[4]]
        if ros:
            b = min(order.index(x[1]) for x in ros); top = [x for x in ros if order.index(x[1]) == b]
            if len(top) == 1 and (b < 4 or top[0][4] == 2): return 'azonos', top[0][5], 'rajta van a súlycsoport listáján, név: ' + top[0][1]
            return 'átnézni', [x[5] for x in top], 'a listán több név is illik'
        L = [x for x in L if x[4] or x[1] in 'AB']
        if not L: return 'új', None, 'hasonló név csak más országból'
        com = s.common(t, nat)
        def strong(x):
            _, lev, gap, w, q, p, n = x
            if not q or lev in 'DE' or len(full) < 2 or w is False or com > .5: return False
            if lev == 'C': return False   # egy betű eltérés lista nélkül: Elmin/Elmir, Behnam/Bahman testvér is lehet
            if lev == 'B': return com <= .05 and gap <= 3 and w
            return gap <= 9 and (w or gap <= 3)
        S = [x for x in L if strong(x)]
        ids = lambda X: [x[5] for x in sorted(X, key=lambda x: (order.index(x[1]), -x[4], x[2]))]
        if S:
            b = min(order.index(x[1]) for x in S); top = [x for x in S if order.index(x[1]) == b]
            if b == 1 and len([x for x in L if x[1] == 'B' and x[4]]) > 1: return 'átnézni', ids(L), 'rövid név több hosszabbra illik'
            if len(top) == 1: return 'azonos', top[0][5], f'név: {b and order[b] or "A"}, közeli év és súly'
            return 'átnézni', ids(top), 'több személyre is illik'
        # gyenge jelölt: új ember csak akkor, ha a név eltérése valódi másik név, vagy évtizedek választják el
        W = [x for x in L if not (x[1] in 'CE' and (x[3] is False or x[2] > (3 if x[1] == 'E' or s.alone(t, x[6], nat) else 9) or x[4] < (2 if nat else 1))) and not (x[2] >= 25) and not (x[1] == 'D' and (x[3] is False or x[2] > 9 or not x[4])) and (x[4] or x[2] <= 9 and x[3] is not False)]
        if W: 
            x = W[0]; r = ('csak családnév, egyetlen jelölt' if len(W) == 1 else 'csak családnév, több jelölt') if len(full) < 2 else 'gyakori név' if com > .5 else 'csak családnév vagy kezdőbetű' if all(x[1] == 'D' for x in W) else 'más ország' if not any(x[4] for x in W) else 'távoli súly' if all(x[3] is False for x in W) else 'távoli év' if min(x[2] for x in W) > 9 else 'hiányos egyezés'
            return 'átnézni', ids(W), r
        return 'új', None, 'csak gyenge hasonlóság'
    def group_ok(s, rows, p, self_p=None):
        """Egy forrás ugyanazon emberéhez tartozó összes sora egyszerre fér-e össze a személlyel.
        rows: (event, div, year, st, ag, vet) sorok; self_p: ha a forrás embere már külön rekord nálunk, annak azonosítója. Visszaad: '' vagy a kizáró ok."""
        E = s.ev[p]; lo, hi = 0, 9999
        if self_p in s.sep[p]: return 'korábban eldőlt, hogy két külön ember'
        if any(o in s.opp[p] for o in (() if self_p is None else (self_p,))): return 'egymás ellen is versenyeztek'
        for e, d, y, st, ag, vet in rows:
            a, b = born(y, ag, vet); lo, hi = max(lo, a), min(hi, b)
            for x in E:
                if (x.st == 'WW') != (st == 'WW'): return 'női és férfi szám'
                if x.div == d: return 'ugyanabban a súlycsoportban már szerepel'
                if x.event == e and x.st == st and x.ag == ag and x.vet == vet and y > 1920: return 'ugyanazon a versenyen más súlyban szerepel'
        for x in E: a, b = born(x.year, x.ag, x.vet); lo, hi = max(lo, a), min(hi, b)
        return 'az életkor nem fér össze' if lo > hi + 1 else ''
