"""Offline, standard library only. python -B test_cross_area_scope.py [-v]
Optional: python -B test_cross_area_scope.py --census stripped.json
Only the original, byte-pinned five-field neutral JSON is accepted. The
external receipt records an independent check, not a default test result.
Bounded contains only the measure projection of 76 Justice questions plus
47 separate amendment questions. Additional stage controls do not enlarge it.
"""
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(items):
    result = dict(items)
    require(len(result) == len(items), "duplicate field")
    return result


def read(raw, pin):
    require(sha256(raw).hexdigest() == pin, "wrong edition")
    return json.loads(raw, object_pairs_hook=unique)


DATA = read(Path(__file__).with_name("cross_area_scope.json").read_bytes(),
            "83f639e79bac5c7bb82327af263f1f49947d556f1ee6f7a63bbcf2543cee28cd")
EXPECTED = DATA["expected_external"]
CUES = set(DATA["cue_keys"])
PARENTS = set(DATA["parents"])
FIELDS = {"id", "question", "measure", "date", "outcome"}
KEYS = {f"house:{118+i//2}:{1+i%2}:{n}": str(2023+i)+str(n)
        for i, size in enumerate(DATA["annual"]) for n in range(1, size+1)}


def project(rows):
    out = {}
    for row in rows:
        require(set(row) == FIELDS, "unexpected schema")
        key = KEYS.get(row["id"])
        require(key and key not in out, "duplicate or invalid action")
        day = row["date"]
        if day is not None:
            require(date.fromisoformat(day).isoformat() == day and
                    day[:4] == key[:4], "session date")
        measure = row["measure"]
        if measure is not None:
            require(re.fullmatch(row["id"].split(":")[1] +
                                 r"(?:hr|s|[hs](?:jres|conres|res))[1-9]\d*", measure),
                    "canonical measure")
        out[key] = row
    return out


def match(projection):
    hits = {key for key, parent in projection.items() if parent in PARENTS}
    return dict(checked=len(projection), matched=len(hits),
                cued=len(hits & CUES), uncued=sorted(hits - CUES))


def evidence(key, row, sources, excerpt=False):
    ref = DATA["actions"][key]
    require(set(row) == FIELDS and all(row[f] == ref[f] for f in FIELDS),
            "action mismatch")
    require(sources == ref["sources"], "wrong stage, locator or content")
    if excerpt:
        sources = [s for s in sources if s["kind"] == "excerpt"]
        require(sources, "verbatim source unavailable")
    return sources


def full(raw):
    rows = project(read(raw, EXPECTED["census_sha256"]))
    require(set(rows) == set(KEYS.values()), "incomplete census")
    measures = {k: v["measure"] for k, v in rows.items()}
    require(all(measures[k] == m for k, m in DATA["bounded"].items()),
            "projection disagreement")
    for key, action in DATA["actions"].items():
        evidence(key, rows[key], action["sources"])
    result = match(measures)
    require(result == dict(checked=1949, matched=14, cued=10,
                           uncued=EXPECTED["uncued"]), "external receipt mismatch")
    return result


class Scope(unittest.TestCase):
    def setUp(self):
        self.rows = {k: {f: v[f] for f in FIELDS} for k, v in DATA["actions"].items()}

    def test_bounds(self):
        self.assertEqual((len(KEYS), len(CUES), len(PARENTS)), (1949, 64, 9))
        self.assertTrue(CUES <= set(KEYS.values()))
        q = DATA["bounded"]
        justice = set(DATA["justice_keys"])
        self.assertEqual((len(justice), len(q.keys()-justice)), (76, 47))
        self.assertEqual(justice & CUES, {"2024215","202425","202542","202694","202696"})
        self.assertEqual(len(q.keys()-CUES), 118)
        self.assertEqual(match(q), dict(checked=123, matched=6, cued=3,
                                        uncued=["2023688","202424","202427"]))
        self.assertNotIn("202426", q)
        self.assertEqual(EXPECTED["uncued"], ["2023688","202424","202426","202427"])
        self.assertEqual(EXPECTED["matched"], EXPECTED["cued"]+len(EXPECTED["uncued"]))

    def test_stages(self):
        self.assertEqual(project(self.rows.values()), self.rows)
        for k, row in self.rows.items():
            a = DATA["actions"][k]
            self.assertEqual(a["clerk"], "https://clerk.house.gov/Votes/"+k)
            evidence(k, row, a["sources"])
        def quotes(k):
            return [x["content"] for x in evidence(
                k, self.rows[k], DATA["actions"][k]["sources"], True)]
        self.assertIn(quotes("202423")[0], quotes("202425")[0])
        self.assertIn("actively assisting, or", quotes("202424")[0])
        self.assertEqual(quotes("202426")[0], quotes("202426")[1])
        self.assertIn("covered COVID offense", quotes("202426")[0])
        self.assertIn("$690,410,959", quotes("2023658")[0])
        with self.assertRaises(ValueError):
            quotes("2026310")

    def test_conflicts(self):
        a = self.rows["202424"]
        for field, wrong in dict(date="2024-01-31", measure="118hr6678",
                                 outcome="Agreed to", question="On Passage",
                                 id="house:118:2:26").items():
            self.assertRaises(ValueError, evidence, "202424", {**a,field:wrong},
                              DATA["actions"]["202424"]["sources"])
        for k in ("202423","202425","202426"):
            self.assertRaises(ValueError, evidence, "202424", a, DATA["actions"][k]["sources"])
        altered = deepcopy(DATA["actions"]["2026310"]["sources"])
        altered[0]["kind"] = "excerpt"
        self.assertRaises(ValueError, evidence, "2026310", self.rows["2026310"], altered, True)
        self.assertRaises(ValueError, project, [a,a])
        self.assertRaises(ValueError, project, [dict(a,measure="119hr5585")])
        self.assertRaises(ValueError, project, [dict(a,extra=True)])
        self.assertRaises(ValueError, full, json.dumps(self.rows).encode())


if __name__ == "__main__":
    if sys.argv[1:2] == ["--census"]:
        require(len(sys.argv) == 3, "expected one census")
        print(json.dumps(full(Path(sys.argv[2]).read_bytes()), sort_keys=True))
    else:
        print("Bounded only:", match(DATA["bounded"]))
        unittest.main()
