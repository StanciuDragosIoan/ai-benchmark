# Local relay: 127.0.0.1:18434 -> Runpod proxy, adding a User-Agent (Cloudflare blocks Python-urllib). Streams responses through.
import sys, http.client, http.server, socketserver
HOST = sys.argv[1]  # e.g. 52xvqy636e9dh5-11434.proxy.runpod.net

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def _fwd(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        hdr = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "user-agent", "connection", "accept-encoding")}
        hdr["User-Agent"] = "llmbench-relay/1.0"
        c = http.client.HTTPSConnection(HOST, timeout=3600)
        c.request(self.command, self.path, body=body or None, headers=hdr)
        r = c.getresponse()
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in ("transfer-encoding", "connection", "content-length", "content-encoding"):
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        while True:
            line = r.readline()
            if not line:
                break
            self.wfile.write(line); self.wfile.flush()
        self.close_connection = True
    do_GET = do_POST = _fwd
    def log_message(self, *a): pass

class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 18434
S(("127.0.0.1", PORT), H).serve_forever()
