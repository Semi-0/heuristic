"""Small public-web client for a Soul cli:run script."""
import http.client
import json
import socket
import sys
import urllib.parse


def request(operation, argument):
    if operation not in {"get", "fetch", "search"}:
        raise ValueError("Expected get, fetch, or search")
    conn = http.client.HTTPConnection("web", timeout=5)
    try:
        conn.sock = socket.socket(socket.AF_UNIX)
        conn.sock.settimeout(5)
        conn.sock.connect("/work/soul-web.sock")
        query = urllib.parse.urlencode({"q" if operation == "search" else "url": argument})
        conn.request("GET", "/" + operation + "?" + query)
        response = conn.getresponse()
        text = response.read().decode()
        if response.status >= 400:
            raise ValueError(f"HTTP {response.status}: {text[:300]}")
        return text if operation == "get" else json.loads(text)
    finally:
        conn.close()


if __name__ == "__main__":
    result = request(*sys.argv[1:])
    print(result if isinstance(result, str) else json.dumps(result, ensure_ascii=False))
