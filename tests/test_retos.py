import unittest
import json
import os
from unittest.mock import patch
import app

class RetosTest(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"STORE":"memory"});self.env.start()
        self.addCleanup(self.env.stop);app.MEMORY.clear()
    def read(self,path):return app.handler({"httpMethod":"GET","path":path},None)
    def test_info(self):
        result=self.read("/info")
        self.assertEqual(result["statusCode"],200)
        self.assertIn("curso",json.loads(result["body"]))
    def test_disponibilidad(self):
        for stock in [0,8]:
            app.MEMORY["A"]={"sku":"A","nombre":"A","stock":stock}
            result=self.read("/productos/A/disponibilidad")
            self.assertEqual(result["statusCode"],200)
            data=json.loads(result["body"])
            self.assertEqual(data["disponible"],stock>0)
            self.assertEqual(data["unidades"],stock)
            self.assertIs(type(data["unidades"]),int)
    def test_ausente(self):
        self.assertEqual(self.read("/productos/NADA/disponibilidad")["statusCode"],404)
