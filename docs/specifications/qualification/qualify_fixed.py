"""NB-ICS/0.3 isolated primitive qualification; standard library only."""
from contextlib import closing
import concurrent.futures
import hashlib
import json
import math
import pathlib
import platform
import sqlite3
import tempfile
import unittest

class Qualification(unittest.TestCase):
    def test_sha256(self):
        self.assertEqual(hashlib.sha256(b"abc").hexdigest(), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    def test_arithmetic(self):
        self.assertEqual(sum(range(101)), 5050)
    def test_numeric(self):
        self.assertTrue(math.isclose(math.sqrt(2)**2, 2))
    def test_json(self):
        value = {"a": [1, True, None]}
        self.assertEqual(json.loads(json.dumps(value)), value)
    def test_invalid_json(self):
        with self.assertRaises(json.JSONDecodeError):
            json.loads('{"a":')
    def test_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)/"artifact"
            p.write_bytes(b"NB-ICS/0.3")
            self.assertEqual(p.read_bytes(), b"NB-ICS/0.3")
            self.assertNotEqual(hashlib.sha256(p.read_bytes()).digest(), hashlib.sha256(b"tampered").digest())
    def test_atomic_consume_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)/"grants.db"
            with closing(sqlite3.connect(p)) as c, c:
                c.execute("create table grants(id integer primary key, used integer)")
                c.execute("insert into grants values(1,0)")
            def consume(i):
                with closing(sqlite3.connect(p, timeout=10)) as c, c:
                    return c.execute("update grants set used=1 where id=1 and used=0").rowcount
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as e:
                results = list(e.map(consume, range(16)))
            self.assertEqual(sum(results), 1)
            self.assertEqual(consume(0), 0)
    def test_rollback(self):
        with closing(sqlite3.connect(":memory:")) as c, c:
            c.execute("create table events(id integer primary key)")
            try:
                with c:
                    c.execute("insert into events values(1)")
                    raise RuntimeError("injected failure")
            except RuntimeError:
                pass
            self.assertEqual(c.execute("select count(*) from events").fetchone()[0], 0)

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Qualification)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps({"schema":"NB-QUAL-RESULT/0.1","scope":"isolated primitives only","python":platform.python_version(),"platform":platform.system(),"source_sha256":hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),"tests":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped),"success":result.wasSuccessful()}))
    raise SystemExit(0 if result.wasSuccessful() else 1)
