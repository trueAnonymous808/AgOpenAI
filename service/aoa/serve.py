"""The service on the terminal: python3 -m aoa.serve <socket> <knowledge> <AgOpenOS ui> <AgOpenWeb i18n>

AgOpenOS's server passes a request on as one line of JSON and gets one line back, as it does for "Work together".
What was asked is written down nowhere."""
import json
import os
import socketserver
import sys

from .helper import Helper, Refused

MOST = 64 * 1024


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


def main(path, *folders):
    helper = Helper(*folders)

    class Request(socketserver.StreamRequestHandler):
        timeout = 10

        def handle(self):
            try:
                line = self.rfile.readline(MOST + 1)
                if len(line) <= MOST and line.endswith(b"\n"):
                    self.wfile.write(json.dumps(answer(helper, line), ensure_ascii=False).encode() + b"\n")
            except OSError:
                pass        # the page went away

    if os.path.exists(path):
        os.unlink(path)
    # One after the other: an answer takes milliseconds, and the steering needs the processor more.
    with socketserver.UnixStreamServer(path, Request) as server:
        os.chmod(path, 0o660)
        server.serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
