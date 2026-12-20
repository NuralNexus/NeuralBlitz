"""Reference lease ledger; fencing applies to ledger writes, not external effects."""
import sqlite3,time,tempfile,pathlib,unittest,subprocess,sys,concurrent.futures
from contextlib import closing
class Ledger:
 def __init__(self,p):
  self.p=p
  with closing(sqlite3.connect(p)) as c,c:
   c.execute("create table if not exists jobs(id text primary key, owner text, fence integer, expiry real, deadline real, state text)")
 def acquire(self,j,o,now,ttl,deadline):
  if not 0<ttl or not now<deadline:return None
  with closing(sqlite3.connect(self.p)) as c,c:
   c.execute("begin immediate")
   r=c.execute("select fence,expiry,state,deadline from jobs where id=?",(j,)).fetchone()
   if r:return None # unknown work must be reconciled, never automatically reassigned
   c.execute("insert into jobs values(?,?,?,?,?,'ACTIVE')",(j,o,1,min(now+ttl,deadline),deadline))
   return 1
 def renew(self,j,o,f,now,ttl):
  if ttl<=0:return False
  with closing(sqlite3.connect(self.p)) as c,c:
   return c.execute("update jobs set expiry=min(?,deadline) where id=? and owner=? and fence=? and state='ACTIVE' and expiry>? and deadline>?",(now+ttl,j,o,f,now,now)).rowcount==1
 def finish(self,j,o,f,now):
  with closing(sqlite3.connect(self.p)) as c,c:
   return c.execute("update jobs set state='DONE' where id=? and owner=? and fence=? and state='ACTIVE' and expiry>? and deadline>?",(j,o,f,now,now)).rowcount==1
 def recover(self,now):
  with closing(sqlite3.connect(self.p)) as c,c:
   return c.execute("update jobs set state='UNKNOWN',fence=fence+1 where state='ACTIVE' and (expiry<=? or deadline<=?)",(now,now)).rowcount
 def state(self,j):
  with closing(sqlite3.connect(self.p)) as c:return c.execute("select state,fence from jobs where id=?",(j,)).fetchone()
class Tests(unittest.TestCase):
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.l=Ledger(pathlib.Path(self.d.name)/'db')
 def tearDown(self):self.d.cleanup()
 def start(self):return self.l.acquire('j','a',100,5,110)
 def test_race(self):
  with concurrent.futures.ThreadPoolExecutor(16) as e:r=list(e.map(lambda i:self.l.acquire('j',str(i),100,5,110),range(16)))
  self.assertEqual(r.count(1),1)
 def test_owner(self):
  self.start();self.assertFalse(self.l.finish('j','b',1,101))
 def test_fence(self):
  self.start();self.assertFalse(self.l.finish('j','a',0,101))
 def test_renew(self):
  self.start();self.assertTrue(self.l.renew('j','a',1,104,20));self.assertTrue(self.l.finish('j','a',1,109))
 def test_deadline(self):
  self.start();self.l.renew('j','a',1,104,20);self.assertFalse(self.l.finish('j','a',1,110))
 def test_recovery(self):
  self.start();self.assertEqual(self.l.recover(104),0);self.assertEqual(self.l.recover(105),1);self.assertEqual(self.l.state('j'),('UNKNOWN',2));self.assertFalse(self.l.finish('j','a',1,106));self.assertIsNone(self.l.acquire('j','b',106,5,120))
 def test_completed(self):
  self.start();self.assertTrue(self.l.finish('j','a',1,101));self.assertEqual(self.l.recover(200),0)
 def test_timeout(self):
  p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'])
  try:
   with self.assertRaises(subprocess.TimeoutExpired):p.wait(timeout=.2)
  finally:p.kill();p.wait(timeout=5)
  self.assertNotEqual(p.returncode,0)
if __name__=='__main__':unittest.main(verbosity=2)
