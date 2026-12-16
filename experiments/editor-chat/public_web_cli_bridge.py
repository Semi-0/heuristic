"""Per-run Unix socket for read-only public web requests from isolated CLI jobs."""
import json
import os
import signal
import socketserver
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler
from public_web import download, fetch, search


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            target = urllib.parse.urlsplit(self.path)
            params = urllib.parse.parse_qs(target.query)
            if target.path == "/get":
                _, status, _, text = download(params["url"][0])
                content, kind = text.encode(), "text/plain; charset=utf-8"
            else:
                if target.path == "/fetch":
                    value = fetch(params["url"][0])
                elif target.path == "/search":
                    value = search(params["q"][0])
                else:
                    self.send_error(404)
                    return
                status, content, kind = 200, json.dumps(value).encode(), "application/json"
        except Exception as exc:
            status, content, kind = 400, json.dumps({"error": str(exc)[:350]}).encode(), "application/json"
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *_):
        pass


class Server(socketserver.ForkingMixIn, socketserver.UnixStreamServer):
    max_children = 2

    def finish_request(self, request, address):
        signal.alarm(15)
        super().finish_request(request, address)


if __name__ == "__main__":
    os.umask(0o077)
    with Server(sys.argv[1], Handler) as server:
        server.serve_forever()
