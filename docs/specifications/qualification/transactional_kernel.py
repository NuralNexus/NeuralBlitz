"""Transactional reference kernel; fixed synthetic adapters, not production."""
import sqlite3,tempfile,pathlib,time,json,hashlib,unittest,subprocess,sys,os,signal
from contextlib import closing
from types import MappingProxyType
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
ADAPTERS=MappingProxyType({'qwen':(sys.executable,'-c','print(72)'),'lfm':(sys.executable,'-c','print(288)'),'slow':(sys.executable,'-c','import time;time.sleep(60)')})
class Kernel:
 def __init__(self,path,authority,worker,receipt_key):
  self.path=path;self.authority=authority;self.worker=worker;self.receipt_key=receipt_key
  with closing(sqlite3.connect(path)) as c,c:
   c.execute("create table if not exists jobs(nonce text primary key, grant_hash text, state text, deadline real, receipt blob, signature blob)")
 def run(self,g,s,w):
  if set(g)!={'nonce','adapter','prompt_hash','expiry','budget'} or type(g['expiry'])!=int or type(g['budget'])!=int or g['budget']!=16 or g['adapter'] not in ADAPTERS or g['prompt_hash']!=sha(b'9*8'):return 'DENIED'
  try:
   self.authority.verify(s,b'NB-KERNEL/0.1\0'+enc(g))
   self.worker.verify(w,b'NB-WORKER/0.1\0'+enc(g))
  except InvalidSignature:return 'DENIED'
  with closing(sqlite3.connect(self.path)) as c,c:
   c.execute('begin immediate')
   if g['expiry']<=time.time():return 'DENIED'
   if not c.execute("insert or ignore into jobs values(?,?,'ACTIVE',?,null,null)",(g['nonce'],sha(enc(g)),g['expiry'])).rowcount:return 'REPLAY'
  p=subprocess.Popen(ADAPTERS[g['adapter']],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
  try:
   out,_=p.communicate(timeout=max(.001,g['expiry']-time.time()))
   state='ACCEPTED' if p.returncode==0 and out.strip()=='72' else 'REJECTED'
  except subprocess.TimeoutExpired:
   os.killpg(p.pid,signal.SIGKILL);out,_=p.communicate();state='UNKNOWN'
  with closing(sqlite3.connect(self.path)) as c,c:
   c.execute('begin immediate')
   if time.time()>=g['expiry']:state='UNKNOWN'
   body=enc(dict(nonce=g['nonce'],grant_hash=sha(enc(g)),state=state,response=out.strip()))
   sig=self.receipt_key.sign(b'NB-KERNEL-RECEIPT/0.1\0'+body)
   assert c.execute("update jobs set state=?,receipt=?,signature=? where nonce=? and state='ACTIVE'",(state,body,sig,g['nonce'])).rowcount==1
  return state
 def row(self,n):
  with closing(sqlite3.connect(self.path)) as c:return c.execute('select state,receipt,signature from jobs where nonce=?',(n,)).fetchone()
class Tests(unittest.TestCase):
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.a=Ed25519PrivateKey.generate();self.w=Ed25519PrivateKey.generate();self.r=Ed25519PrivateKey.generate();self.k=Kernel(pathlib.Path(self.d.name)/'db',self.a.public_key(),self.w.public_key(),self.r)
 def tearDown(self):self.d.cleanup()
 def grant(self,adapter='qwen',nonce='n',ttl=10):
  g=dict(nonce=nonce,adapter=adapter,prompt_hash=sha(b'9*8'),expiry=int(time.time())+ttl,budget=16)
  return g,self.a.sign(b'NB-KERNEL/0.1\0'+enc(g)),self.w.sign(b'NB-WORKER/0.1\0'+enc(g))
 def test_receipt(self):
  self.assertEqual(self.k.run(*self.grant()),'ACCEPTED');state,b,s=self.k.row('n');self.r.public_key().verify(s,b'NB-KERNEL-RECEIPT/0.1\0'+b);self.assertEqual(json.loads(b)['state'],state)
 def test_replay(self):
  g=self.grant();self.k.run(*g);self.assertEqual(self.k.run(*g),'REPLAY')
 def test_worker(self):
  g,s,w=self.grant();self.assertEqual(self.k.run(g,s,b'0'*64),'DENIED');self.assertIsNone(self.k.row('n'))
 def test_adapter(self):self.assertEqual(self.k.run(*self.grant('arbitrary')),'DENIED')
 def test_expired(self):self.assertEqual(self.k.run(*self.grant(ttl=0)),'DENIED')
 def test_fallback(self):
  self.assertEqual(self.k.run(*self.grant('lfm')),'REJECTED');self.assertEqual(self.k.run(*self.grant('qwen','n2')),'ACCEPTED')
 def test_timeout(self):
  self.assertEqual(self.k.run(*self.grant('slow',ttl=2)),'UNKNOWN');self.assertEqual(self.k.row('n')[0],'UNKNOWN')
if __name__=='__main__':unittest.main(verbosity=2)
