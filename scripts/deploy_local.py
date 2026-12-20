"""Crea recursos SOLO en el emulador. Ejecutar desde la raíz del kit."""
import io
import json
import os
from pathlib import Path
import time
from urllib.parse import urlsplit
from zipfile import ZipFile
import boto3
from botocore.exceptions import ClientError

endpoint=os.environ.get("AWS_ENDPOINT_URL", "http://localhost:4566")
if urlsplit(endpoint).hostname not in {"localhost","127.0.0.1","floci"}:
    raise SystemExit("Este script solo admite el laboratorio local")
session=boto3.Session(aws_access_key_id="test",aws_secret_access_key="test",region_name="us-east-1")
def client(service): return session.client(service,endpoint_url=endpoint)
ddb=client("dynamodb"); lam=client("lambda"); api=client("apigateway")
for attempt in range(30):
    try: ddb.list_tables(); break
    except Exception:
        if attempt==29: raise
        time.sleep(2)
try:
    ddb.create_table(TableName="cloud-productos",KeySchema=[{"AttributeName":"sku","KeyType":"HASH"}],
        AttributeDefinitions=[{"AttributeName":"sku","AttributeType":"S"}],BillingMode="PAY_PER_REQUEST")
except ddb.exceptions.ResourceInUseException: pass
ddb.get_waiter("table_exists").wait(TableName="cloud-productos")
archive=io.BytesIO()
with ZipFile(archive,"w") as z:z.write("app.py","app.py")
env={"STORE":"dynamodb","TABLE_NAME":"cloud-productos","DDB_ENDPOINT":"http://floci:4566"}
try:
    result=lam.create_function(FunctionName="cloud-inventario",Runtime="python3.12",Handler="app.handler",
        Role="arn:aws:iam::000000000000:role/cloud-lab",Timeout=15,MemorySize=256,
        Code={"ZipFile":archive.getvalue()},Environment={"Variables":env})
except lam.exceptions.ResourceConflictException:
    lam.update_function_code(FunctionName="cloud-inventario",ZipFile=archive.getvalue())
    lam.get_waiter("function_updated_v2").wait(FunctionName="cloud-inventario")
    result=lam.update_function_configuration(FunctionName="cloud-inventario",Environment={"Variables":env})
lam.get_waiter("function_active_v2").wait(FunctionName="cloud-inventario")
arn=result["FunctionArn"]
apis=api.get_rest_apis(limit=100)["items"]
existing=next((x for x in apis if x["name"]=="cloud-inventario"),None)
api_id=existing["id"] if existing else api.create_rest_api(name="cloud-inventario")["id"]
resources=api.get_resources(restApiId=api_id)["items"]
root=next(x["id"] for x in resources if x["path"]=="/")
proxy=next((x["id"] for x in resources if x["path"]=="/{proxy+}"),None)
if not proxy:proxy=api.create_resource(restApiId=api_id,parentId=root,pathPart="{proxy+}")["id"]
api.put_method(restApiId=api_id,resourceId=proxy,httpMethod="ANY",authorizationType="NONE")
api.put_integration(restApiId=api_id,resourceId=proxy,httpMethod="ANY",type="AWS_PROXY",
    integrationHttpMethod="POST",uri=f"arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/{arn}/invocations")
try:
    lam.add_permission(FunctionName="cloud-inventario",StatementId="apigateway-lab",Action="lambda:InvokeFunction",
        Principal="apigateway.amazonaws.com",SourceArn=f"arn:aws:execute-api:us-east-1:000000000000:{api_id}/*/*/*")
except lam.exceptions.ResourceConflictException: pass
api.create_deployment(restApiId=api_id,stageName="dev")
base=f"/restapis/{api_id}/dev/_user_request_"
Path("local-output.json").write_text(json.dumps({"api_id":api_id,
    "url_host":"http://localhost:4566"+base,"url_container":"http://floci:4566"+base},indent=2))
print(Path("local-output.json").read_text())
