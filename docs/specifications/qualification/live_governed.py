import json,hashlib,time,sqlite3,subprocess,tempfile,pathlib,base64
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
def enc(x): return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x): return hashlib.sha256(x.encode()).hexdigest()
prompt='What is 9 times 8? Reply only with the number.'
model='qwen2_5-1_5b-instruct-q4_k_m'
key=Ed25519PrivateKey.generate()
g=dict(model=model,prompt_sha256=sha(prompt),budget=16,nonce='trial-1',expiry=int(time.time())+90,effect=0)
sig=key.sign(b'NB-INFER/0.2\0'+enc(g))
def authorize(grant,signature,p,m,b,db):
    try: key.public_key().verify(signature,b'NB-INFER/0.2\0'+enc(grant))
    except Exception: return False
    if grant['model']!=m or grant['prompt_sha256']!=sha(p) or type(b)!=int or not 1<=b<=grant['budget'] or grant['expiry']<=time.time() or grant['effect']!=0: return False
    with sqlite3.connect(db) as c:
        c.execute('create table if not exists used(nonce text primary key)')
        return c.execute('insert or ignore into used values(?)',(grant['nonce'],)).rowcount==1
ps=r"""
$ErrorActionPreference='Stop'
$exe='C:\Users\Computer\AppData\Roaming\Jan\data\llamacpp\backends\b9244\win-avx2-cuda-cu12.0-x64\build\bin\llama-server.exe'
if(Get-NetTCPConnection -LocalPort 19181 -ErrorAction SilentlyContinue){throw 'occupied'}
$d=Join-Path $env:TEMP ([guid]::NewGuid().ToString());New-Item -ItemType Directory $d|Out-Null
$p=$null
try{
$p=Start-Process $exe -ArgumentList '-m N:\ModelsSpecialty\qwen2_5-1_5b-instruct-q4_k_m\model.gguf --host 127.0.0.1 --port 19181 -ngl 0 -c 512 -t 2' -RedirectStandardError "$d\err" -RedirectStandardOutput "$d\out" -PassThru -WindowStyle Hidden
$ready=$false
for($i=0;$i -lt 35;$i++){if($p.HasExited){break};try{$h=Invoke-RestMethod http://127.0.0.1:19181/health -TimeoutSec 1;if($h.status -eq 'ok'){$ready=$true;break}}catch{};Start-Sleep -Milliseconds 500}
if(!$ready){throw 'not ready'}
$b=@{messages=@(@{role='user';content='What is 9 times 8? Reply only with the number.'});max_tokens=16;temperature=0;stream=$false}|ConvertTo-Json -Depth 5
$s=[Diagnostics.Stopwatch]::StartNew()
$r=Invoke-RestMethod http://127.0.0.1:19181/v1/chat/completions -Method Post -ContentType application/json -Body $b -TimeoutSec 15
@{response=$r.choices[0].message.content;ms=$s.ElapsedMilliseconds;tokens=$r.usage.completion_tokens}|ConvertTo-Json -Compress
}finally{if($p -and !$p.HasExited){Stop-Process -Id $p.Id -Force;$p.WaitForExit()};Start-Sleep 1;Remove-Item -LiteralPath $d -Recurse -Force}
"""
with tempfile.TemporaryDirectory() as d:
    db=pathlib.Path(d)/'nonce.db'
    assert not authorize(g,sig,'changed',model,16,db)
    assert not authorize(g,sig,prompt,model,17,db)
    assert authorize(g,sig,prompt,model,16,db)
    assert not authorize(g,sig,prompt,model,16,db)
    r=subprocess.run(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command',ps],capture_output=True,text=True,timeout=80)
    if r.returncode: raise RuntimeError(r.stderr[-2000:])
    out=json.loads(r.stdout)
    receipt=dict(grant_sha256=hashlib.sha256(enc(g)).hexdigest(),response=out['response'],correct=out['response'].strip()=='72',ms=out['ms'],tokens=out['tokens'])
    rs=key.sign(b'NB-RECEIPT/0.2\0'+enc(receipt))
    key.public_key().verify(rs,b'NB-RECEIPT/0.2\0'+enc(receipt))
    from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
    print(json.dumps(dict(grant=g,grant_signature=sig.hex(),public_key=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex(),receipt=receipt,receipt_signature=rs.hex(),negative_checks=3,receipt_verified=True)))
    assert receipt['correct']
