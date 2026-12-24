"""Local-only CS2 and Valorant reference gallery. Requires Pillow.
No media is fetched. For owned previews use images/<SHA256 of UTF-8 image URL>.png (.jpeg, .webp).
Run python Tools/References.py, add --refresh to renew source metadata.
"""
import argparse

from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path
import time
from urllib.parse import quote_plus, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler

from PIL import Image

SOURCES = {
    "cs2": "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en/skins.json",
    "valorant": "https://valorant-api.com/v1/weapons",
}
HOSTS = {"community.akamai.steamstatic.com", "media.valorant-api.com"}
ROOT = Path(__file__).resolve().parents[1] / "References"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url):
    if url not in SOURCES.values():
        raise ValueError("Only source metadata is permitted")
    for attempt in range(2):
        try:
            with build_opener(NoRedirect()).open(url, timeout=15) as response:
                data = response.read(32_000_001)
                if len(data) > 32_000_000:
                    raise ValueError("Oversize download")
                return data
        except OSError as error:
            if attempt or getattr(error, "code", None) in (403, 404, 429):
                raise
            time.sleep(1)


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def metadata(root, key, refresh):
    path = root / (key + ".json")
    if path.exists() and not refresh:
        return json.loads(path.read_bytes())
    raw = fetch(SOURCES[key])
    parsed = json.loads(raw)
    if not (parsed if key == "cs2" else parsed["data"]):
        raise ValueError("Empty response")
    write(path, raw)
    return parsed


def entries(cs, valorant):
    categories = {"sfui_invpanel_filter_melee": "Knife", "sfui_invpanel_filter_gloves": "Gloves"}
    for row in cs:
        kind = categories.get((row.get("category") or {}).get("id"))
        if kind:
            yield dict(game="CS2", kind=kind, id=row["id"], name=row["name"],
                       model=row["weapon"]["name"], image=row.get("image"), clips=[])
    for weapon in valorant["data"]:
        if not weapon["category"].endswith("::Melee"):
            continue
        for skin in weapon["skins"]:
            for variant in skin["chromas"] or [skin]:
                videos = [v.get("streamedVideo") for v in [variant, *skin["levels"]]]
                yield dict(game="Valorant", kind="Knife", id=variant["uuid"],
                           model=skin["displayName"], name=variant["displayName"],
                           image=variant.get("fullRender") or variant.get("displayIcon"),
                           clips=list(dict.fromkeys(v for v in videos if v and v.startswith("https://"))))


def verify(raw):
    with Image.open(BytesIO(raw), formats=["PNG", "JPEG", "WEBP"]) as image:
        if min(image.size) < 16 or max(image.size) > 4096:
            raise ValueError("Invalid dimensions")
        image.load()
        return image.format.lower()


def local_image(root, url):
    stem = sha256(url.encode()).hexdigest()
    try:
        for path in root.glob(stem + ".*"):
            if path.is_symlink():
                raise ValueError("Unexpected symlink")
            try:
                if path.suffix == "." + verify(path.read_bytes()):
                    return path.name, None
            except (OSError, ValueError, SyntaxError):
                continue
        return None, "No verified local image"
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        return None, str(error)


def gallery(rows):
    yield """<!doctype html><meta charset=utf-8><title>References</title>
    <style>body{background:#171e28;color:#eee;font:16px system-ui}a{color:#95caff}
    main{display:grid;grid-template-columns:repeat(auto-fill,minmax(265px,1fr));gap:12px}
    figure{margin:0;padding:14px;background:#222d39}img{object-fit:contain;width:100%;height:170px}
    input{padding:12px;margin:12px;width:60%}</style>
    <h2>CS2 / Valorant · локальные референсы</h2>
    Права принадлежат соответствующим владельцам. Только для изучения.<br>
    <input placeholder="Поиск по игре, модели, названию или Gloves"
    oninput="for(const e of document.querySelectorAll('figure'))e.hidden=!e.dataset.key.includes(this.value.toLowerCase())"><main>"""
    for row in rows:
        key = " ".join(row[k] for k in ("game","kind","model","name")).lower()
        yield f'<figure data-key="{escape(key)}">'
        if row["file"]:
            yield f'<a href="{row["file"]}"><img loading="lazy" src="{row["file"]}"></a>'
        else:
            url = row["image"]
            if url and urlsplit(url).scheme == "https" and urlsplit(url).netloc in HOSTS:
                yield f'<a href="{escape(url)}">Оригинал на сайте источника</a>'
            else:
                yield "Нет изображения"
        yield f'<br>{row["game"]} · {row["kind"]}<br>{escape(row["name"])}<br>'
        for i, clip in enumerate(row["clips"], 1):
            yield f'<a href="{escape(clip)}">Видео {i}</a> '
        yield f'<a href="{escape(row["search"])}">Поиск анимаций</a></figure>'
    yield "</main>"


def run(root, refresh=False):
    images = root / "images"
    if images.is_symlink() or root.is_symlink():
        raise ValueError("Unexpected symlink")
    images.mkdir(parents=True, exist_ok=True)
    rows = list(entries(*(metadata(root, key, refresh) for key in SOURCES)))
    urls = list(dict.fromkeys(r["image"] for r in rows if r["image"]))
    print(len(rows), "entries,", len(urls), "unique images", flush=True)
    results = {url: local_image(images, url) for url in urls}

    for row in rows:
        filename, error = results.get(row["image"], (None, "No source image"))
        row.update(file="images/"+filename if filename else None, error=error,
                   search="https://www.youtube.com/results?search_query="+quote_plus(
                       row["game"]+" "+row["name"]+" inspect animation"))
    write(root / "catalog.json", json.dumps(dict(sources=SOURCES, items=rows),
                                            indent=2, ensure_ascii=False).encode())
    write(root / "index.html", "\n".join(gallery(rows)).encode())
    missing = sum(not row["file"] for row in rows)
    print(len(rows)-missing, "available,", missing, "missing")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    raise SystemExit(run(ROOT, parser.parse_args().refresh))
