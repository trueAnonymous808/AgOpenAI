"""Speech to text, by the Worker in cloud/. Only this part of the service ever uses the internet, and only for a recording
that the driver has just made and agreed to send: the sound, its language and a random number, nothing else."""
import json
import urllib.error
import urllib.parse
import urllib.request

MOST = 96 * 1024            # bytes of a recording; the Worker takes no more
WEBM = b"\x1a\x45\xdf\xa3"  # how every WebM file begins
WAIT = 15


class Away(Exception):
    """Why there is no text: "offline", "used-up", "deaf-memory" or "failed"."""


class _Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None         # the recording goes to the one address and nowhere else


OPEN = urllib.request.build_opener(_Stay)


def usable(address):
    """Encrypted, or on this very machine."""
    try:
        u = urllib.parse.urlsplit(address)
        return bool(u.hostname) and (u.scheme == "https" or u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1"))
    except (ValueError, TypeError, AttributeError):
        return False


def hear(address, sound, lang, day, wait=WAIT):
    """What was said, "" when there were no words."""
    req = urllib.request.Request(address.rstrip("/") + "/v1/hear", sound, {
        "Content-Type": "audio/webm", "X-Lang": lang.split("-")[0], "X-Day": day, "User-Agent": "AgOpenAI"})
    try:
        with OPEN.open(req, timeout=wait) as r:
            told = json.loads(r.read(8192))
        return told["text"].strip() if isinstance(told["text"], str) else ""
    except urllib.error.HTTPError as e:
        e.close()
        raise Away("used-up" if e.code == 429 else "failed") from None
    except OSError:
        raise Away("offline") from None         # no network, no name, no answer in time
    except Exception:                           # an answer that is none: a hotel's sign-in page, for example
        raise Away("failed") from None
