"""Fetches what downloads.json names into trial/work/, and nothing else. A file whose size or SHA-256 differs is thrown away."""
import concurrent.futures
import hashlib
import json
import pathlib
import urllib.request
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
WORK = HERE / "work"


def fetch(item, folder):
    to = folder / item["url"].rpartition("/")[2]
    if to.exists():
        return to
    folder.mkdir(parents=True, exist_ok=True)
    part, digest, size = to.with_name(to.name + ".part"), hashlib.sha256(), 0
    print(f"{to.name}  {item['size'] / 1e6:.0f} MB", flush=True)
    with urllib.request.urlopen(urllib.request.Request(item["url"], headers={"User-Agent": "curl/8"}), timeout=60) as r, open(part, "wb") as f:
        while block := r.read(1 << 20):
            f.write(block)
            digest.update(block)
            size += len(block)
    # The small text files have no SHA-256 at the site: their size is all there is.
    if size != item["size"] or item["sha256"] and digest.hexdigest() != item["sha256"]:
        part.unlink()
        raise SystemExit(f"{to.name}: not the file that was named, thrown away")
    part.rename(to)
    return to


def main():
    todo = json.loads((HERE / "downloads.json").read_text(encoding="utf-8"))
    files = [(todo["whisper"], WORK / "download"), (todo["model"], WORK / "model")]
    files += [(f, WORK / "voices" / lang) for lang, voices in todo["voices"].items() for v in voices for f in v.values()]
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        packed = list(pool.map(lambda x: fetch(*x), files))[0]
    to = WORK / "whisper"
    if not to.exists():
        with zipfile.ZipFile(packed) as z:
            z.extractall(to)


if __name__ == "__main__":
    main()
