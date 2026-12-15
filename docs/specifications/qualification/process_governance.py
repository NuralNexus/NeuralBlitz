import multiprocessing as mp, tempfile,pathlib,time,os,signal,unittest
from persistent_governance_fixed import Ledger,enc,pin,Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
def signer(q):
 k=Ed25519PrivateKey.generate();p=k.public_key()
 g=dict(nonce='n1',model='qwen',prompt_sha256='a'*64,budget=16,expiry=int(time.time())+120,effect=0,signer=pin(p))
 q.put((g,k.sign(b'NB-GOV/0.3\0'+enc(g)),p.public_bytes(Encoding.Raw,PublicFormat.Raw)))
def worker(path,g,s,p,q,hold=False):
 l=Ledger(path);ok=l.consume(g,s,Ed25519PublicKey.from_public_bytes(p));q.put(ok)
 if ok and hold:time.sleep(60)
def launch(ctx,fn,args):
 p=ctx.Process(target=fn,args=args);p.start();return p
class Tests(unittest.TestCase):
 def setUp(self):
  self.ctx=mp.get_context('spawn');self.d=tempfile.TemporaryDirectory();self.path=str(pathlib.Path(self.d.name)/'ledger.db');self.l=Ledger(self.path);self.q=self.ctx.Queue();self.ps=[]
  p=launch(self.ctx,signer,(self.q,));self.ps.append(p);self.g,self.s,self.pub=self.q.get(timeout=10);p.join(10);self.assertEqual(p.exitcode,0);self.l.trust(pin(Ed25519PublicKey.from_public_bytes(self.pub)))
 def tearDown(self):
  for p in self.ps:
   if p.is_alive():p.kill()
   p.join(5)
  self.q.close();self.q.join_thread();self.d.cleanup()
 def start(self,hold=False):
  p=launch(self.ctx,worker,(self.path,self.g,self.s,self.pub,self.q,hold));self.ps.append(p);return p
 def test_cross_process_replay(self):
  p=self.start();self.assertTrue(self.q.get(timeout=10));p.join(10);self.assertEqual(p.exitcode,0)
  p=self.start();self.assertFalse(self.q.get(timeout=10));p.join(10);self.assertEqual(p.exitcode,0)
 def test_concurrent(self):
  ps=[self.start() for _ in range(16)];results=[self.q.get(timeout=20) for _ in ps]
  for p in ps:p.join(10);self.assertEqual(p.exitcode,0)
  self.assertEqual(sum(results),1)
 def test_killed_worker(self):
  p=self.start(True);self.assertTrue(self.q.get(timeout=10));p.kill();p.join(10);self.assertEqual(p.exitcode,-signal.SIGKILL)
  l=Ledger(self.path);self.assertEqual(l.state('n1'),('CONSUMED',));self.assertEqual(l.recover(),1);self.assertEqual(l.state('n1'),('UNKNOWN',))
  p=self.start();self.assertFalse(self.q.get(timeout=10));p.join(10);self.assertEqual(p.exitcode,0)
 def test_revocation_cross_process(self):
  self.l.revoke(self.g['signer']);p=self.start();self.assertFalse(self.q.get(timeout=10));p.join(10);self.assertEqual(p.exitcode,0)
if __name__=='__main__':unittest.main(verbosity=2)
