"""Chinese check on Nano (E+vision): Mandarin chat, a short reasoning question, zh->en and en->zh translation.
Default thinking (on) plus a thinking-off voice-style variant. usage: zh_check.py OUT.json"""
import json, sys, time, urllib.request

URL = "http://127.0.0.1:8790/v1/chat/completions"
PROMPTS = [
    ("chat", "你好！今天有点累，能给我推荐一个放松的周末活动吗？"),
    ("reasoning", "小明有 3 个苹果，他给了小红 1 个，又买了 5 个，然后吃掉了 2 个。小明现在有几个苹果？请简单说明计算过程。"),
    ("zh->en", "请把这句话翻译成英文：“我们下周一上午十点在会议室讨论新项目的预算。”"),
    ("en->zh", "Translate into natural Simplified Chinese: \"The recording will start automatically when the game begins, and you can watch it later on your TV.\""),
    ("explain", "用两三句话解释一下什么是机器学习，适合给小学生听。"),
]
rows = []
for kind, prompt in PROMPTS:
    for thinking in (True, False):
        body = {"model": "nemochonk-nano-95b-a7b-preview", "max_tokens": 4096, "messages": [{"role": "user", "content": prompt}],
                **({} if thinking else {"chat_template_kwargs": {"enable_thinking": False}})}
        t = time.perf_counter()
        d = json.load(urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), {"content-type": "application/json"}), timeout=600))
        m = d["choices"][0]["message"]
        rows.append({"kind": kind, "thinking": thinking, "prompt": prompt, "answer": m.get("content"), "seconds": round(time.perf_counter() - t, 1),
                     "usage": d.get("usage")})
        print(json.dumps(rows[-1], ensure_ascii=False)[:700], flush=True)
json.dump(rows, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
