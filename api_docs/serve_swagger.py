"""Serve Swagger and forward only documented public GET requests to PUCSL.
Run: python api_docs/serve_swagger.py [--port 8080] [--no-browser]
"""
import argparse
import json
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import requests

ROOT = Path(__file__).resolve().parent
UPSTREAM = 'https://gendata.pucsl.gov.lk'
ALLOWED = set(json.loads((ROOT / 'openapi.json').read_text(encoding='utf-8'))['paths'])

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_body(self, status, content, media='application/json; charset=utf-8'):
        self.send_response(status)
        self.send_header('Content-Type', media)
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(content)

    def json_error(self, status, message):
        self.send_body(status, json.dumps({'status': status, 'message': message}).encode())

    def do_GET(self):
        origin = f'http://127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}':
            return self.json_error(403, 'Use ' + origin)
        if self.headers.get('Origin', origin) != origin or self.headers.get('Sec-Fetch-Site') == 'cross-site':
            return self.json_error(403, 'Only requests from this local Swagger page are accepted')
        parts = urlsplit(self.path)
        if parts.scheme or parts.netloc:
            return self.json_error(400, 'Absolute request targets are not accepted')
        if parts.path == '/__swagger_proxy_status':
            return self.send_body(200, b'{"ready":true}')
        if parts.path.startswith('/api/'):
            if parts.path not in ALLOWED:
                return self.json_error(404, 'Not a documented public endpoint')
            try:
                # No browser cookies, credentials, arbitrary headers, redirects or target hosts.
                response = requests.get(UPSTREAM + self.path,
                    headers={'User-Agent': 'PUCSL-Swagger-Local/1.0', 'Accept': 'application/json'},
                    timeout=60, allow_redirects=False)
                media = response.headers.get('Content-Type', 'text/plain; charset=utf-8')
                try:
                    response.json()
                    media = 'application/json; charset=utf-8'
                except ValueError:
                    pass
                return self.send_body(response.status_code, response.content, media)
            except requests.RequestException as exc:
                return self.json_error(502, 'Upstream request failed: ' + str(exc))
        if parts.path == '/':
            self.path = '/swagger.html'
        super().do_GET()

    def do_POST(self):
        self.json_error(405, 'Only GET is supported')
    do_PUT = do_POST
    do_PATCH = do_POST
    do_DELETE = do_POST
    do_OPTIONS = do_POST

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8080)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    except OSError as exc:
        parser.exit(1, f'Cannot start on port {args.port}: {exc}. Try --port 8081.\n')
    url = f'http://127.0.0.1:{server.server_port}/swagger.html'
    print('Swagger with working Try it out:', url, flush=True)
    print('Keep this terminal open. Press Ctrl+C to stop.', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == '__main__':
    main()
