"""Serve app/ at http://localhost:8011 (ES modules need http, not file://)."""
import http.server, os, pathlib, sys
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8011
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "app")
http.server.ThreadingHTTPServer(("127.0.0.1", port), http.server.SimpleHTTPRequestHandler).serve_forever()
