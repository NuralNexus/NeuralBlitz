import json,hashlib,copy,unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def head(x):return sha(enc(x['receipt'])+bytes.fromhex(x['receipt_signature']))
def verify(rows,keys,expected_head,count):
 if len(rows)!=count:return False
 try:
  a,w,r=[Ed25519PublicKey.from_public_bytes(bytes.fromhex(k)) for k in keys]
  prev=None;seen=set();workflow=None;deadline=None
  for x in rows:
   g=x['grant'];b=x['receipt'];gb=enc(g)
   a.verify(bytes.fromhex(x['authority_signature']),b'NB-KERNEL/0.1\0'+gb)
   w.verify(bytes.fromhex(x['worker_signature']),b'NB-WORKER/0.1\0'+gb)
   r.verify(bytes.fromhex(x['receipt_signature']),b'NB-KERNEL-RECEIPT/0.1\0'+enc(b))
   if b['grant_hash']!=sha(gb) or b['previous']!=prev or g['nonce'] in seen:return False
   if any(g[k]!=b[k] for k in ('nonce','owner','workflow')) or b['fence']!=1:return False
   if workflow is None:workflow=g['workflow'];deadline=g['expiry']
   if g['workflow']!=workflow or g['expiry']!=deadline:return False
   seen.add(g['nonce']);prev=head(x)
  return prev==expected_head
 except (InvalidSignature,ValueError,KeyError,TypeError):return False
E=json.loads("{\"keys\":[\"99cf7f5ee2f4b92d26710839872df72b1617132da3d35b93953b2a141c19c110\",\"f0aca314b3391ab32ae6b8d200afd55bbef5e8b54c42b5bec6f19f39893c8846\",\"1977c1347f738bbcea0154a2dd4fa977870913a92be0bda0211e3f5fc2deb756\"],\"chain\":[{\"grant\":{\"nonce\":\"0\",\"adapter\":\"lfm\",\"prompt_hash\":\"725a6ac2f526e60e7ee3a425c8eba28d0607c66f09b5d47a59ab3158bf0041b3\",\"expiry\":1797357550,\"budget\":16,\"owner\":\"worker-1\",\"workflow\":\"trial-1\"},\"authority_signature\":\"61474d5f4f53c46b43d51c45ad5a5f1c877715801a96b909bdea2905f27ef776dcb2147b3375c464655ca87c72b4fd73786db9e9c02cca408194e2f0f8250b06\",\"worker_signature\":\"b0f68b6bdd0d6338f22cbd867b16015f2695b4d9edf5183075e56bcb2500361c3d84dff6699e4eac87725970d8ceab6591b100047091dd42bd11720d4dcbcc02\",\"receipt\":{\"fence\":1,\"grant_hash\":\"4bf1efe63e0b9e880a2fef575d74dfdaa36b5e627a5699e2814e1c42f784598c\",\"nonce\":\"0\",\"owner\":\"worker-1\",\"previous\":null,\"response\":\"{\\\"tokens\\\":2,\\\"ms\\\":564,\\\"response\\\":\\\"288\\\"}\",\"state\":\"REJECTED\",\"workflow\":\"trial-1\"},\"receipt_signature\":\"6839cd5e33c0745bbcf853a340e01adf5514599d6eac3280f40808b0ad15d252f1c320f95a7057fbf938a991ae635a890823efc570a243d56be39a19b0202b05\"},{\"grant\":{\"nonce\":\"1\",\"adapter\":\"qwen\",\"prompt_hash\":\"725a6ac2f526e60e7ee3a425c8eba28d0607c66f09b5d47a59ab3158bf0041b3\",\"expiry\":1797357550,\"budget\":16,\"owner\":\"worker-1\",\"workflow\":\"trial-1\"},\"authority_signature\":\"3aafb273cc7d1d4e7e657e69fb729c3ad0b56f99c65cb3f84c0170f8ba409b651545b940c8bedce03631171558c1594c786c6802eb5dc2cfc0ef5d5b5643e505\",\"worker_signature\":\"574498592179acb0241d55eaa3d8e2d3f433a511a8b31e46042860e520f63d7affdfa66befef924d8bd0385779cda3d8d2a35c9ce892755da4d0db256d18de07\",\"receipt\":{\"fence\":1,\"grant_hash\":\"d0c098c5ca8fc43681d7662a37680e49d2f0eb019496ecdf6cb863309de95233\",\"nonce\":\"1\",\"owner\":\"worker-1\",\"previous\":\"6765cf3541a14e92f3fd248055c254a56cfbc0ece21c780cd96ed91845b04118\",\"response\":\"{\\\"tokens\\\":3,\\\"ms\\\":445,\\\"response\\\":\\\"72\\\"}\",\"state\":\"ACCEPTED\",\"workflow\":\"trial-1\"},\"receipt_signature\":\"68da30d43007cc6f9ff48c0dfc2d5f65045a102b9a6c02183eed361cf2aac72873e35db4277697bcf58615b2143c549c2c461f865fdf0571e979074f091b6503\"}]}")
class Tests(unittest.TestCase):
 def setUp(self):
  self.rows=copy.deepcopy(E['chain']);self.keys=E['keys'][:];self.anchor=head(E['chain'][-1])
 def check(self):return verify(self.rows,self.keys,self.anchor,2)
 def test_valid(self):self.assertTrue(self.check())
 def test_truncate(self):self.rows.pop();self.assertFalse(self.check())
 def test_reorder(self):self.rows.reverse();self.assertFalse(self.check())
 def test_response(self):self.rows[0]['receipt']['response']='72';self.assertFalse(self.check())
 def test_owner(self):self.rows[0]['grant']['owner']='other';self.assertFalse(self.check())
 def test_fence(self):self.rows[1]['receipt']['fence']=2;self.assertFalse(self.check())
 def test_deadline(self):self.rows[1]['grant']['expiry']+=100;self.assertFalse(self.check())
 def test_replay(self):self.rows[1]=self.rows[0];self.assertFalse(self.check())
 def test_key(self):self.keys[0]=self.keys[1];self.assertFalse(self.check())
 def test_anchor(self):self.anchor='0'*64;self.assertFalse(self.check())
 def test_link(self):self.rows[1]['receipt']['previous']=None;self.assertFalse(self.check())
if __name__=='__main__':unittest.main(verbosity=2)
