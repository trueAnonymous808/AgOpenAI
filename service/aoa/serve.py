"""The service on the terminal: python3 -m aoa.serve <socket> <knowledge> <AgOpenOS ui> <AgOpenWeb i18n> [<file about speech, see Helper>]

AgOpenOS's server passes a request on as one line of JSON and gets one line back, as it does for "Work together".
What was asked is written down nowhere."""
import json
import os
import socket
import socketserver
import sys
import time

from .helper import Helper, Refused

MOST = 700 * 1024       # 16 seconds of sound for the machine itself in base64, and a little more


def answer(helper, line):
    try:
        req = json.loads(line)
        if not isinstance(req, dict):
            raise ValueError
        return helper.ask(req)
    except Refused as e:
        return {"error": str(e)}
    except (ValueError, RecursionError):
        return {"error": "bad-request"}
    except Exception as e:
        # The kind of the fault and its place, never the question.
        at = e.__traceback__
        while at.tb_next:
            at = at.tb_next
        print(f"{type(e).__name__} at {os.path.basename(at.tb_frame.f_code.co_filename)}:{at.tb_lineno}", file=sys.stderr)
        return {"error": "internal"}


def receive(sock, longest=3.0):
    """One line, or None when it is too long or has not come in time, however slowly it drips: the next one waits."""
    line, end = b"", time.monotonic() + longest
    while not line.endswith(b"\n"):
        left = end - time.monotonic()
        if left <= 0 or len(line) > MOST:
            return None
        sock.settimeout(left)
        try:
            part = sock.recv(MOST)
        except TimeoutError:
            return None
        if not part:
            return None
        line += part
    return line if len(line) <= MOST else None


def main(path, *folders):
    helper = Helper(*folders)

    class Request(socketserver.BaseRequestHandler):
        def handle(self):
            try:
                if line := receive(self.request):
                    self.request.settimeout(3)
                    self.request.sendall(json.dumps(answer(helper, line), ensure_ascii=False).encode() + b"\n")
            except OSError:
                pass        # the page went away

    # systemd may hold the socket and start this at the first question: then it is number 3, and the path is systemd's.
    given = os.environ.get("LISTEN_PID") == str(os.getpid()) and os.environ.get("LISTEN_FDS") == "1"
    if not given and os.path.exists(path):
        os.unlink(path)
    class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
        # Answers come one after the other (Helper.lock); only a recording that is being heard waits beside them.
        daemon_threads = True

    with Server(path, Request, bind_and_activate=not given) as server:
        if given:
            server.socket.close()
            server.socket = socket.socket(fileno=3)
        else:
            os.chmod(path, 0o660)
        server.serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
