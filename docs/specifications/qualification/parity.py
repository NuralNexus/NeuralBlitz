import concurrent.futures as cf, hashlib, json, sqlite3, tempfile, pathlib, platform

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def verify(payload, expected):
    return digest(payload)==expected

def race():
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'db'
        with sqlite3.connect(p) as c:
            c.execute('create table grants(id integer primary key, used integer)')
            c.execute('insert into grants values(1,0)')
        def consume(i):
            with sqlite3.connect(p,timeout=10) as c:
                return c.execute('update grants set used=1 where id=1 and used=0').rowcount
        with cf.ThreadPoolExecutor(max_workers=8) as e:
            wins=sum(e.map(consume,range(16)))
        return wins==1 and consume(0)==0

checks={'races':sum(race() for _ in range(20))}
payload={'tests':8,'failures':0,'scope':'reference'}
expected=digest(payload)
checks['valid_receipt']=verify(payload,expected)
checks['tampered_receipt_rejected']=not verify(dict(payload,failures=1),expected)
checks['wrong_digest_rejected']=not verify(payload,'0'*64)
checks['key_order_invariant']=verify(dict(reversed(list(payload.items()))),expected)
print(json.dumps({'python':platform.python_version(),'platform':platform.system(),'source_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'checks':checks,'receipt_digest':expected}))
assert checks['races']==20 and all(v for k,v in checks.items() if k!='races')
