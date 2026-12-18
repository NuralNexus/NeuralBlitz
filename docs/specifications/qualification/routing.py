"""Reference routing harness; synthetic backends, no production dispatch."""
import hashlib,json,time,sqlite3,unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
def enc(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x): return hashlib.sha256(x.encode()).hexdigest()
def issue(key,model,prompt,nonce,budget=16,expiry=None):
    g=dict(model=model,prompt_sha256=digest(prompt),nonce=nonce,budget=budget,expiry=int(time.time())+60 if expiry is None else expiry,effect=0)
    return g,key.sign(b'NB-INFER/0.1\0'+enc(g))
def dispatch(pub,db,grant,sig,model,prompt,budget,backend):
    try: pub.verify(sig,b'NB-INFER/0.1\0'+enc(grant))
    except (InvalidSignature,ValueError,TypeError): return 'DENIED',None
    if set(grant)!={'model','prompt_sha256','nonce','budget','expiry','effect'}: return 'DENIED',None
    if model not in ('qwen-q4','qwen-q6','lfm-q4','jan-q3') or grant['model']!=model or grant['prompt_sha256']!=digest(prompt) or type(budget)!=int or not 1<=budget<=grant['budget']<=64 or grant['effect']!=0 or grant['expiry']<=time.time(): return 'DENIED',None
    with db:
        if not db.execute('insert or ignore into used values(?)',(grant['nonce'],)).rowcount: return 'REPLAY',None
    try: out=backend(model,prompt,budget)
    except TimeoutError: return 'TIMEOUT',None
    except Exception: return 'BACKEND_ERROR',None
    if not isinstance(out,str) or not out.strip(): return 'INVALID',None
    return 'EXECUTED',out
class Tests(unittest.TestCase):
    def setUp(self):
        self.k=Ed25519PrivateKey.generate();self.db=sqlite3.connect(':memory:');self.db.execute('create table used(nonce text primary key)');self.calls=0
    def tearDown(self): self.db.close()
    def backend(self,*args): self.calls+=1;return '72'
    def run_grant(self,g,s,model='qwen-q4',prompt='9*8',budget=16,backend=None): return dispatch(self.k.public_key(),self.db,g,s,model,prompt,budget,backend or self.backend)
    def grant(self,**kw): return issue(self.k,kw.pop('model','qwen-q4'),'9*8',kw.pop('nonce','n1'),**kw)
    def test_valid(self): self.assertEqual(self.run_grant(*self.grant()),('EXECUTED','72'))
    def test_model_binding(self): self.assertEqual(self.run_grant(*self.grant(),model='qwen-q6')[0],'DENIED');self.assertEqual(self.calls,0)
    def test_prompt_binding(self): self.assertEqual(self.run_grant(*self.grant(),prompt='other')[0],'DENIED')
    def test_budget(self): self.assertEqual(self.run_grant(*self.grant(),budget=17)[0],'DENIED')
    def test_expiry(self): self.assertEqual(self.run_grant(*self.grant(expiry=0))[0],'DENIED')
    def test_signature(self):
        g,s=self.grant();self.assertEqual(self.run_grant(g,b'0'*64)[0],'DENIED')
    def test_replay(self):
        g,s=self.grant();self.run_grant(g,s);self.assertEqual(self.run_grant(g,s)[0],'REPLAY');self.assertEqual(self.calls,1)
    def test_timeout(self):
        def fail(*a): raise TimeoutError()
        self.assertEqual(self.run_grant(*self.grant(),backend=fail)[0],'TIMEOUT')
    def test_invalid(self): self.assertEqual(self.run_grant(*self.grant(),backend=lambda *a: {})[0],'INVALID')
    def test_fallback(self):
        g,s=self.grant(model='lfm-q4');status,out=self.run_grant(g,s,model='lfm-q4',backend=lambda *a:'288')
        self.assertEqual(status,'EXECUTED');self.assertNotEqual(out,'72')
        self.assertEqual(self.run_grant(g,s,model='qwen-q6')[0],'DENIED')
        self.assertEqual(self.run_grant(*self.grant(model='qwen-q6',nonce='n2'),model='qwen-q6'),('EXECUTED','72'))
if __name__=='__main__': unittest.main(verbosity=2)
