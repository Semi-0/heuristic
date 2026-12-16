"""Fetch a bounded public HTTPS document for Soul, with pinned DNS on each hop."""
import hashlib
import datetime
import html.parser
import http.client
import ipaddress
import json
import re
import signal
import socket
import ssl
import sys
import urllib.parse


class VisibleText(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "template"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


MAX_BYTES = 4 * 1024 * 1024


def download(url):
    for _ in range(5):
        if len(url) > 4096 or any(ord(c) < 33 for c in url):
            raise ValueError("Invalid URL")
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.port not in (443, None) or u.username is not None or not u.hostname:
            raise ValueError("Use a public HTTPS URL on port 443 without credentials")
        host = u.hostname.encode("idna").decode("ascii")
        if not re.fullmatch(r"[a-zA-Z0-9.-]+", host):
            raise ValueError("Expected a DNS name or public IPv4 address")
        addrs = socket.getaddrinfo(host, 443, socket.AF_INET, socket.SOCK_STREAM)
        for addr in addrs:
            ip = ipaddress.ip_address(addr[4][0])
            if not ip.is_global or ip.is_multicast or ip.is_reserved:
                raise ValueError("Destination is outside the public IPv4 range")
        conn = http.client.HTTPSConnection(host, timeout=6)
        try:
            with socket.create_connection(addrs[0][4], timeout=6) as raw:
                conn.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
                conn.request("GET", urllib.parse.urlunsplit(("", "", u.path or "/", u.query, "")),
                             headers={"User-Agent": "Lain-Web-Reader/1", "Accept-Encoding": "identity"})
                res = conn.getresponse()
                if res.status in {301, 302, 303, 307, 308} and res.getheader("Location"):
                    url = urllib.parse.urljoin(url, res.getheader("Location"))
                    continue
                mime = res.headers.get_content_type()
                if not (mime.startswith("text/") or mime in {"application/json", "application/xml", "application/rss+xml", "application/xhtml+xml"}):
                    raise ValueError(f"Unsupported response type {mime} (HTTP {res.status})")
                data = res.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise ValueError("Document exceeds the 4 MiB limit")
                return url, res.status, mime, data.decode(res.headers.get_content_charset() or "utf-8", "replace")
        finally:
            conn.close()
    raise ValueError("Redirect limit reached")


def fetch(url):
    address, fragment = urllib.parse.urldefrag(url)
    offset = 0
    expected = None
    if fragment.startswith("lain-page="):
        match = re.fullmatch(r"lain-page=(\d{1,8})-([0-9a-f]{64})", fragment)
        if not match:
            raise ValueError("Invalid page cursor")
        offset, expected = int(match[1]), match[2]
    final, status, mime, body = download(address)
    if mime == "text/html":
        view = VisibleText()
        view.feed(body)
        body = " ".join(" ".join(view.parts).split())
    digest = hashlib.sha256(body.encode()).hexdigest()
    if expected and expected != digest:
        raise ValueError("Document changed since the previous page")
    if offset > len(body):
        raise ValueError("Offset beyond document")
    end = offset + 5000
    return dict(url=final, status=status, text=body[offset:end], offset=offset,
                total_chars=len(body), truncated=end < len(body),
                next=f"{final}#lain-page={end}-{digest}" if end < len(body) else None)


class DuckResults(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.results = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "result__a" in attrs.get("class", "").split():
            link = urllib.parse.urljoin("https://duckduckgo.com", attrs.get("href", ""))
            u = urllib.parse.urlsplit(link)
            if u.hostname == "duckduckgo.com" and u.path.startswith("/l/"):
                link = urllib.parse.parse_qs(u.query).get("uddg", [""])[0]
            self.anchor = {"title": "", "url": link}

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor["title"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor is not None:
            if self.anchor["url"].startswith(("http://", "https://")):
                self.results.append(self.anchor)
            self.anchor = None


def search(query):
    import xml.etree.ElementTree as ET
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
        raise ValueError("Expected a query of 1 to 500 characters")
    q = urllib.parse.quote_plus(query)
    try:
        _, code, _, page = download("https://html.duckduckgo.com/html/?q=" + q)
        hits = DuckResults()
        hits.feed(page)
        if code == 200 and hits.results:
            return dict(provider="DuckDuckGo", results=hits.results[:10])
    except (OSError, ValueError, http.client.HTTPException):
        pass
    _, code, _, page = download("https://www.bing.com/search?format=rss&q=" + q)
    if code != 200:
        raise ValueError(f"Search unavailable (fallback HTTP {code})")
    hits = [{"title": item.findtext("title"), "url": item.findtext("link"),
             "snippet": (item.findtext("description") or "")[:400]} for item in ET.fromstring(page).findall("./channel/item")]
    return dict(provider="Bing RSS", results=hits[:10])


if __name__ == "__main__":
    def timeout(*_):
        raise TimeoutError("Fetch deadline reached")
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(15)
    try:
        result = search(sys.argv[2]) if sys.argv[1] == "--search" else fetch(sys.argv[1])
    except Exception as exc:
        result = dict(error=str(exc)[:350])
    result["retrieved"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    print(json.dumps(result, ensure_ascii=False))
