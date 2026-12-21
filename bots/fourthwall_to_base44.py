#!/usr/bin/env python3
"""Fourthwall products -> HypeOtter Base44 Product entity (upsert by source_id). Zero Base44 credits.
Env: FW_USER/FW_PASS (Fourthwall Open API basic auth) and BASE44_TOKEN; omit when the host injects them."""
import os, requests
FW = "https://api.fourthwall.com/open-api/v1.0"; SHOP = "https://hypeotter-shop.fourthwall.com"
API = "https://hypeotter.base44.app/api/entities/Product"
fa = (os.environ["FW_USER"], os.environ["FW_PASS"]) if os.environ.get("FW_USER") else None
H = {"Content-Type": "application/json"}
if os.environ.get("BASE44_TOKEN"): H["Authorization"] = "Bearer " + os.environ["BASE44_TOKEN"].strip()
def cat(n):
    n = n.lower()
    return "Hoodies" if "hoodie" in n else "Hats" if "hat" in n or "snapback" in n else "Stickers" if "sticker" in n else "Tees"
have = {p.get("source_id"): p for p in requests.get(API, headers=H, params={"limit": 500}, timeout=30).json() if p.get("source_id")}
n = 0
for i, p in enumerate(requests.get(f"{FW}/products", params={"size": 100}, auth=fa, timeout=30).json()["results"]):
    d = requests.get(f"{FW}/products/{p['id']}", auth=fa, timeout=30).json()
    vs = d.get("variants", [])
    price = min((v["unitPrice"]["value"] for v in vs), default=0)
    opts = sorted({v["attributes"].get("description", "") for v in vs if v.get("attributes")})
    rec = {"title": p["name"], "slug": p["slug"], "description": (p.get("description") or "").strip(),
           "images": [{"url": im["url"], "alt": p["name"]} for im in (p.get("images") or [])[:4]],
           "price": price, "currency": "USD", "variants": opts, "category": cat(p["name"]),
           "external_url": f"{SHOP}/products/{p['slug']}", "source_id": p["id"],
           "published": p.get("state", {}).get("type") == "AVAILABLE", "sort_order": i}
    if p["id"] in have:
        requests.put(f"{API}/{have[p['id']]['id']}", headers=H, json=rec, timeout=30).raise_for_status()
    else:
        requests.post(API, headers=H, json=rec, timeout=30).raise_for_status()
    n += 1
print("synced", n)
