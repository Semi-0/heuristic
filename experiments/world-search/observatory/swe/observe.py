"""Loopback-only view of the three-case pilot. No file browser or write methods."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import time

import score


def handler(port, site, snapshot, *, private_source=False):
    host = f"127.0.0.1:{port}"

    class Handler(BaseHTTPRequestHandler):
        def allowed(self):
            origin = self.headers.get("Origin")
            if private_source and (site or self.headers.get("Sec-Fetch-Site") not in
                                   (None,"same-origin","none")):
                self.send_error(403)
                return False
            if self.headers.get("Host") != host or (origin not in (None, "http://" + host) and (not site or origin != site)):
                self.send_error(403)
                return False
            if self.path not in ("/", "/index.html", "/index.json") or (
                    origin == site and self.path != "/index.json"):
                self.send_error(404)
                return False
            return True

        def headers_for_origin(self):
            self.send_header("Vary", "Origin")
            self.send_header("Cross-Origin-Resource-Policy","same-origin" if not site else "cross-origin")
            self.send_header("X-Frame-Options","DENY")
            if site and self.headers.get("Origin") == site:
                self.send_header("Access-Control-Allow-Origin", site)
                self.send_header("Access-Control-Allow-Methods", "GET")
                self.send_header("Access-Control-Allow-Private-Network", "true")

        def do_OPTIONS(self):
            if self.allowed():
                self.send_response(204)
                self.headers_for_origin()
                self.end_headers()

        def do_GET(self):
            if not self.allowed():
                return
            html, payload = snapshot()
            is_data = self.path == "/index.json"
            body = payload if is_data else html
            self.send_response(200)
            self.headers_for_origin()
            self.send_header("Content-Type", "application/json" if is_data else "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--port", type=int, default=8743)
    parser.add_argument("--site", default="")
    parser.add_argument("--private-source",action="store_true",
                        help="Show agent-authored Lain in memory on loopback only")
    args = parser.parse_args()
    if args.private_source and args.site:
        parser.error("Private planner code cannot be exposed to a Site origin")
    if not (args.run / "runs").is_dir():
        parser.error("Expected a live pilot directory")
    if args.site and (not args.site.startswith("https://") or
                      any(c in args.site[8:] for c in "/\r\n* ")):
        parser.error("Expected a single HTTPS origin")
    def refresh():
        data = score.project(args.run,private_source=args.private_source)
        return tuple(v.encode("utf-8") for v in score.render(data)),data

    snapshot, data = refresh()
    with ThreadingHTTPServer(("127.0.0.1", args.port),
                             handler(args.port, args.site, lambda: snapshot,private_source=args.private_source)) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        print(f"http://127.0.0.1:{args.port}/", flush=True)
        try:
            while True:
                states = [i["lain"]["status"] for i in data["issues"]]
                if ((args.run/"terminal.json").is_file() or
                        all(s in ("graded","ungraded","stopped") for s in states)):
                    time.sleep(60)
                    break
                time.sleep(3)
                snapshot, data = refresh()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
