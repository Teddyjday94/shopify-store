"""Set one flat price per product type (every size, every colour), then sync it to Shopify.

Tees $24.99, hoodies $29.99, crewnecks $25.99 (owner's call, 2026-12-01).
Skips "Sleeve" products (being removed) and any product whose most expensive variant costs more than the new price (it would sell at a loss).
Republishes variants only (images etc. False), like reprice.py, so Shopify keeps titles, tags and photos.

    python3 printify/flat_prices.py            # dry run
    python3 printify/flat_prices.py --apply
"""
import os
import sys
import time

from create_products import Printify

SHOP = 29509655
TARGETS = {"Tee": 2499, "T-Shirt": 2499, "Hoodie": 2999, "Crewneck": 2599}


def target(title):
    return next((c for s, c in TARGETS.items() if title.endswith(s)), None)


def main(apply):
    api = Printify(os.environ.get("PRINTIFY_API_TOKEN"))
    products, page = [], 1
    while True:
        res = api.get(f"/shops/{SHOP}/products.json?limit=50&page={page}")
        products += res["data"]
        if res["current_page"] >= res["last_page"]:
            break
        page += 1
    todo = []
    for p in products:
        price = target(p["title"])
        if price is None or "Sleeve" in p["title"]:
            continue
        enabled = [v for v in p["variants"] if v["is_enabled"]]
        top_cost = max(v["cost"] for v in enabled)
        if top_cost >= price:
            print(f"SKIP  {p['title']}: cost up to ${top_cost / 100:.2f}, above ${price / 100:.2f}")
            continue
        before = sorted({v["price"] / 100 for v in enabled})
        if before == [price / 100]:
            print(f"ok    {p['title']}: already ${price / 100:.2f}")
            continue
        todo.append((p, price))
        print(f"{'set ' if apply else 'plan'}  {p['title']}: {before} -> {price / 100:.2f} (max cost ${top_cost / 100:.2f})")
    print(f"{len(todo)} products to change")
    if not apply:
        return
    for i, (p, price) in enumerate(todo, 1):
        variants = [{"id": v["id"], "price": price} for v in p["variants"] if v["is_enabled"]]
        api.call("PUT", f"/shops/{SHOP}/products/{p['id']}.json", json={"variants": variants})
        api.post(f"/shops/{SHOP}/products/{p['id']}/publish.json", {
            "title": False, "description": False, "images": False, "variants": True,
            "tags": False, "keyFeatures": False, "shipping_template": False})
        print(f"done  {i}/{len(todo)} {p['title']}", flush=True)
        time.sleep(20)  # stay under Printify's publish rate limit


if __name__ == "__main__":
    main("--apply" in sys.argv)
