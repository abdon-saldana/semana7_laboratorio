"""Carga acotada solo local: python scripts/load.py URL 30 4."""
import concurrent.futures
import json
import math
import sys
import time
from urllib.request import urlopen
from urllib.parse import urlsplit
url=sys.argv[1].rstrip("/")+"/health"
if urlsplit(url).hostname not in {"localhost","127.0.0.1","floci"}:
    raise SystemExit("La carga automática está limitada al entorno local")
n=int(sys.argv[2]) if len(sys.argv)>2 else 30
c=int(sys.argv[3]) if len(sys.argv)>3 else 4
if not 1<=n<=200 or not 1<=c<=10:raise SystemExit("Máximo 200 solicitudes y 10 concurrentes")
def once(_):
    t=time.perf_counter()
    try:
        with urlopen(url,timeout=60) as r:status=r.status;r.read()
    except Exception:status=0
    return (time.perf_counter()-t)*1000,status
with concurrent.futures.ThreadPoolExecutor(max_workers=c) as pool:rows=list(pool.map(once,range(n)))
times=sorted(x[0] for x in rows)
out={"requests":n,"concurrency":c,"p50_ms":times[math.ceil(n*.5)-1],
     "p95_ms":times[math.ceil(n*.95)-1],"errors":sum(status!=200 for _,status in rows)}
print(json.dumps(out,indent=2))
