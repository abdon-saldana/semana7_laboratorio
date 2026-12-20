import base64
import json
import os
import unittest
from unittest.mock import patch
import app

class ApiTest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"STORE": "memory"}); self.env.start()
        self.addCleanup(self.env.stop); app.MEMORY.clear()
    def call(self, method, path, body=None):
        return app.handler({"httpMethod": method, "path": path,
                            "body": json.dumps(body) if body is not None else None}, None)
    def test_health(self):
        self.assertEqual(self.call("GET", "/health")["statusCode"], 200)
    def test_create_and_read(self):
        p={"sku":"P01","nombre":"Cuaderno","stock":10}
        self.assertEqual(self.call("POST","/productos",p)["statusCode"],201)
        self.assertEqual(json.loads(self.call("GET","/productos/P01")["body"]),p)
    def test_duplicate_preserves_original(self):
        self.call("POST","/productos",{"sku":"P01","nombre":"A","stock":10})
        self.assertEqual(self.call("POST","/productos",{"sku":"P01","nombre":"B","stock":2})["statusCode"],409)
        self.assertEqual(app.MEMORY["P01"]["stock"],10)
    def test_invalid_stock(self):
        for n in [-1, 1.5, True, "2", 100001]:
            with self.subTest(n=n):
                self.assertEqual(self.call("POST","/productos",{"sku":"P01","nombre":"A","stock":n})["statusCode"],400)
    def test_invalid_shape(self):
        for p in [[], {}, {"sku":"a b","nombre":"A","stock":1}]:
            self.assertEqual(self.call("POST","/productos",p)["statusCode"],400)
    def test_missing(self):
        self.assertEqual(self.call("GET","/productos/NADA")["statusCode"],404)
    def test_invalid_json(self):
        self.assertEqual(app.handler({"httpMethod":"POST","path":"/productos","body":"{"},None)["statusCode"],400)
    def test_v2(self):
        event={"rawPath":"/health","requestContext":{"http":{"method":"GET"}}}
        self.assertEqual(app.handler(event,None)["statusCode"],200)
    def test_base64(self):
        raw=json.dumps({"sku":"B1","nombre":"B","stock":0}).encode()
        event={"httpMethod":"POST","path":"/productos","isBase64Encoded":True,"body":base64.b64encode(raw).decode()}
        self.assertEqual(app.handler(event,None)["statusCode"],201)
    def test_storage_failure(self):
        with patch.object(app,"get_item",side_effect=RuntimeError("private details")):
            result=self.call("GET","/productos/P01")
            self.assertEqual(result["statusCode"],500)
            self.assertNotIn("private details",result["body"])

if __name__ == "__main__": unittest.main()
