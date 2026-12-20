PRAGMA foreign_keys=ON;
CREATE TABLE source(id INTEGER PRIMARY KEY, kind TEXT, url TEXT, fetched TEXT, confirmed INTEGER);
CREATE TABLE athlete(id INTEGER PRIMARY KEY, uww_spid TEXT UNIQUE, display_name TEXT, name_key TEXT, family_name TEXT, given_name TEXT,
  sex TEXT, birth_year INTEGER, olympedia_id TEXT, wikidata_id TEXT, is_team INTEGER DEFAULT 0, canonical_name TEXT, name_source TEXT);
CREATE TABLE athlete_alias(id INTEGER PRIMARY KEY, athlete_id INTEGER REFERENCES athlete, alias TEXT, name_key TEXT, source_id INTEGER REFERENCES source);
CREATE TABLE athlete_nation(athlete_id INTEGER REFERENCES athlete, nation TEXT, date_from TEXT, date_to TEXT);
CREATE TABLE event(id INTEGER PRIMARY KEY, uww_wkid TEXT UNIQUE, name TEXT, level INTEGER, date TEXT, year INTEGER, city TEXT, country TEXT,
  style TEXT, age_raw TEXT, age_group TEXT, continent TEXT, style_group TEXT, duplicate_of INTEGER, age_limit INTEGER, age_label TEXT, age_src TEXT);
CREATE TABLE division(id INTEGER PRIMARY KEY, event_id INTEGER REFERENCES event, uww_gkl INTEGER, weight_label TEXT, weight_kg REAL,
  n_ranked INTEGER, n_entries INTEGER, is_team INTEGER DEFAULT 0, vet_cat TEXT, bouts_status TEXT CHECK(bouts_status IN ('none','partial','full')));
CREATE TABLE placement(id INTEGER PRIMARY KEY, division_id INTEGER REFERENCES division, athlete_id INTEGER REFERENCES athlete, rank INTEGER,
  nation TEXT, source_id INTEGER REFERENCES source, confirmed INTEGER);
CREATE TABLE bout(id INTEGER PRIMARY KEY, division_id INTEGER REFERENCES division, round TEXT, athlete_a INTEGER REFERENCES athlete,
  athlete_b INTEGER REFERENCES athlete, winner INTEGER REFERENCES athlete, score_a INTEGER, score_b INTEGER, cp_a INTEGER, cp_b INTEGER,
  victory_type TEXT, duration TEXT, source_id INTEGER REFERENCES source, confirmed INTEGER,
  a_name TEXT, b_name TEXT, a_nation TEXT, b_nation TEXT, match_confidence TEXT, duration_s INTEGER, winner_side TEXT, match_no INTEGER, a_bad REAL, b_bad REAL, a_bad_total REAL, b_bad_total REAL, judges TEXT, victory_raw TEXT, victory_desc TEXT, result_raw TEXT, a_periods TEXT, b_periods TEXT);
CREATE TABLE identity_review(athlete_a INTEGER, athlete_b INTEGER, reason TEXT, decision TEXT);
CREATE TABLE change_log(id INTEGER PRIMARY KEY, at TEXT, tbl TEXT, row_id INTEGER, field TEXT, old TEXT, new TEXT, source_id INTEGER);
CREATE INDEX ix_pl_ath ON placement(athlete_id); CREATE INDEX ix_pl_div ON placement(division_id);
CREATE INDEX ix_div_ev ON division(event_id); CREATE INDEX ix_ath_key ON athlete(name_key);
