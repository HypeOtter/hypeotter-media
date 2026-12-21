#!/usr/bin/env python3
"""YouTube RSS -> HypeOtter Base44 Video entity (upsert by youtube_id). Zero Base44 credits.
Env: BASE44_TOKEN (personal access token; omit when the host injects it)."""
import os, requests, xml.etree.ElementTree as ET
CH = "UCELBS0g-7F2gDvwq5pGW5AQ"; API = "https://hypeotter.base44.app/api/entities/Video"
H = {"Content-Type": "application/json"}
if os.environ.get("BASE44_TOKEN"): H["Authorization"] = "Bearer " + os.environ["BASE44_TOKEN"].strip()
ns = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015', 'm': 'http://search.yahoo.com/mrss/'}
root = ET.fromstring(requests.get(f"https://www.youtube.com/feeds/videos.xml?channel_id={CH}", timeout=30).content)
have = {v.get("youtube_id"): v for v in requests.get(API, headers=H, params={"limit": 500}, timeout=30).json()}
new, upd = [], 0
for e in root.findall('a:entry', ns):
    vid = e.find('yt:videoId', ns).text
    rec = {"youtube_id": vid, "title": e.find('a:title', ns).text, "published_at": e.find('a:published', ns).text,
           "type": "short" if "/shorts/" in e.find('a:link', ns).get('href') else "long",
           "thumbnail_url": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
           "views": int(e.find('m:group/m:community/m:statistics', ns).get('views') or 0)}
    if vid in have:
        if have[vid].get("views") != rec["views"]:
            requests.put(f"{API}/{have[vid]['id']}", headers=H, json={"views": rec["views"]}, timeout=30).raise_for_status(); upd += 1
    else:
        rec["is_premium"] = False; rec["published"] = True; new.append(rec)
if new:
    r = requests.post(f"{API}/bulk", headers=H, json=new, timeout=60); print("bulk", r.status_code, r.text[:200]); r.raise_for_status()
print("added", len(new), "updated", upd)
