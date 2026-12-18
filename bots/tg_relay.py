#!/usr/bin/env python3
"""Telegram -> private repo relay. Long-polls getUpdates and dispatches each update to HypeOtter/HypeOtter
as repository_dispatch tg_update (review_hook, dm_hook, asks). Offset lives in private social/tg_offset.txt.
RELAY_SECONDS>0 keeps polling that long (near-instant taps). Logs never print message text or usernames."""
import base64, json, os, time, requests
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
    r = requests.put(f"https://api.github.com/repos/{PRIV}/contents/{OFF}", headers=H, json=body, timeout=30)
    r.raise_for_status(); return r.json()["content"]["sha"]


def once(off, sha, wait):
    j = requests.get(f"{API}/getUpdates", params={"offset": off, "timeout": wait,
                     "allowed_updates": json.dumps(["message", "callback_query"])}, timeout=wait + 20).json()
    if not j.get("ok"):
        print("getUpdates error", j.get("error_code"), j.get("description")); time.sleep(5); return off, sha
    ups = j.get("result", [])
    if not ups: return off, sha
    last = off
    for u in ups:
        r = requests.post(f"https://api.github.com/repos/{PRIV}/dispatches", headers=H,
                          json={"event_type": "tg_update", "client_payload": {"update": u}}, timeout=30)
        if r.status_code >= 300:
            print("dispatch failed", r.status_code); break
        last = u["update_id"] + 1
    if last != off:
        try: sha = put_off(last, sha)
        except Exception as e: print("offset save failed", type(e).__name__); off2, sha = get_off(); sha = put_off(last, sha)
    print(time.strftime("%H:%M:%S"), "relayed", sum(1 for u in ups if u["update_id"] < last), "of", len(ups),
          "kinds", ",".join(sorted({k for u in ups for k in u if k != "update_id"})))
    return last, sha


def main():
    info = requests.get(f"{API}/getWebhookInfo", timeout=30).json().get("result", {})
    print("webhook set:", bool(info.get("url")), "pending:", info.get("pending_update_count"))
    if info.get("url"):
        requests.post(f"{API}/deleteWebhook", data={"drop_pending_updates": "false"}, timeout=30); print("webhook removed")
    off, sha = get_off()
    end = time.time() + int(os.environ.get("RELAY_SECONDS", "0") or 0)
    while True:
        wait = 25 if time.time() < end else 0
        try: off, sha = once(off, sha, wait)
        except Exception as e: print("poll error", type(e).__name__); time.sleep(10)
        if time.time() >= end: break


if __name__ == "__main__":
    main()
