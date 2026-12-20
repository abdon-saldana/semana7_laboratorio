"""Adaptador HTTP para Docker; ejecuta el mismo handler, no emula Lambda."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from app import handler

class Request(BaseHTTPRequestHandler):
    def run_request(self):
        size = int(self.headers.get("Content-Length", 0))
        if size > 16384:
            self.send_error(413); return
        body = self.rfile.read(size).decode("utf8") if size else None
        result = handler({"httpMethod": self.command,
                          "path": urlsplit(self.path).path, "body": body}, None)
        payload = result["body"].encode("utf8")
        self.send_response(result["statusCode"])
        for key, value in result["headers"].items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers(); self.wfile.write(payload)
    do_GET = run_request
    do_POST = run_request

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Request).serve_forever()
