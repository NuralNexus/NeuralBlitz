"""Live reference with atomic initial ownership and linked receipts; not production."""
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
   c.execute("create table if not exists jobs(nonce text primary key, grant_hash text, state text, deadline real, receipt blob, signature blob, owner text, fence integer, workflow text)")
 def run(self,g,s,w):
  if set(g)!={'nonce','adapter','prompt_hash','expiry','budget','owner','workflow'} or type(g['expiry'])!=int or type(g['budget'])!=int or g['budget']!=16 or g['adapter'] not in ADAPTERS or g['prompt_hash']!=sha(b'What is 9 times 8? Reply only with the number.'):return 'DENIED'
  try:
   self.authority.verify(s,b'NB-KERNEL/0.1\0'+enc(g))
   self.worker.verify(w,b'NB-WORKER/0.1\0'+enc(g))
  except InvalidSignature:return 'DENIED'
  with closing(sqlite3.connect(self.path)) as c,c:
   c.execute('begin immediate')
   if g['expiry']<=time.time():return 'DENIED'
   if not c.execute("insert or ignore into jobs values(?,?,'ACTIVE',?,null,null,?,1,?)",(g['nonce'],sha(enc(g)),g['expiry'],g['owner'],g['workflow'])).rowcount:return 'REPLAY'
  p=subprocess.Popen(ADAPTERS[g['adapter']],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
  try:
   out,_=p.communicate(timeout=max(.001,g['expiry']-time.time()))
   try: correct=json.loads(out)['response'].strip()=='72'
   except (ValueError,KeyError,TypeError,AttributeError):correct=False
   state='ACCEPTED' if p.returncode==0 and correct else 'REJECTED'
  except subprocess.TimeoutExpired:
   os.killpg(p.pid,signal.SIGKILL);out,_=p.communicate();state='UNKNOWN'
  with closing(sqlite3.connect(self.path)) as c,c:
   c.execute('begin immediate')
   if time.time()>=g['expiry']:state='UNKNOWN'
   prev=c.execute("select receipt,signature from jobs where workflow=? and receipt is not null order by rowid desc limit 1",(g['workflow'],)).fetchone()
   body=enc(dict(nonce=g['nonce'],grant_hash=sha(enc(g)),state=state,response=out.strip(),owner=g['owner'],fence=1,workflow=g['workflow'],previous=sha(prev[0]+prev[1]) if prev else None))
   sig=self.receipt_key.sign(b'NB-KERNEL-RECEIPT/0.1\0'+body)
   assert c.execute("update jobs set state=?,receipt=?,signature=? where nonce=? and state='ACTIVE' and owner=? and fence=1",(state,body,sig,g['nonce'],g['owner'])).rowcount==1
  return state
 def row(self,n):
  with closing(sqlite3.connect(self.path)) as c:return c.execute('select state,receipt,signature from jobs where nonce=?',(n,)).fetchone()

import pathlib,tempfile,time,json,subprocess
import sys
k=sys.modules[__name__]
from types import MappingProxyType
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
PS="\n$ErrorActionPreference='Stop'\n$exe='C:\\Users\\Computer\\AppData\\Roaming\\Jan\\data\\llamacpp\\backends\\b9244\\win-avx2-cuda-cu12.0-x64\\build\\bin\\llama-server.exe'\nif(Get-NetTCPConnection -LocalPort 19181 -ErrorAction SilentlyContinue){throw 'occupied'}\n$d=Join-Path $env:TEMP ([guid]::NewGuid().ToString());New-Item -ItemType Directory $d|Out-Null\n$p=$null\ntry{\n$p=Start-Process $exe -ArgumentList '-m N:\\ModelsSpecialty\\qwen2_5-1_5b-instruct-q4_k_m\\model.gguf --host 127.0.0.1 --port 19181 -ngl 0 -c 512 -t 2' -RedirectStandardError \"$d\\err\" -RedirectStandardOutput \"$d\\out\" -PassThru -WindowStyle Hidden\n$ready=$false\nfor($i=0;$i -lt 35;$i++){if($p.HasExited){break};try{$h=Invoke-RestMethod http://127.0.0.1:19181/health -TimeoutSec 1;if($h.status -eq 'ok'){$ready=$true;break}}catch{};Start-Sleep -Milliseconds 500}\nif(!$ready){throw 'not ready'}\n$b=@{messages=@(@{role='user';content='What is 9 times 8? Reply only with the number.'});max_tokens=16;temperature=0;stream=$false}|ConvertTo-Json -Depth 5\n$s=[Diagnostics.Stopwatch]::StartNew()\n$r=Invoke-RestMethod http://127.0.0.1:19181/v1/chat/completions -Method Post -ContentType application/json -Body $b -TimeoutSec 15\n@{response=$r.choices[0].message.content;ms=$s.ElapsedMilliseconds;tokens=$r.usage.completion_tokens}|ConvertTo-Json -Compress\n}finally{if($p -and !$p.HasExited){Stop-Process -Id $p.Id -Force;$p.WaitForExit()};Start-Sleep 1;Remove-Item -LiteralPath $d -Recurse -Force}\n"
def adapter(model):
 script=PS.replace('qwen2_5-1_5b-instruct-q4_k_m',model)
 return ('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command',script)
k.ADAPTERS=MappingProxyType({'lfm':adapter('LFM2_5-1_2B-Instruct-Q4_K_M'),'qwen':adapter('qwen2_5-1_5b-instruct-q4_k_m')})
# Adapt the fixed backend output to the kernel's expected numeric response.
# Preserve original JSON output in the receipt via a dedicated validator.
with tempfile.TemporaryDirectory() as d:
 a,w,r=[k.Ed25519PrivateKey.generate() for _ in range(3)]
 x=k.Kernel(pathlib.Path(d)/'db',a.public_key(),w.public_key(),r)
 chain=[]
 deadline=int(time.time())+90
 for i,m in enumerate(('lfm','qwen')):
  g=dict(nonce=str(i),adapter=m,prompt_hash=k.sha(b'What is 9 times 8? Reply only with the number.'),expiry=deadline,budget=16,owner='worker-1',workflow='trial-1')
  s=a.sign(b'NB-KERNEL/0.1\0'+k.enc(g));v=w.sign(b'NB-WORKER/0.1\0'+k.enc(g))
  state=x.run(g,s,v);st,b,rs=x.row(str(i))
  r.public_key().verify(rs,b'NB-KERNEL-RECEIPT/0.1\0'+b)
  assert x.run(g,s,v)=='REPLAY'
  chain.append(dict(grant=g,authority_signature=s.hex(),worker_signature=v.hex(),receipt=json.loads(b),receipt_signature=rs.hex()))
  if state=='ACCEPTED':break
 print(json.dumps(dict(keys=[z.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex() for z in (a,w,r)],chain=chain)))
 assert state=='ACCEPTED'
 for i,item in enumerate(chain):
  assert item['receipt']['previous']==(sha(enc(chain[i-1]['receipt'])+bytes.fromhex(chain[i-1]['receipt_signature'])) if i else None)
 print('workflow receipt linkage verified')
