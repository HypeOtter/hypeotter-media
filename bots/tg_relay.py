#!/usr/bin/env python3
"""Telegram -> private repo relay (replaces the webhook). Reads new bot updates with getUpdates and
dispatches each one to HypeOtter/HypeOtter as repository_dispatch tg_update (review_hook, dm_hook, asks).
Offset lives in the private repo at social/tg_offset.txt. Logs never print message text or usernames."""
import base64, json, os, requests
TOK = os.environ["TELEGRAM_BOT_TOKEN"].strip().removeprefix("bot").strip(); API = f"https://api.telegram.org/bot{TOK}"
PRIV = "HypeOtter/HypeOtter"
H = {"Authorization": f"Bearer {os.environ['PRIVATE_DATA_TOKEN']}", "Accept": "application/vnd.github+json"}
OFF = "social/tg_offset.txt"


def get_off():
    r = requests.get(f"https://api.github.com/repos/{PRIV}/contents/{OFF}", headers=H, timeout=30)
    if r.status_code == 404: return 0, None
    r.raise_for_status(); j = r.json()
    t = base64.b64decode(j["content"]).decode().strip()
    return (int(t) if t.isdigit() else 0), j["sha"]


def put_off(n, sha):
    body = {"message": "tg relay offset [skip ci]", "content": base64.b64encode(f"{n}\n".encode()).decode(), "branch": "main",
            "committer": {"name": "HypeOtter bot", "email": "357183714+HypeOtter@users.noreply.github.com"}}
    if sha: body["sha"] = sha
    requests.put(f"https://api.github.com/repos/{PRIV}/contents/{OFF}", headers=H, json=body, timeout=30).raise_for_status()


def main():
    info = requests.get(f"{API}/getWebhookInfo", timeout=30).json().get("result", {})
    if info.get("url"):
        requests.post(f"{API}/deleteWebhook", data={"drop_pending_updates": "false"}, timeout=30)
        print("webhook removed")
    off, sha = get_off()
    ups = requests.get(f"{API}/getUpdates", params={"offset": off, "timeout": 0,
                       "allowed_updates": json.dumps(["message", "callback_query"])}, timeout=40).json().get("result", [])
    if not ups: print("no updates"); return
    last = off
    for u in ups:
        r = requests.post(f"https://api.github.com/repos/{PRIV}/dispatches", headers=H,
                          json={"event_type": "tg_update", "client_payload": {"update": u}}, timeout=30)
        if r.status_code >= 300:
            print("dispatch failed", r.status_code); break
        last = u["update_id"] + 1
    if last != off:
        put_off(last, sha)
    print("relayed", sum(1 for u in ups if u["update_id"] < last), "of", len(ups))


if __name__ == "__main__":
    main()
