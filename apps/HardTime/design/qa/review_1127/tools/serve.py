"""Local QA only; record worker image requests as well as main-thread requests."""
import functools
import json
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

root, log, port = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
log.parent.mkdir(parents=True, exist_ok=True)

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        p = Path(self.translate_path(self.path))
        with log.open('a') as f:
            f.write(json.dumps({'t': time.time(), 'path': self.path,
                                'bytes': p.stat().st_size if p.is_file() else 0}) + '\n')
        super().do_GET()

    def log_message(self, *_):
        pass

class Server(ThreadingHTTPServer):
    request_queue_size = 256

Server(('127.0.0.1', port), functools.partial(Handler, directory=root)).serve_forever()
