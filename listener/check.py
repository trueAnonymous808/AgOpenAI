"""Looks whether all that was fetched is what downloads.json names, however it came here. Prints the SHA-256 of what has none yet."""
import concurrent.futures
import hashlib
import json
import urllib.parse

from get import HERE, WORK


def main():
    todo, old = (json.loads(p.read_text(encoding="utf-8")) for p in (HERE / "downloads.json", HERE.parent / "trial" / "downloads.json"))
    name = lambda f: urllib.parse.unquote(f["url"].rpartition("/")[2])
    files = [(f, WORK / "voices" / use / name(f)) for use in ("teach", "test") for v in todo[use].values() for f in v.values()]
    files += [(f, WORK / "people" / f"{lang}.{use}.tar.gz") for lang, uses in todo["people"].items() for use, f in uses.items()]
    files += [(f, WORK / "kokoro" / path) for path, f in todo["kokoro"].items()]
    files += [(f, WORK.parent / "voices" / lang / name(f)) for lang, voices in old["voices"].items() for v in voices for f in v.values()]
    look = lambda x: (x[1].stat().st_size == x[0]["size"], hashlib.sha256(x[1].read_bytes()).hexdigest()) if x[1].exists() else (False, "missing")
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for (f, path), (size, digest) in zip(files, pool.map(look, files), strict=True):
            if not size or f["sha256"] and f["sha256"] != digest:
                print("BAD", path, digest)
                bad += 1
            elif not f["sha256"]:
                print(path.name, digest)
    print(len(files), "files,", bad, "bad")


if __name__ == "__main__":
    main()
