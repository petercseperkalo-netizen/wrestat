"""Állandó teszt kis, kitalált adatbázison. Futtatás: python3 pipeline/identity/test_felismero.py"""
import os, sqlite3, tempfile, unittest
from felismero import Db, name_match, plain
from verseny import Events, weight
from ismetles import check

SCHEMA = '''create table athlete(id integer primary key, canonical_name, display_name, uww_spid, is_team default 0);
create table person_map(athlete_id, person_id); create table athlete_birth(athlete_id, birth_date, status);
create table event(id integer primary key, name, level, date, year, city, style, age_group, continent, duplicate_of);
create table division(id integer primary key, event_id, weight_label, weight_kg, vet_cat, is_team default 0);
create table placement(division_id, athlete_id, nation, rank); create table source(id integer primary key, kind);
create table bout(id integer primary key, division_id, athlete_a, athlete_b, a_name, b_name, a_nation, b_nation, source_id, winner_side, round, score_a, score_b, duration);'''
MEN = [(1, 'Ivan Medved', 'BUL'), (2, 'Frans Snijders', 'NED'), (3, 'Peter Halmos', 'HUN'), (4, 'Karl Brunner', 'AUT'), (5, 'Olaf Lindgren', 'SWE'), (6, 'Marek Zielonka', 'POL'), (7, 'Pavel Hruska', 'TCH'), (8, 'Luigi Tarantino', 'ITA'), (9, 'Jean Moreau', 'FRA')]
# háttérmezőny, hogy a nevek gyakorisága ne hasson: 40 magyar, csupa különböző névvel
FILL = [(100 + i, f'{a}{b} {c}{d}', 'HUN') for i, (a, b, c, d) in enumerate((k + 'un', m + 'or', v + 'ab', z + 'ek') for k, m, v, z in zip('BDFGKLMNPR' * 4, 'BBBBBBBBBBDDDDDDDDDDFFFFFFFFFFGGGGGGGGGG'.lower(), 'RSTVZBDFGK' * 4, 'kkkkkkkkkkllllllllllmmmmmmmmmmnnnnnnnnnn'))]
def make(path, extra=''):
    c = sqlite3.connect(path); c.executescript(SCHEMA); c.execute("insert into source values(1,'final_book')")
    c.executemany('insert into athlete(id,canonical_name,display_name) values(?,?,?)', [(i, n, n) for i, n, _ in MEN + FILL])
    c.executemany('insert into event values(?,?,?,?,?,?,?,?,?,null)', [(1, 'World Championship', 2, '1985-08-10', 1985, 'Kolbotn', 'Greco-Roman', 'senior', None), (2, 'World Cup', 6, '1985-11-10', 1985, 'Lund', 'Greco-Roman', 'senior', None), (3, 'European Championship', 3, '1986-04-20', 1986, 'Athens', 'Greco-Roman', 'senior', 'EUR')])
    c.executemany('insert into division(id,event_id,weight_label,weight_kg) values(?,?,?,?)', [(1, 1, '74 kg', 74), (2, 1, '82 kg', 82), (3, 2, '74 kg', 74), (4, 3, '74 kg', 74)])
    c.executemany('insert into placement values(?,?,?,?)', [(1, i, n, r) for r, (i, _, n) in enumerate(MEN, 1)] + [(4, 1, 'BUL', 1), (4, 3, 'HUN', 2)] + [(3, i, n, None) for i, _, n in FILL])
    c.execute("insert into bout values(1,1,1,3,'Ivan Medved','Peter Halmos','BUL','HUN',1,'a','final',5,2,null)")
    c.executescript(extra); c.commit(); c.close()

