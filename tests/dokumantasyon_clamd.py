"""EXA-16 testleri için clamd taklidi: INSTREAM isteğini okur, içinde VIRUS yazan dosyaya 'FOUND' der. Gerçek tarama yapmaz."""
import socketserver, struct, threading

VIRUS = b'DENEME-VIRUS-ISARETI'


class Clamd:
    """yanit: sabit yanıt (b'' verilirse yanıtsız kapanır). gelen: taranan dosyaların içeriği."""
    def __init__(self): self.yanit, self.gelen = None, []

    def __enter__(self):
        dis = self

        class El(socketserver.StreamRequestHandler):
            def handle(self):
                assert self.rfile.read(10) == b'zINSTREAM\0'; b = b''
                while True:
                    n = struct.unpack('!I', self.rfile.read(4))[0]
                    if not n: break
                    b += self.rfile.read(n)
                dis.gelen.append(b); self.wfile.write(dis.yanit if dis.yanit is not None else b'stream: Deneme.Imza FOUND\0' if VIRUS in b else b'stream: OK\0')
        self.s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), El); self.s.daemon_threads = True; self.yer = '127.0.0.1:%d' % self.s.server_address[1]; threading.Thread(target=self.s.serve_forever, args=(0.05,), daemon=True).start(); return self
    def __exit__(self, *a): self.s.shutdown(); self.s.server_close()
