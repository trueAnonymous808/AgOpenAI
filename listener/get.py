"""Fetches what downloads.json names into trial/work/listener/, and nothing else: voices that say the name, and people who say other things.

  python listener/get.py          about 8 GB. trial/get.py comes first: its voices are used, too.

Of the people's archives only the beginning is fetched ("size"). They are read, never unpacked."""
import concurrent.futures
import hashlib
import json
import pathlib
import time
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
WORK = HERE.parent / "trial" / "work" / "listener"


def fetch(item, to):
    """Path, SHA-256. A file whose size or SHA-256 differs is thrown away; of one that is wanted longer than before only the rest is fetched."""
    if to.exists() and to.stat().st_size == item["size"]:
        return to, item["sha256"] or hashlib.sha256(to.read_bytes()).hexdigest()
    to.parent.mkdir(parents=True, exist_ok=True)
    part, had = to.with_name(to.name + ".part"), to.read_bytes()[:item["size"]] if to.exists() else b""
    for tries in range(4):
        digest, size = hashlib.sha256(had), len(had)
        try:
            ask = urllib.request.Request(item["url"], headers={"User-Agent": "curl/8", "Range": f"bytes={size}-{item['size'] - 1}"})
            with urllib.request.urlopen(ask, timeout=60) as r, open(part, "wb") as f:
                assert not size or r.status == 206, r.status
                f.write(had)
                while size < item["size"] and (block := r.read(min(1 << 20, item["size"] - size))):
                    f.write(block)
                    digest.update(block)
                    size += len(block)
            break
        except OSError as e:
            if tries == 3:
                raise SystemExit(f"{to.name}: {e}") from None
            time.sleep(5 * (tries + 1))
    if size != item["size"] or item["sha256"] and digest.hexdigest() != item["sha256"]:
        part.unlink()
        raise SystemExit(f"{to}: not the file that was named, thrown away")
    part.replace(to)
    print(f"{to.relative_to(WORK)}  {size / 1e6:.0f} MB", flush=True)
    return to, digest.hexdigest()


def main():
    named = HERE / "downloads.json"
    todo = json.loads(named.read_text(encoding="utf-8"))
    files = [(f, WORK / "voices" / use / urllib.parse.unquote(f["url"].rpartition("/")[2])) for use in ("teach", "test") for v in todo[use].values() for f in v.values()]
    files += [(f, WORK / "people" / f"{lang}.{use}.tar.gz") for lang, uses in todo["people"].items() for use, f in uses.items()]
    files += [(f, WORK / "kokoro" / name) for name, f in todo["kokoro"].items()]
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for (item, _), (_, digest) in zip(files, pool.map(lambda x: fetch(*x), files), strict=True):
            item["sha256"] = digest              # the site names none for a part of a file: the first time counts
    named.write_text(json.dumps(todo, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
