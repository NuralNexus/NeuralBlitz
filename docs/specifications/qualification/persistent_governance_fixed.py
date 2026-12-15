"""Persistent governance reference, not a production service."""
from contextlib import closing
import sqlite3,tempfile,pathlib,time,json,hashlib,unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from cryptography.exceptions import InvalidSignature
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def h(x):return hashlib.sha256(enc(x)).hexdigest()
def pin(k):return hashlib.sha256(k.public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
class Ledger:
 def __init__(self,path):
  self.path=path
  with closing(sqlite3.connect(path)) as c, c:
   c.executescript("create table if not exists keys(pin text primary key, revoked integer not null);create table if not exists grants(nonce text primary key, digest text not null, state text not null);")
 def trust(self,p):
  with closing(sqlite3.connect(self.path)) as c, c:c.execute('insert into keys values(?,0)',(p,))
 def revoke(self,p):
  with closing(sqlite3.connect(self.path)) as c, c:c.execute('update keys set revoked=1 where pin=?',(p,))
 def consume(self,g,s,k):
  if set(g)!={'nonce','model','prompt_sha256','budget','expiry','effect','signer'}:return False
  if any(type(g[x])!=str or not g[x] for x in ('nonce','model','prompt_sha256','signer')):return False
  if any(type(g[x])!=int for x in ('budget','expiry','effect')):return False
  if not 1<=g['budget']<=64 or g['effect']!=0 or g['signer']!=pin(k):return False
  try:k.verify(s,b'NB-GOV/0.3\0'+enc(g))
  except InvalidSignature:return False
  with closing(sqlite3.connect(self.path)) as c, c:
   c.execute('begin immediate')
   if g['expiry']<=time.time() or c.execute('select revoked from keys where pin=?',(pin(k),)).fetchone()!=(0,):return False
   return c.execute("insert or ignore into grants values(?,?,'CONSUMED')",(g['nonce'],h(g))).rowcount==1
 def finish(self,n):
  with closing(sqlite3.connect(self.path)) as c, c:return c.execute("update grants set state='COMPLETED' where nonce=? and state='CONSUMED'",(n,)).rowcount==1
 def recover(self):
  with closing(sqlite3.connect(self.path)) as c, c:return c.execute("update grants set state='UNKNOWN' where state='CONSUMED'").rowcount
 def state(self,n):
  with closing(sqlite3.connect(self.path)) as c, c:return c.execute('select state from grants where nonce=?',(n,)).fetchone()
def verify_chain(rows,k,expected_head,expected_count):
 if len(rows)!=expected_count:return False
 prev=None
 try:
  for r in rows:
   k.verify(bytes.fromhex(r['sig']),b'NB-CHAIN/0.1\0'+enc(r['body']))
   if r['body']['previous']!=prev:return False
   prev=h(r)
 except (InvalidSignature,ValueError,KeyError,TypeError):return False
 return prev==expected_head
class Tests(unittest.TestCase):
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.d.name)/'ledger.db';self.l=Ledger(self.p);self.k=Ed25519PrivateKey.generate();self.pub=self.k.public_key();self.l.trust(pin(self.pub))
 def tearDown(self):self.d.cleanup()
 def grant(self,**kw):
  g=dict(nonce='n1',model='qwen',prompt_sha256='a'*64,budget=16,expiry=int(time.time())+60,effect=0,signer=pin(self.pub));g.update(kw);return g,self.k.sign(b'NB-GOV/0.3\0'+enc(g))
 def test_restart(self):
  g,s=self.grant();self.assertTrue(self.l.consume(g,s,self.pub));self.assertFalse(Ledger(self.p).consume(g,s,self.pub))
 def test_revoked(self):
  self.l.revoke(pin(self.pub));self.assertFalse(self.l.consume(*self.grant(),self.pub))
 def test_rogue(self):
  k=Ed25519PrivateKey.generate();g,_=self.grant(signer=pin(k.public_key()));self.assertFalse(self.l.consume(g,k.sign(b'NB-GOV/0.3\0'+enc(g)),k.public_key()))
 def test_rotation(self):
  self.l.revoke(pin(self.pub));self.k=Ed25519PrivateKey.generate();self.pub=self.k.public_key();self.l.trust(pin(self.pub));self.assertTrue(self.l.consume(*self.grant(),self.pub))
 def test_expiry(self):self.assertFalse(self.l.consume(*self.grant(expiry=0),self.pub))
 def test_types(self):self.assertFalse(self.l.consume(*self.grant(effect=False),self.pub))
 def test_recovery(self):
  self.assertTrue(self.l.consume(*self.grant(),self.pub));self.assertEqual(Ledger(self.p).recover(),1);self.assertEqual(self.l.state('n1'),('UNKNOWN',));self.assertFalse(self.l.consume(*self.grant(),self.pub));self.assertFalse(self.l.finish('n1'))
 def test_completion(self):
  self.assertTrue(self.l.consume(*self.grant(),self.pub));self.assertTrue(self.l.finish('n1'));self.assertEqual(self.l.recover(),0)
 def chain(self):
  rows=[]
  for i in range(2):
   b=dict(previous=h(rows[-1]) if rows else None,result=i);rows.append(dict(body=b,sig=self.k.sign(b'NB-CHAIN/0.1\0'+enc(b)).hex()))
  return rows
 def test_chain(self):
  r=self.chain();self.assertTrue(verify_chain(r,self.pub,h(r[-1]),2))
 def test_tamper(self):
  r=self.chain();head=h(r[-1]);r[0]['body']['result']=99;self.assertFalse(verify_chain(r,self.pub,head,2))
 def test_reorder(self):
  r=self.chain();self.assertFalse(verify_chain(r[::-1],self.pub,h(r[-1]),2))
 def test_truncate(self):
  r=self.chain();self.assertFalse(verify_chain(r[:1],self.pub,h(r[-1]),2))
if __name__=='__main__':unittest.main(verbosity=2)
