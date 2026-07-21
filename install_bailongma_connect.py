#!/usr/bin/env python3
import argparse
import base64
import hashlib
import json
import uuid
import time
from websocket import create_connection, WebSocketTimeoutException

try:
    from nacl.signing import SigningKey
    from nacl.encoding import RawEncoder
except Exception:
    SigningKey = None

TOKEN = "claw2026abc456def789ghi012jkl345"
HOST = "127.0.0.1"
PORTS = [8791, 18789]
PATHS = ["/", "/ws", "/api", "/gateway", "/connect", "/ws/"]


def urlsafe_b64_no_pad(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode('ascii').rstrip('=')


def load_private_key(path: str) -> bytes:
    data = open(path, 'rb').read().strip()
    # allow raw bytes or text base64
    try:
        # try to decode as utf-8 then base64 urlsafe
        s = data.decode('utf-8')
        # accept both standard and urlsafe base64, with or without padding
        pad = '=' * (-len(s) % 4)
        return base64.urlsafe_b64decode(s + pad)
    except Exception:
        return data


def make_device_identity_from_seed(seed: bytes, client_id: str, client_mode: str, role: str, scopes: list, token: str, nonce: str) -> dict:
    # seed expected 32 bytes
    sk = SigningKey(seed)
    vk = sk.verify_key.encode(RawEncoder)
    public_b64 = urlsafe_b64_no_pad(vk)
    # deviceId = sha256(publicKeyBytes) hex
    device_id = hashlib.sha256(vk).hexdigest()
    signed_at = int(time.time() * 1000)
    # build the Lt string used by the JS client
    scopes_str = ",".join(scopes) if scopes else ""
    parts = ["v2", device_id, client_id, client_mode, role, scopes_str, str(signed_at), token or "", nonce or ""]
    msg = "|".join(parts)
    msg_bytes = msg.encode('utf-8')
    sig = sk.sign(msg_bytes).signature
    sig_b64 = urlsafe_b64_no_pad(sig)
    return {
        "id": device_id,
        "publicKey": public_b64,
        "signature": sig_b64,
        "signedAt": signed_at,
        "nonce": nonce,
    }


def send_req(ws, method, params=None, timeout=8):
    req_id = str(uuid.uuid4())
    msg = {"type": "req", "id": req_id, "method": method}
    if params is not None:
        msg["params"] = params
    ws.send(json.dumps(msg))
    # wait for a matching res
    start = time.time()
    while time.time() - start < timeout:
        try:
            data = ws.recv()
        except WebSocketTimeoutException:
            continue
        except Exception as e:
            raise
        try:
            obj = json.loads(data)
        except Exception:
            continue
        if isinstance(obj, dict) and obj.get("type") == "res" and obj.get("id") == req_id:
            return obj
        # sometimes server sends events first; return those as well
        if isinstance(obj, dict) and obj.get("type") == "event":
            return {"event": obj.get("event"), "payload": obj.get("payload")}
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--device-key", help="Path to device private key (base64 urlsafe or raw 32 bytes)")
    args = parser.parse_args()

    device_seed = None
    if args.device_key:
        if SigningKey is None:
            print("PyNaCl is required for device signing. Install with: pip install pynacl")
            raise SystemExit(1)
        try:
            device_seed = load_private_key(args.device_key)
            if len(device_seed) not in (32, 64):
                print("Warning: loaded private key length is", len(device_seed))
        except Exception as e:
            print("Failed to load device key:", e)
            raise

    found = None
    for p in PORTS:
        for pa in PATHS:
            url = f"ws://{HOST}:{p}{pa}?token={TOKEN}"
            print("Trying:", url)
            try:
                ws = create_connection(url, timeout=3)
            except Exception as e:
                print("connect failed:", e)
                continue
            try:
                # set short timeout for recv
                ws.settimeout(5)
                # try a connect handshake
                connect_params = {
                    "minProtocol": 4,
                    "maxProtocol": 4,
                    "client": {"id": "cli-installer", "version": "1.0"},
                    "auth": {"authToken": TOKEN}
                }
                print("Sending connect request...")
                res = send_req(ws, "connect", connect_params, timeout=6)
                print("Connect result:", res)

                # If server sent a challenge event, finish the signed handshake
                if isinstance(res, dict) and res.get("event") == "connect.challenge" and device_seed is not None:
                    nonce = res.get("payload", {}).get("nonce")
                    print("Received nonce, building device identity and signing...")
                    device_identity = make_device_identity_from_seed(
                        device_seed,
                        client_id="cli-installer",
                        client_mode="cli",
                        role="operator",
                        scopes=["operator.read","operator.write"],
                        token=TOKEN,
                        nonce=nonce,
                    )
                    # send signed connect
                    signed_params = {
                        "minProtocol": 4,
                        "maxProtocol": 4,
                        "client": {"id": "cli-installer", "version": "1.0"},
                        "auth": {"authToken": TOKEN},
                        "deviceIdentity": device_identity,
                    }
                    print("Sending signed connect...")
                    res_signed = send_req(ws, "connect", signed_params, timeout=6)
                    print("Signed connect result:", res_signed)

                # after connect, try skills.search
                print("Sending skills.search...")
                res2 = send_req(ws, "skills.search", {"q": "白龙马", "limit": 6}, timeout=6)
                print("skills.search result:", res2)
                # parse slugs
                slugs = []
                if isinstance(res2, dict):
                    payload = res2.get("payload") or res2.get("result") or res2
                    if isinstance(payload, dict):
                        items = payload.get("items") or payload.get("results") or payload.get("skills")
                        if isinstance(items, list):
                            for it in items:
                                if isinstance(it, dict) and it.get("slug"):
                                    slugs.append(it.get("slug"))
                                elif isinstance(it, dict) and it.get("id"):
                                    slugs.append(it.get("id"))
                    elif isinstance(payload, list):
                        for it in payload:
                            if isinstance(it, dict) and it.get("slug"):
                                slugs.append(it.get("slug"))
                if slugs:
                    slug = slugs[0]
                    print("Found slug:", slug)
                    install_res = send_req(ws, "skills.install", {"source": "clawhub", "slug": slug}, timeout=20)
                    print("install result:", install_res)
                    found = True
                    ws.close()
                    break
            except Exception as e:
                print("exchange failed:", e)
            finally:
                try:
                    ws.close()
                except:
                    pass
        if found:
            break
    if not found:
        print("No working WS endpoint or handshake failed.")
