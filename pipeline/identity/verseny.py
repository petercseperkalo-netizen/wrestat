"""Verseny-, súlycsoport- és mérkőzésfelismerő (csak olvas). A versenyzőket a felismero.Db adja.
Minden függvény kimenete: ('azonos', azonosító, ok) | ('átnézni', [jelöltek], ok) | ('új', None, ok)"""
import collections, datetime, re, unicodedata

STYLES = {'GR', 'FS', 'WW'}   # öv-, kuresi-, strandbirkózás és csapatverseny nem kell (Peter 2026-12-26)
def norm(s):
    s = unicodedata.normalize('NFKD', (s or '').replace('ı', 'i').replace('ł', 'l').replace('ø', 'o')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\bin?t\b\.?|international|tournament|\b(1st|2nd|3rd|\d+th)\b|unofficial|unoffical|[^a-z ]', ' ', s)
STOP = {'the', 'of', 'and', 'grand', 'prix', 'cup', 'open', 'memorial', 'de', 'championship', 'championships', 'games', 'rs', 'prize'}
def words(s): return {w for w in norm(s).split() if len(w) > 1}
def same_name(a, b):
    """a jellemző szavak alapján (a „Cup”, „Open”, „Grand Prix” nem jellemző)"""
    a, b = words(a), words(b); x, y = a - STOP, b - STOP
    if x and y: return len(x & y) / min(len(x), len(y)) >= .6
    return a == b
def kind(s):
    """a verseny fajtája: a világkupa nem világbajnokság, a játékok nem kontinensbajnokság"""
    w = words(s)
    kor = ' '.join(sorted(w & {'military', 'club', 'clubs', 'university', 'universities', 'students', 'student', 'police', 'school'}))
    return kor + next((k for k, v in (('kvalifikáció', {'qualification', 'qualific', 'qualifying', 'qualifier'}), ('játékok', {'games', 'universiade', 'gymnasiade'}), ('bajnokság', {'championship', 'championships'}), ('kupa', {'cup'})) if w & v), 'torna')
def same_city(a, b):
    a, b = words(a) - {'rs'}, words(b) - {'rs'}
    return None if not a or not b else bool(a & b)
def days(a, b):
    """napok; None, ha valamelyik nem ismert napra pontosan (a január 1. helykitöltő)"""
    try: a, b = (datetime.date.fromisoformat(x[:10]) for x in (a, b))
    except (TypeError, ValueError): return None
    return None if (a.month, a.day) == (1, 1) or (b.month, b.day) == (1, 1) else abs((a - b).days)

def weight(label, kg=None):
    """súlycímke -> (kg, nyitott felső súlycsoport-e, veterán kategória)"""
    s = (label or '').strip(); vet = re.match(r'Vet\s*([A-G])', s); vet = vet[1] if vet else None
    s = re.sub(r'^Vet\s*[A-G]\s*', '', s); up = bool(re.search(r'\+|>|over|über|felett', s, re.I))
    n = re.findall(r'\d+(?:[.,]\d+)?', re.sub(r'\.\.|\^\.|\.\s+', '.', s.replace('/', ' ')))
    k = float(n[-1].replace(',', '.')) if n else kg
    return k, up, vet

class Events:
    def __init__(s, db, con):
        """db: felismero.Db, con: ugyanannak az adatbázisnak a kapcsolata"""
        s.db = db; s.E = {}; s.by = collections.defaultdict(list); s.div = collections.defaultdict(list); s.team = set()
        st = {'Greco-Roman': 'GR', 'Freestyle': 'FS', 'Female wrestling': 'WW'}
        for i, n, lv, d, y, city, style, ag, co in con.execute('select id,name,level,date,year,city,style,age_group,continent from event where duplicate_of is null'):
            if style in st: s.E[i] = dict(id=i, name=n, level=lv, date=d, year=y, city=city, st=st[style], ag=ag, cont=co); s.by[y, st[style]].append(i)
        for i, e, lab, kg, vet in con.execute('select id,event_id,weight_label,weight_kg,vet_cat from division where is_team=0'):
            k, up, v = weight(lab, kg); s.div[e].append((i, kg if kg is not None else k, up, vet or v, lab))
        s.fit = collections.defaultdict(set)   # verseny -> {(személy, kg)}
        for p, X in db.ev.items():
            for x in X: s.fit[x.event].add((p, x.kg))
        s.who = collections.defaultdict(list)   # (fogásnem, (személy, kg)) -> versenyek
        for e, F in s.fit.items():
            if e in s.E:
                for f in F: s.who[s.E[e]['st'], f].append(e)
        s.pair = collections.defaultdict(list)
        for i, d, a, b, w, r, sa, sb, dur in con.execute('select id,division_id,athlete_a,athlete_b,winner_side,round,score_a,score_b,duration from bout'):
            if a and b:
                a, b = db.p(a), db.p(b)
                if a != b: s.pair[d, frozenset((a, b))].append(dict(id=i, w=a if w == 'a' else b if w == 'b' else None, rd=r, sc={a: sa, b: sb}, dur=dur))
    def overlap(s, e, fit):
        q = s.fit[e]; return len(q & fit) / min(len(q), len(fit)) if min(len(q), len(fit)) >= 5 else None

    def event(s, name, year, st, ag, level=None, cont=None, city=None, date=None, fit=(), skip=()):
        """fit: a forrás már felismert versenyzői {(személy, kg)}. Ha van, a névsor is számít: érdemes a versenyzők
        felismerése után még egyszer meghívni, mert a rossz évvel vagy korosztállyal írt kettőzést csak ez fogja meg."""
        if st not in STYLES: return 'új', None, 'nem kért szakág: ne töltsd be'
        fit = set(fit); C = []
        for i in s.by[year, st]:
            e = s.E[i]
            if i in skip or e['ag'] != ag: continue
            c = same_city(city, e['city']); d = days(date, e['date'])
            title = kind(name) == kind(e['name']) and (same_name(name, e['name']) or (level in (1, 2) and e['level'] == level))
            place = c is not False and (d is None or d <= (14 if fit else 7))          # nem mond ellent
            C.append(dict(id=i, title=title, place=place, c=c, d=d, o=s.overlap(i, fit) if fit else None))
        low = lambda x: x['o'] is not None and x['o'] < .15             # összevethető a névsor, de alig van közös
        sure = [x for x in C if x['title'] and x['place'] and not low(x) and (x['c'] or x['d'] is not None or level in (1, 2, 3))]
        big = [x for x in sure if x['o'] is not None and x['o'] >= .5]
        if not big and any(x['o'] is not None for x in sure): return 'átnézni', [x['id'] for x in sure], 'azonos verseny és hely, de a névsor csak részben közös'
        big = big or sure
        if len(big) == 1: return 'azonos', big[0]['id'], 'azonos év, verseny és hely' + (f", {big[0]['o']:.0%} közös névsor" if big[0]['o'] is not None else '')
        if len(big) > 1: return 'átnézni', [x['id'] for x in big], 'több ilyen verseny is van'
        # azonos névsor bármely évben, korosztályban, néven
        n = collections.Counter(e for f in fit for e in s.who[st, f] if e not in skip)
        same = [e for e, m in n.most_common(5) if m >= 8 and m / min(len(s.fit[e]), len(fit)) >= .6]
        if same: return 'átnézni', same, 'nagyrészt azonos névsor más néven, évben vagy korosztályban'
        W = [x['id'] for x in C if (x['title'] and x['place']) or (x['title'] and x['c'] and not low(x)) or (x['c'] and x['d'] is not None and x['d'] <= 3 and not low(x))]
        if W: return 'átnézni', W, 'hasonló verseny ugyanabban az évben'
        return 'új', None, 'nincs ilyen verseny'

    def division(s, event, label, kg=None, vet=None, people=(), skip=()):
        """people: a forrás szerint itt induló, már felismert versenyzők"""
        k, up, v = weight(label, kg); vet = vet or v; people = set(people)
        D = [x for x in s.div[event] if x[0] not in skip and x[3] == vet]
        n = {x[0]: len(people & s.db.roster[x[0]]) for x in D}
        ex = [x for x in D if x[1] is not None and k is not None and abs(x[1] - k) < .05]
        if len(ex) > 1: ex = [x for x in ex if x[2] == up] or ex     # 85 kg és +85 kg két külön csoport
        elif ex and ex[0][2] != up and any(x[1] is not None and x[1] > k for x in D): ex = []
        top = max((x for x in D if x[1] is not None), key=lambda x: (x[1], x[2]), default=None)
        if not ex and up and top and k is not None and top[1] >= k: ex = [top]     # „+97” = az adott verseny legfelső súlycsoportja (pl. 125/130)
        if not ex and top and top[2] and k is not None and k > top[1]: ex = [top]  # „130” nálunk „+100”
        other = [i for i, m in n.items() if m >= 2 and i not in [x[0] for x in ex]]
        if len(ex) == 1:
            if other and n[ex[0][0]] < 2: return 'átnézni', [ex[0][0]] + other, 'a súly egyezik, de az indulók egy másik súlycsoportban vannak'
            return 'azonos', ex[0][0], 'azonos súly' if ex[0][1] == k else 'legfelső súlycsoport'
        if len(ex) > 1: return 'átnézni', [x[0] for x in ex], 'két azonos súlyú csoport van'
        if other: return ('azonos', other[0], 'más súlyszám, de legalább két közös induló') if len(other) == 1 and max(n.values()) >= .5 * len(people) else ('átnézni', other, 'más súlyszám, közös indulók')
        if k is None: return 'átnézni', [x[0] for x in D], 'nincs értelmezhető súly'
        return ('átnézni', [x[0] for x in D], 'nincs ilyen súlycsoport, de a versenynek már van listája') if len(D) >= 5 else ('új', None, 'nincs ilyen súlycsoport')

    def bout(s, div, a, b, winner=None, rd=None, score=None, duration=None, skip=(), pending=()):
        """a, b, winner: személyek; score: (a pontja, b pontja). pending: az ugyanebben a betöltésben már felvett mérkőzések."""
        a, b = s.db.p(a), s.db.p(b); winner = s.db.p(winner) if winner else None
        if a == b: return 'átnézni', [], 'mindkét oldalon ugyanaz a versenyző'
        X = [x for x in s.pair[div, frozenset((a, b))] if x['id'] not in skip] + [x for x in pending if {x['a'], x['b']} == {a, b} and x['div'] == div]
        if not X: return 'új', None, 'ez a pár itt még nincs meg'
        key = lambda r: re.sub(r'\W', '', {'gold': 'final', '1/8 finals': 'r16', 'round of 16': 'r16', 'round of 32': 'r32', '1/16 finals': 'r32', 'quarterfinals': 'qf', 'semifinals': 'sf', 'bronze medal match': 'bronze'}.get((r or '').lower(), (r or '').lower()))
        res = lambda x: None if x['w'] is None or winner is None else x['w'] == winner
        def sc(x):
            if score is None or None in score or None in x['sc'].values(): return None
            return (x['sc'][a], x['sc'][b]) == tuple(score)
        ids = [x['id'] for x in X]
        if rd is None or any(x['rd'] is None for x in X):
            if any(res(x) is not False for x in X): return 'azonos', next(x['id'] for x in X if res(x) is not False), 'a pár már megvan, valamelyik oldalon nincs forduló'
            return 'átnézni', ids, 'a pár megvan, de a győztes eltér'
        for x in X:
            if key(x['rd']) == key(rd):
                if res(x) is False or sc(x) is False: return 'átnézni', ids, 'azonos forduló, de más győztes vagy eredmény'
                return 'azonos', x['id'], 'azonos pár és forduló'
        if any(res(x) is not False and sc(x) and any(score) for x in X): return 'átnézni', ids, 'más forduló, de pontra azonos eredmény (átvitt eredmény lehet)'
        if any(res(x) is not False and sc(x) is not False for x in X) and (score is None or None in score or not any(score)): return 'átnézni', ids, 'más forduló, azonos győztes, összevethető eredmény nélkül'
        return 'új', None, 'visszavágó: más forduló és más eredmény'
