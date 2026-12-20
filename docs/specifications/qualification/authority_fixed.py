"""Isolated reference authority tests; not a production authorization service."""
from contextlib import closing
import hashlib,json,sqlite3,tempfile,pathlib,concurrent.futures,unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from cryptography.exceptions import InvalidSignature

def encode(g):
    return json.dumps(g,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def fingerprint(key):
    return hashlib.sha256(key.public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
def verify(g,sig,key,pin,now,revoked=()):
    if set(g)!={'nonce','capability','effect','expires','signer'}: return False
    if type(g['expires']) is not int or type(g['effect']) is not int: return False
    if not isinstance(g['nonce'],str) or not g['nonce']: return False
    actual=fingerprint(key)
    if actual!=pin or g['signer']!=actual or actual in revoked: return False
    if g['expires']<=now or g['capability']!='status.read' or g['effect']!=0: return False
    try: key.verify(sig,b'NB-GRANT/0.1\x00'+encode(g))
    except (InvalidSignature,ValueError,TypeError): return False
    return True
def sign(key,g):
    return key.sign(b'NB-GRANT/0.1\x00'+encode(g))
def consume(path,nonce):
    with closing(sqlite3.connect(path,timeout=10)) as c, c:
        return c.execute('insert or ignore into consumed values(?)',(nonce,)).rowcount==1
class Tests(unittest.TestCase):
    def setUp(self):
        self.k=Ed25519PrivateKey.generate();self.pub=self.k.public_key();self.pin=fingerprint(self.pub)
        self.g=dict(nonce='n1',capability='status.read',effect=0,expires=101,signer=self.pin)
    def check(self,g=None,key=None,pin=None,sig=None,now=100,revoked=()):
        g=self.g if g is None else g
        return verify(g,sign(self.k,g) if sig is None else sig,key or self.pub,pin or self.pin,now,revoked)
    def test_valid(self): self.assertTrue(self.check())
    def test_rogue_signer(self):
        k=Ed25519PrivateKey.generate();self.assertFalse(self.check(key=k.public_key(),sig=sign(k,self.g)))
    def test_pin(self): self.assertFalse(self.check(pin='0'*64))
    def test_modified(self): self.assertFalse(self.check(dict(self.g,nonce='n2'),sig=sign(self.k,self.g)))
    def test_expired(self): self.assertFalse(self.check(now=101))
    def test_capability(self): self.assertFalse(self.check(dict(self.g,capability='file.write')))
    def test_effect(self): self.assertFalse(self.check(dict(self.g,effect=2)))
    def test_revoked(self): self.assertFalse(self.check(revoked=(self.pin,)))
    def test_schema(self): self.assertFalse(self.check(dict(self.g,effect=False)))
    def test_receipt(self):
        r=b'NB-RECEIPT/0.1\x00'+encode({'nonce':'n1','status':'ok'})
        sig=self.k.sign(r);self.pub.verify(sig,r)
        with self.assertRaises(InvalidSignature): self.pub.verify(sig,r+b'x')
    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'db'
            with closing(sqlite3.connect(p)) as c, c: c.execute('create table consumed(nonce text primary key)')
            self.assertTrue(self.check())
            self.assertTrue(consume(p,'n1'));self.assertFalse(consume(p,'n1'))
    def test_concurrent(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'db'
            with closing(sqlite3.connect(p)) as c, c: c.execute('create table consumed(nonce text primary key)')
            sig=sign(self.k,self.g)
            def attempt(i): return self.check(sig=sig) and consume(p,'n1')
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as e: self.assertEqual(sum(e.map(attempt,range(16))),1)
if __name__=='__main__':
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    print(json.dumps(dict(tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),source_sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest())))
    raise SystemExit(not r.wasSuccessful())
