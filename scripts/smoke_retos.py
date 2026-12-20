"""Pruebas contra API local o nube. Uso: python scripts/smoke.py URL [IAM]."""
import json
import sys
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError

base=sys.argv[1].rstrip("/")
iam=len(sys.argv)>2 and sys.argv[2]=="IAM"
def call(method,path,body=None):
    raw=json.dumps(body).encode() if body is not None else None
    headers={"Content-Type":"application/json"}
    if iam:
        import boto3
        from botocore.auth import SigV4Auth
        from botocore.awsrequest import AWSRequest
        session=boto3.Session()
        req=AWSRequest(method=method,url=base+path,data=raw,headers=headers)
        SigV4Auth(session.get_credentials().get_frozen_credentials(),"execute-api",session.region_name or "us-east-1").add_auth(req)
        headers=dict(req.headers)
    try:
        with urlopen(Request(base+path,data=raw,headers=headers,method=method),timeout=90) as r:
            return r.status,json.loads(r.read())
    except HTTPError as e:return e.code,json.loads(e.read())

sku="T-"+uuid.uuid4().hex[:10].upper()
p={"sku":sku,"nombre":"Cuaderno de prueba","stock":12}
cases=[("GET","/health",None,200),("POST","/productos",p,201),
       ("GET","/productos/"+sku,None,200),("POST","/productos",p,409),
       ("POST","/productos",dict(p,stock=-1),400),("GET","/productos/NO-EXISTE",None,404)]
results=[]
for method,path,body,expected in cases:
    status,payload=call(method,path,body)
    print(method,path,status,payload)
    assert status==expected,(status,expected,payload)
    if method=="GET" and path.endswith(sku): assert payload==p
    results.append({"method":method,"path":path,"expected":expected,"actual":status})
print("PASS: 6 pruebas HTTP; se conserva un producto ficticio para verificar persistencia.")

status,info=call("GET","/info")
assert status==200 and "curso" in info
for stock in (0,8):
    key="R-"+uuid.uuid4().hex[:10].upper()
    assert call("POST","/productos",{"sku":key,"nombre":"Reto","stock":stock})[0]==201
    status,data=call("GET","/productos/"+key+"/disponibilidad")
    assert status==200 and data["disponible"]==(stock>0)
    assert type(data["unidades"]) is int and data["unidades"]==stock
assert call("GET","/productos/NO-EXISTE/disponibilidad")[0]==404
print("PASS: info y disponibilidad con unidades")
