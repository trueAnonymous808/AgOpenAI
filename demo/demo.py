"""The panel with a made-up machine: python demo/demo.py [port] [speech.json]    then open http://localhost:5190

speech.json names what turns speech into text, see Helper in service/aoa/helper.py; without it there is no button for speaking.

It starts no guidance program and talks to no module. The names of the buttons come from AgOpenOS and AgOpenWeb beside this folder."""
import json
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOP / "service"))
from aoa import serve  # noqa: E402
from aoa.helper import Helper  # noqa: E402

OS_UI = TOP.parent / "AgOpenOS/rootfs/usr/share/aow/ui"
APP_I18N = TOP.parent / "AgOpenWeb/Shared/AgOpenWeb.RemoteServer/wwwroot/i18n"
FILES = {"/": (TOP / "demo/demo.html", "text/html"), "/ask.js": (TOP / "ui/ask.js", "text/javascript"), "/ask.css": (TOP / "ui/ask.css", "text/css"),
         "/drive.js": (TOP / "ui/drive.js", "text/javascript"), "/drive.json": (TOP / "tests/drive.json", "application/json"),
         "/deeds.js": (TOP / "ui/deeds.js", "text/javascript"), "/listen.js": (TOP / "ui/listen.js", "text/javascript"), "/agronika.json": (TOP / "ui/agronika.json", "application/json"),
         "/spot.js": (TOP / "ui/spot.js", "text/javascript"), "/pet.js": (TOP / "ui/pet.js", "text/javascript"),
         "/mind.js": (TOP / "ui/mind.js", "text/javascript"), "/mind.bin": (TOP / "ui/mind.bin", "application/octet-stream"),
         "/demo.css": (TOP / "demo/demo.css", "text/css"), "/demo.js": (TOP / "demo/demo.js", "text/javascript"), "/style.css": (OS_UI / "style.css", "text/css"), "/i18n.js": (OS_UI / "i18n.js", "text/javascript")}


class Handler(BaseHTTPRequestHandler):
    helper = None

    def log_message(self, *_):
        pass

    def reply(self, status, body, kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        # The same rule as on the terminal, so that what it forbids is noticed here.
        self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in FILES:
            return self.reply(200, FILES[path][0].read_bytes(), FILES[path][1])
        self.reply(404, b"{}")

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if self.path != "/api/ask" or not 0 < length <= serve.MOST:
            return self.reply(400, b"{}")
        self.reply(200, json.dumps(serve.answer(self.helper, self.rfile.read(length)), ensure_ascii=False).encode())


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5190
    if not (OS_UI.exists() and APP_I18N.exists()):
        sys.exit("AgOpenOS and AgOpenWeb must lie beside this folder: the names of the buttons are read from them.")
    Handler.helper = Helper(str(TOP / "knowledge"), str(OS_UI), str(APP_I18N), *sys.argv[2:3])
    ThreadingHTTPServer.request_queue_size = 64       # a browser asks for all files at once; with the usual 5 one was refused now and then on a busy computer
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"http://localhost:{server.server_port}", flush=True)
        server.serve_forever()
