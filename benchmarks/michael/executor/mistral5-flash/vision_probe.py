"""Engine image acceptance probe: one data-URL PNG (blue background, red circle left, green square right, white digit 7)."""
import base64, json, sys, time, urllib.request
url, model = sys.argv[1], sys.argv[2]; effort = sys.argv[3] if len(sys.argv) > 3 else None
img = base64.b64encode(open("/home/ops/nc/vision_probe.png", "rb").read()).decode()
body = {"model": model, "max_tokens": 2048, "messages": [{"role": "user", "content": [
    {"type": "text", "text": "Describe this image in one sentence: background colour, each shape with its colour and side, and any digit."},
    {"type": "image_url", "image_url": {"url": "data:image/png;base64," + img}}]}], **({"reasoning_effort": effort} if effort else {})}
t = time.time()
try:
    with urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900) as r:
        d = json.load(r)
    print(json.dumps({"ok": True, "seconds": round(time.time() - t, 1), "usage": d.get("usage"), "answer": d["choices"][0]["message"].get("content")}))
except urllib.error.HTTPError as e:
    print(json.dumps({"ok": False, "status": e.code, "body": e.read().decode()[:400]}))
