"""Match a Shopify listing's imported photos to the Printify mockups they came from (by thumbnail).

Input file: first line "<shopify product id> <printify product id>", then "<media id> <cdn file token>" per
photo (token = the number before _4096 in the cdn.shopify.com file name). Prints JSON
[{media, color, view}] in Shopify order. Used for the Print Geek -> SwiftPOD hoodie move (2026-12-01).

    python3 printify/match_printify_media.py LISTING.txt > matched.json
"""
import io
import json
import sys

import requests
from PIL import Image

from create_products import Printify

CDN = "https://cdn.shopify.com/s/files/1/0765/5086/5057/files/{}_4096_256x.jpg"


def thumb(url):
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    im = Image.open(io.BytesIO(r.content)).convert("RGB").resize((32, 32), Image.BILINEAR)
    return list(im.getdata())


def dist(a, b):
    return sum((x - y) ** 2 for p, q in zip(a, b) for x, y in zip(p, q))


def main(path):
    lines = open(path).read().split("\n")
    _, pid = lines[0].split()
    media = [l.split() for l in lines[1:] if l.strip()]
    p = Printify(None).get(f"/shops/29509655/products/{pid}.json")
    color_of = {v["id"]: v["title"].split(" / ")[0] for v in p["variants"] if v["is_enabled"]}
    cands = []
    for im in p["images"]:
        colors = {color_of[v] for v in im["variant_ids"] if v in color_of}
        view = im["src"].split("camera_label=")[-1]
        cands.append((sorted(colors)[0], view, thumb(im["src"] + "&s=256")))
    out, used = [], set()
    for mid, token in media:
        t = thumb(CDN.format(token))
        ranked = sorted(range(len(cands)), key=lambda i: dist(t, cands[i][2]))
        best = next(i for i in ranked if i not in used)
        used.add(best)
        gap = dist(t, cands[ranked[1]][2]) / max(1, dist(t, cands[ranked[0]][2]))
        out.append({"media": mid, "color": cands[best][0], "view": cands[best][1], "margin": round(gap, 2)})
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
