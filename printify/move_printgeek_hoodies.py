"""Move the 4 Print Geek hoodies (bp 77 / pp 27, ~$28 US shipping) to SwiftPOD (pp 39, ~$9).

Owner's call 2026-12-01. Same back art (filled to SwiftPOD's 14 x 16 in back area, top-aligned, like the
other hoodies), same colours (Charcoal -> Dark Heather), S-2XL, $29.99 flat. New products are created and
published next to the old ones; the Shopify listing swap (handle, SEO, collections, photos) and deleting
the old products happen afterwards. Pairs saved to printify/moved_printgeek.json.

    python3 printify/move_printgeek_hoodies.py            # dry run
    python3 printify/move_printgeek_hoodies.py --apply
"""
import json
import sys
from pathlib import Path

from clone_product import build
from create_products import Printify

SHOP, BP, OLD_PP, NEW_PP = 29509655, 77, 27, 39
PRICE = 2999
RENAMED = {"Charcoal": "Dark Heather"}
AREA_W, AREA_H = 4200, 4800
OUT = Path(__file__).with_name("moved_printgeek.json")


def main(apply):
    api = Printify(None)
    moved = json.loads(OUT.read_text()) if OUT.exists() else {}
    page = 1
    while True:
        r = api.get(f"/shops/{SHOP}/products.json?limit=50&page={page}")
        for p in r["data"]:
            if p["blueprint_id"] != BP or p["print_provider_id"] != OLD_PP or p["id"] in moved:
                continue
            src = api.get(f"/shops/{SHOP}/products/{p['id']}.json")
            colors = {}
            for v in src["variants"]:
                if v["is_enabled"]:
                    c = v["title"].split(" / ")[0].strip()
                    colors[RENAMED.get(c, c)] = None
            body, missing = build(api, src, BP, NEW_PP, colors, PRICE, price_of=lambda c, s: PRICE,
                                  sizes=["S", "M", "L", "XL", "2XL"])
            for area in body["print_areas"]:
                for ph in area["placeholders"]:
                    if ph["position"] == "back" and len(ph["images"]) == 1:
                        img = ph["images"][0]
                        si = next(i for a in src["print_areas"] for x in a["placeholders"] for i in x["images"]
                                  if i["id"] == img["id"])
                        ratio = (si["height"] / si["width"]) * (AREA_W / AREA_H)
                        img["scale"] = round(min(1.0, 1 / ratio), 4)
                        img.update(x=0.5, y=round(img["scale"] * ratio / 2, 4))
            print(f"{'make' if apply else 'plan'}  {p['title']}: {sorted(colors)}, {len(body['variants'])} variants"
                  + (f" (missing {missing})" if missing else ""), body["print_areas"][0]["placeholders"])
            if not apply:
                continue
            body.update(title=src["title"], description=src["description"], tags=src["tags"])
            new = api.post(f"/shops/{SHOP}/products.json", body)
            api.post(f"/shops/{SHOP}/products/{new['id']}/publish.json", {
                "title": True, "description": True, "images": True, "variants": True,
                "tags": True, "keyFeatures": True, "shipping_template": True})
            cost = [v["cost"] for v in new["variants"] if v["is_enabled"]]
            moved[p["id"]] = {"title": p["title"], "old_shopify": src["external"]["id"], "new_printify": new["id"]}
            OUT.write_text(json.dumps(moved, indent=2))
            print(f"      created {new['id']}, cost ${min(cost) / 100:.2f}-${max(cost) / 100:.2f}", flush=True)
        if r["current_page"] >= r["last_page"]:
            break
        page += 1


if __name__ == "__main__":
    main("--apply" in sys.argv)
