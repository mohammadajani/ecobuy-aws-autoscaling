import hashlib
import logging
import os
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

logging.basicConfig(filename=os.getenv("LOG_PATH", "ecobuy.log"),
                    level=logging.INFO, format="%(asctime)s %(message)s")
HOST = socket.gethostname()

class Shop(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body, content_type, status = "ok", "text/plain", 200
        else:
            body = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>EcoBuy</title><body style="font:20px system-ui;background:#edf5ed;color:#153d29;margin:5vw">
<h1>EcoBuy</h1><p>Cloud compute prototype</p>
<h2>Sample catalog</h2><ul><li>Reusable water bottle</li>
<li>Canvas shopping bag</li><li>Recycled notebook</li></ul>
<p>Served by {HOST}</p></body></html>"""
            content_type, status = "text/html; charset=utf-8", 200
            if self.path != "/":
                body, content_type, status = "Not found", "text/plain", 404
            elif os.getenv("BENCHMARK_WORK") == "enabled":
                hashlib.pbkdf2_hmac("sha256", b"ecobuy", b"demo-work", 120000)
        payload = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-EcoBuy-Host", HOST)
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        if self.path != "/health":
            logging.info("%s %s", self.client_address[0], fmt % args)

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.getenv("PORT", "8080"))), Shop).serve_forever()
