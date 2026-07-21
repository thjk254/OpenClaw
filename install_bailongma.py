#!/usr/bin/env python3
import json
import uuid
import time

try:
    import websocket
except Exception as e:
    print("websocket-client not installed; run: python -m pip install websocket-client")
    raise

TOKEN = "claw2026abc456def789ghi012jkl345"
HOST = "127.0.0.1"
PORTS = [8791, 18789]
PATHS = ["/", "/ws", "/api", "/gateway", "/connect", "/ws/"]


def try_ws(url, timeout=5):
    print(f"\nTrying: {url}")
    try:
        ws = websocket.create_connection(url, timeout=timeout)
    except Exception as e:
        print(f"Connect failed: {e}")
        return None

    try:
        req_id = "search-" + str(uuid.uuid4())
        req = {"type": "req", "id": req_id, "method": "skills.search", "params": {"q": "白龙马", "limit": 6}}
        ws.send(json.dumps(req))
        resp = ws.recv()
        print("Received:", resp)
        try:
            obj = json.loads(resp)
        except Exception:
            obj = None
        payload = None
        if isinstance(obj, dict):
            payload = obj.get("payload") or obj
        else:
            payload = obj

        slugs = []
        if isinstance(payload, list):
            for it in payload:
                if isinstance(it, dict):
                    if it.get("slug"): slugs.append(it.get("slug"))
                    elif it.get("id"): slugs.append(it.get("id"))
        elif isinstance(payload, dict):
            items = payload.get("items") or payload.get("results") or payload.get("skills")
            if isinstance(items, list):
                for it in items:
                    if isinstance(it, dict):
                        if it.get("slug"): slugs.append(it.get("slug"))
                        elif it.get("id"): slugs.append(it.get("id"))

        if slugs:
            return ws, url, slugs
    except Exception as e:
        print(f"Exchange failed: {e}")
        try:
            ws.close()
        except:
            pass
        return None

    try:
        ws.close()
    except:
        pass
    return None


if __name__ == "__main__":
    found = None
    for p in PORTS:
        for pa in PATHS:
            url = f"ws://{HOST}:{p}{pa}?token={TOKEN}"
            r = try_ws(url)
            if r:
                found = r
                break
        if found:
            break

    if not found:
        print("No working WS endpoint discovered.")
        raise SystemExit(2)

    ws, url, slugs = found
    slug = slugs[0]
    print(f"Attempting install of slug: {slug} on {url}")
    install_id = "install-" + str(uuid.uuid4())
    install_req = {"type": "req", "id": install_id, "method": "skills.install", "params": {"source": "clawhub", "slug": slug}}
    try:
        ws.send(json.dumps(install_req))
        resp2 = ws.recv()
        print("Install response:", resp2)
    except Exception as e:
        print(f"Install exchange failed: {e}")
    finally:
        try:
            ws.close()
        except:
            pass
