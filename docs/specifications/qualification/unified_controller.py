"""Unified reference controller; subprocess backend, no production dispatch."""
import tempfile,pathlib,time,subprocess,sys,unittest,hashlib
from persistent_governance_fixed import Ledger as Authority,enc,pin,Ed25519PrivateKey
from lease_governance import Ledger as Leases
class Controller:
 def __init__(self,d,pub):
  self.a=Authority(d/'auth.db');self.l=Leases(d/'lease.db');self.pub=pub
 def execute(self,g,s,model,prompt,owner,backend,timeout):
  if g['model']!=model or g['prompt_sha256']!=hashlib.sha256(prompt.encode()).hexdigest():return 'DENIED',None
  if not self.a.consume(g,s,self.pub):return 'DENIED',None
  now=time.time();deadline=min(g['expiry'],now+timeout)
  fence=self.l.acquire(g['nonce'],owner,now,timeout,deadline)
  if fence is None:return 'UNKNOWN',None
  try:
   r=subprocess.run(backend,capture_output=True,text=True,timeout=max(.001,deadline-time.time()))
  except subprocess.TimeoutExpired:
   self.l.recover(time.time());return 'TIMEOUT',None
  if not self.l.finish(g['nonce'],owner,fence,time.time()):return 'UNKNOWN',None
  if not self.a.finish(g['nonce']):return 'UNKNOWN',None
  if r.returncode:return 'ERROR',None
  return 'EXECUTED',r.stdout.strip()
class Tests(unittest.TestCase):
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.k=Ed25519PrivateKey.generate();self.c=Controller(pathlib.Path(self.d.name),self.k.public_key());self.c.a.trust(pin(self.k.public_key()))
 def tearDown(self):self.d.cleanup()
 def grant(self,m='qwen',n='n1'):
  g=dict(model=m,nonce=n,prompt_sha256=hashlib.sha256(b'9*8').hexdigest(),budget=16,expiry=int(time.time())+60,effect=0,signer=pin(self.k.public_key()))
  return g,self.k.sign(b'NB-GOV/0.3\0'+enc(g))
 def runjob(self,g,s,m='qwen',p='9*8',script='print(72)',timeout=3):
  return self.c.execute(g,s,m,p,'worker',[sys.executable,'-c',script],timeout)
 def test_success(self):
  self.assertEqual(self.runjob(*self.grant()),('EXECUTED','72'))
  self.assertEqual(self.c.a.state('n1'),('COMPLETED',))
 def test_replay(self):
  g,s=self.grant();self.runjob(g,s);self.assertEqual(self.runjob(g,s)[0],'DENIED')
 def test_prompt(self):self.assertEqual(self.runjob(*self.grant(),p='changed')[0],'DENIED')
 def test_model(self):self.assertEqual(self.runjob(*self.grant(),m='other')[0],'DENIED')
 def test_timeout(self):
  self.assertEqual(self.runjob(*self.grant(),script='import time;time.sleep(60)',timeout=.2)[0],'TIMEOUT')
  self.assertEqual(self.c.l.state('n1'),('UNKNOWN',2))
 def test_fallback(self):
  g,s=self.grant('lfm');self.assertEqual(self.runjob(g,s,m='lfm',script='print(288)'),('EXECUTED','288'))
  self.assertEqual(self.runjob(g,s)[0],'DENIED')
  self.assertEqual(self.runjob(*self.grant(n='n2')),('EXECUTED','72'))
 def test_error(self):self.assertEqual(self.runjob(*self.grant(),script='raise SystemExit(2)')[0],'ERROR')
if __name__=='__main__':unittest.main(verbosity=2)
