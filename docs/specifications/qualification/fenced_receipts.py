"""Reference transactional fencing and receipt chain. No external dispatch."""
import sqlite3,time,json,hashlib,tempfile,pathlib,unittest
from contextlib import closing
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(enc(x)).hexdigest()
class Ledger:
 def __init__(self,p,key):
  self.p=p;self.key=key
  with closing(sqlite3.connect(p)) as c,c:
   c.executescript("create table if not exists jobs(nonce text primary key,owner text,fence integer,expiry integer,state text);create table if not exists receipts(seq integer primary key,body text,sig text);")
 def claim(self,n,o,expiry,now):
  if expiry<=now:return False
  with closing(sqlite3.connect(self.p)) as c,c:
   return c.execute("insert or ignore into jobs values(?,?,1,?,'ACTIVE')",(n,o,expiry)).rowcount==1
 def append(self,c,n,state,fence):
  prev=c.execute("select body,sig from receipts order by seq desc limit 1").fetchone()
  b=dict(nonce=n,state=state,fence=fence,previous=digest(list(prev)) if prev else None)
  body=enc(b).decode();sig=self.key.sign(b'NB-FENCE-RECEIPT/0.1\0'+body.encode()).hex()
  c.execute("insert into receipts(body,sig) values(?,?)",(body,sig))
 def finish(self,n,o,f,now,state):
  if state not in ('ACCEPTED','REJECTED'):return False
  with closing(sqlite3.connect(self.p)) as c,c:
   c.execute('begin immediate')
   if not c.execute("update jobs set state=? where nonce=? and owner=? and fence=? and expiry>? and state='ACTIVE'",(state,n,o,f,now)).rowcount:return False
   self.append(c,n,state,f);return True
 def recover(self,now):
  with closing(sqlite3.connect(self.p)) as c,c:
   c.execute('begin immediate')
   rows=c.execute("select nonce,fence from jobs where state='ACTIVE' and expiry<=?",(now,)).fetchall()
   for n,f in rows:
    c.execute("update jobs set state='UNKNOWN',fence=fence+1 where nonce=?",(n,));self.append(c,n,'UNKNOWN',f+1)
   return len(rows)
 def receipts(self):
  with closing(sqlite3.connect(self.p)) as c:return c.execute("select body,sig from receipts order by seq").fetchall()
def verify(rows,pub,head,count):
 if len(rows)!=count:return False
 prev=None
 try:
  for b,s in rows:
   pub.verify(bytes.fromhex(s),b'NB-FENCE-RECEIPT/0.1\0'+b.encode())
   if json.loads(b)['previous']!=prev:return False
   prev=digest([b,s])
 except (InvalidSignature,ValueError,KeyError):return False
 return prev==head
class Tests(unittest.TestCase):
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.k=Ed25519PrivateKey.generate();self.l=Ledger(pathlib.Path(self.d.name)/'db',self.k)
 def tearDown(self):self.d.cleanup()
 def chain(self):
  for n,s in [('a','REJECTED'),('b','ACCEPTED')]:
   self.assertTrue(self.l.claim(n,'w',20,10));self.assertTrue(self.l.finish(n,'w',1,11,s))
  return self.l.receipts()
 def test_chain(self):
  r=self.chain();self.assertTrue(verify(r,self.k.public_key(),digest(list(r[-1])),2))
 def test_truncate(self):
  r=self.chain();self.assertFalse(verify(r[:1],self.k.public_key(),digest(list(r[-1])),2))
 def test_reorder(self):
  r=self.chain();self.assertFalse(verify(r[::-1],self.k.public_key(),digest(list(r[-1])),2))
 def test_stale(self):
  self.l.claim('a','w',20,10);self.assertEqual(self.l.recover(20),1);self.assertFalse(self.l.finish('a','w',1,21,'ACCEPTED'));self.assertFalse(self.l.claim('a','x',30,21));self.assertEqual(json.loads(self.l.receipts()[0][0])['fence'],2)
 def test_owner(self):
  self.l.claim('a','w',20,10);self.assertFalse(self.l.finish('a','x',1,11,'ACCEPTED'));self.assertEqual(self.l.receipts(),[])
 def test_atomic_rollback(self):
  self.l.claim('a','w',20,10);original=self.l.append
  def fail(*a):raise RuntimeError('injected')
  self.l.append=fail
  with self.assertRaises(RuntimeError):self.l.finish('a','w',1,11,'ACCEPTED')
  self.l.append=original;self.assertTrue(self.l.finish('a','w',1,12,'ACCEPTED'));self.assertEqual(len(self.l.receipts()),1)
 def test_active(self):
  self.l.claim('a','w',20,10);self.assertEqual(self.l.recover(19),0)
if __name__=='__main__':unittest.main(verbosity=2)
