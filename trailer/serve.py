# Local static server for recording (big listen backlog, threaded, no caching surprises).
import http.server, functools, sys
class S(http.server.ThreadingHTTPServer):
    request_queue_size = 256
    daemon_threads = True
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
root = sys.argv[1]
S(('127.0.0.1', 8794), functools.partial(H, directory=root)).serve_forever()
