"""Image-prompt probe, thinking off: greedy 256-token text (T=0; the chat endpoint has no logprobs).
usage: image_lp.py URL OUT | image_lp.py --cmp A B"""
import base64, json, sys, urllib.request, glob, os
if sys.argv[1] == "--cmp":
    a, b = json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
    for x, y in zip(a, b):
        n = 0
        for p, q in zip(x["text"], y["text"]):
            if p != q: break
            n += 1
        print(json.dumps({"image": x["image"], "prompt_tokens": [x["prompt_tokens"], y["prompt_tokens"]],
            "text_identical": x["text"] == y["text"], "text_prefix_chars": f"{n}/{max(len(x['text']), len(y['text']))}"}))
    sys.exit()
url, out = sys.argv[1], sys.argv[2]; res = []
def call(body):
    return json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900))
for path in sorted(glob.glob("/tmp/vimg/*.png") + glob.glob("/tmp/vimg/*.jpg")):
    kind = "png" if path.endswith("png") else "jpeg"
    b = base64.b64encode(open(path, "rb").read()).decode()
    msgs = [{"role": "user", "content": [{"type": "text", "text": "List every piece of visible text in this image, top to bottom."},
                                         {"type": "image_url", "image_url": {"url": f"data:image/{kind};base64,{b}"}}]}]
    base = {"model": "nemochonk-nano-95b-a7b-preview", "temperature": 0.0, "messages": msgs, "chat_template_kwargs": {"enable_thinking": False}}
    g = call({**base, "max_tokens": 256})
    res.append({"image": os.path.basename(path), "prompt_tokens": g["usage"]["prompt_tokens"], "text": g["choices"][0]["message"]["content"]})
    print(os.path.basename(path), g["usage"]["prompt_tokens"], repr(g["choices"][0]["message"]["content"][:80]), flush=True)
json.dump(res, open(out, "w"))
