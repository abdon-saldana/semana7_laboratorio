"""API didáctica de inventario. No utilizar como sistema de producción."""
import base64
import json
import os
import re
import time

MEMORY = {}

def validate(data):
    if not isinstance(data, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON")
    sku = data.get("sku")
    nombre = data.get("nombre")
    stock = data.get("stock")
    if not isinstance(sku, str) or not re.fullmatch(r"[A-Z0-9-]{1,24}", sku):
        raise ValueError("sku: use 1 a 24 letras mayúsculas, números o guiones")
    if not isinstance(nombre, str) or not 1 <= len(nombre.strip()) <= 80:
        raise ValueError("nombre: entre 1 y 80 caracteres")
    if type(stock) is not int or stock < 0 or stock > 100000:
        raise ValueError("stock: entero entre 0 y 100000")
    return {"sku": sku, "nombre": nombre.strip(), "stock": stock}

def table():
    import boto3
    kwargs = {}
    endpoint = os.environ.get("DDB_ENDPOINT")
    if endpoint:
        kwargs["endpoint_url"] = endpoint
    return boto3.resource("dynamodb", **kwargs).Table(os.environ["TABLE_NAME"])

def create(item):
    if os.environ.get("STORE", "memory") == "memory":
        if item["sku"] in MEMORY:
            return False
        MEMORY[item["sku"]] = dict(item)
        return True
    from botocore.exceptions import ClientError
    try:
        table().put_item(Item=item, ConditionExpression="attribute_not_exists(sku)")
        return True
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise

def get_item(sku):
    if os.environ.get("STORE", "memory") == "memory":
        return MEMORY.get(sku)
    item = table().get_item(Key={"sku": sku}, ConsistentRead=True).get("Item")
    if item:
        item["stock"] = int(item["stock"])
    return item

def response(status, body):
    return {"statusCode": status,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps(body, ensure_ascii=False)}

def route(event):
    method = event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method", "GET")
    path = event.get("path") or event.get("rawPath", "/health")
    if method == "GET" and path == "/health":
        return response(200, {"estado": "ok", "version": "1.0"})
    if method == "GET" and path == "/info":
        return response(200, {"curso": "Desarrollo de Soluciones Cloud", "equipo": "01", "version": "1.0"})
    if method == "GET" and path.startswith("/productos/") and path.endswith("/disponibilidad"):
        sku = path[len("/productos/"):-len("/disponibilidad")]
        item = get_item(sku)
        if item is None:
            return response(404, {"error": "No encontrado"})
        return response(200, {"sku": sku, "disponible": item["stock"] > 0,
                              "unidades": item["stock"]})
    if method == "POST" and path == "/productos":
        try:
            raw = event.get("body") or "{}"
            if event.get("isBase64Encoded"):
                raw = base64.b64decode(raw, validate=True).decode("utf8")
            item = validate(json.loads(raw))
        except (ValueError, TypeError, UnicodeError):
            return response(400, {"error": "JSON o campos inválidos"})
        if not create(item):
            return response(409, {"error": "El SKU ya existe"})
        return response(201, item)
    if method == "GET" and path.startswith("/productos/"):
        sku = path[len("/productos/"):]
        item = get_item(sku)
        return response(200, item) if item else response(404, {"error": "No encontrado"})
    return response(404, {"error": "Ruta no encontrada"})

def handler(event, context):
    start = time.perf_counter()
    try:
        result = route(event)
    except Exception:
        result = response(500, {"error": "Falla interna de almacenamiento"})
    print(json.dumps({"requestId": getattr(context, "aws_request_id", "local"),
                      "status": result["statusCode"],
                      "duration_ms": round((time.perf_counter()-start)*1000, 2)}))
    return result