class T(unittest.TestCase):
    @classmethod
    def setUpClass(s):
        s.dir = tempfile.TemporaryDirectory(); s.path = os.path.join(s.dir.name, 'a.sqlite'); make(s.path)
        s.db = Db(s.path); s.con = sqlite3.connect(s.path); s.V = Events(s.db, s.con); s.list = {(i, 74) for i, *_ in MEN}
    @classmethod
    def tearDownClass(s): s.con.close(); s.dir.cleanup()
    def r(s, *a, **k): return s.db.resolve(*a, **k)[:2]
    def test_nevek(self):
        self.assertEqual(name_match(plain('Schukri Ljutwiew'), plain('Shukri Lyutviev')), 'A')
        self.assertIsNone(name_match(plain('Peter Halmos'), plain('Peter Brunner')))
    def test_versenyzo(self):
        self.assertEqual(self.r('Peter Halmos', 'HUN', 1987, 'GR', 'senior', 74), ('azonos', 3))
        self.assertEqual(self.r('Peter Halmos', 'HUN', 1987, 'WW', 'senior', 72)[0], 'új')                       # más nem
        self.assertEqual(self.r('Peter Halmos', 'HUN', 1985, 'GR', 'senior', 82, event=1, div=2)[0], 'új')       # ugyanott más súlyban indult
        self.assertEqual(self.r('Sneijders', 'NED', 1986, 'GR', 'senior', 74), ('átnézni', [2]))                 # egyetlen név, egy betű: csak jelölt
        self.assertEqual(self.r('Medwedew', 'BUL', 1985, 'GR', 'senior', 74, event=1, div=1)[0], 'átnézni')      # országa rajta van a listán: soha nem új
        self.assertEqual(self.r('Aldo Bianchi', 'ITA', 1986, 'GR', 'senior', 74), ('új', None))
    def test_egyutt(self):
        self.assertTrue(self.db.group_ok([(1, 1, 1985, 'GR', 'senior', None)], 3)); self.assertEqual(self.db.group_ok([(9, 9, 1987, 'GR', 'senior', None)], 3), '')
    def test_verseny(self):
        e = lambda *a, **k: self.V.event(*a, **k)[:2]
        self.assertEqual(e('World Championships', 1985, 'GR', 'senior', level=2, city='Kolbotn', date='1985-08-08'), ('azonos', 1))
        self.assertEqual(e('World Cup', 1985, 'GR', 'senior', level=6, city='Lund', date='1985-11-10'), ('azonos', 2))
        self.assertEqual(e('Nordic Championship', 1985, 'GR', 'senior', level=6, city='Oslo', date='1985-03-01'), ('új', None))
        self.assertEqual(e('World Championship', 1995, 'GR', 'senior', level=2, city='Prague', fit=self.list), ('átnézni', [1]))   # rossz évvel írt kettőzés
        self.assertEqual(self.V.event('Belt World Championship', 1985, 'BELT', 'senior')[0], 'új')
    def test_sulycsoport(self):
        self.assertEqual(weight('Vet B +100 kg'), (100.0, True, 'B'))
        self.assertEqual(self.V.division(1, '74')[:2], ('azonos', 1)); self.assertEqual(self.V.division(1, '57 kg')[:2], ('új', None))
    def test_merkozes(self):
        b = lambda *a, **k: self.V.bout(*a, **k)[0]
        self.assertEqual(b(1, 3, 1, 1), 'azonos')                                  # felcserélt oldalak, forduló nélkül
        self.assertEqual(b(1, 1, 3, 1, 'round 2', (5, 2)), 'átnézni')              # átvitt eredmény
        self.assertEqual(b(1, 1, 3, 3, 'round 2', (1, 4)), 'új')                   # valódi visszavágó
        self.assertEqual(b(1, 1, 4, 1), 'új')
    def test_betoltes_utan(self):
        p = os.path.join(self.dir.name, 'b.sqlite')
        make(p, """insert into athlete(id,canonical_name,display_name) values(20,'Peter Halmos','Peter Halmos'),(21,'Aldo Bianchi','Aldo Bianchi');
          insert into event values(9,'World Cup',6,'1985-11-10',1985,'Lund','Greco-Roman','senior',null,null); insert into division(id,event_id,weight_label,weight_kg) values(9,9,'74 kg',74),(10,3,'74 kg',74);
          insert into placement values(9,20,'HUN',1),(9,21,'ITA',2); insert into bout values(2,1,3,1,'Peter Halmos','Ivan Medved','HUN','BUL',1,'b',null,null,null,null);""")
        n, R = check(p, self.path); ids = {k: [x['uj'] for x in l] for k, l in R.items()}
        self.assertEqual(ids, {('verseny', 'azonos'): [9], ('súlycsoport', 'átnézni'): [10], ('mérkőzés', 'azonos'): [2], ('versenyző', 'azonos'): [20]})
        self.assertEqual(dict(check(self.path, self.path)[1]), {})
if __name__ == '__main__': unittest.main()
