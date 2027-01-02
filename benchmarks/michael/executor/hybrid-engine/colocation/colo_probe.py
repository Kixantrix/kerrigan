"""Co-residence probe for the voice/decision stack next to the Nano split on ai-02 (run in the voice light-venv).
usage: colo_probe.py measure OUT.json   -> TTS RTF (en, zh zf_xiaobei), STT latency/RTF on those clips, decider latency
       colo_probe.py load SECONDS       -> simulated call load: loop TTS + STT + decider requests (one call's worth)
       colo_probe.py roundtrip OUT.json -> Chinese STT -> Nano -> TTS -> STT check"""
import io, json, os, sys, time, urllib.request
import numpy as np, soundfile as sf

sys.path.insert(0, "/srv/voice/personal-selfhost/services/personal-assistant-voice")
from clanker_voice.light import KokoroTts  # noqa: E402

STT = "http://127.0.0.1:52626/v1/audio/transcriptions"
DECIDER = "http://127.0.0.1:8792/v1/systemone"
NANO = "http://127.0.0.1:8790/v1/chat/completions"
EN = ["Can you check whether the garage door is closed and tell me the weather for tomorrow morning?",
      "Remind me to call the dentist on Tuesday at three in the afternoon."]
ZH = ["请帮我查一下明天早上的天气，然后提醒我带伞。", "我们今天晚上七点在餐厅见面，好吗？"]
QUESTIONS = {"route": {"type": "choice", "instructions": "This is what a user just said to a voice and chat assistant. "
             "Which agent should handle it?", "criteria": {"home": "smart home control", "calendar": "reminders and calendar",
             "chat": "general conversation or questions"}},
             "addressed": {"type": "noul", "instructions": "Is the speaker talking to the assistant (rather than to another person in the room)?"}}


def post_json(url, body, timeout=120):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def stt(audio, rate=24000, lang=None):
    buf = io.BytesIO(); sf.write(buf, audio, rate, format="WAV", subtype="PCM_16"); wav = buf.getvalue()
    bnd = "mbprobe"
    fields = [("model", "r2t2:1.7b")] + ([("language", lang)] if lang else [])
    body = b"".join(f"--{bnd}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields)
    body += (f"--{bnd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.wav\"\r\nContent-Type: audio/wav\r\n\r\n"
             .encode() + wav + f"\r\n--{bnd}--\r\n".encode())
    t = time.perf_counter()
    req = urllib.request.Request(STT, body, {"content-type": f"multipart/form-data; boundary={bnd}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        text = json.loads(r.read()).get("text", "")
    return text, time.perf_counter() - t


def decide(text):
    t = time.perf_counter()
    out = post_json(DECIDER, {"state": text, "questions": QUESTIONS})
    return out["answers"], time.perf_counter() - t


def tts_rtf(tts, text, lang, voice=None):
    t = time.perf_counter(); audio = tts.synth(text, lang, voice); dt = time.perf_counter() - t
    return audio, dt, dt / (len(audio) / tts.sample_rate)


def measure(out):
    tts = KokoroTts(threads=4)
    rows = {"tts": [], "stt": [], "decider": []}
    for lang, texts, voice in (("en", EN, None), ("zh", ZH, "zf_xiaobei")):
        for text in texts:
            audio, dt, rtf = tts_rtf(tts, text, lang, voice)
            rows["tts"].append({"lang": lang, "seconds_audio": round(len(audio) / 24000, 2), "synth_s": round(dt, 3), "rtf": round(rtf, 3)})
            heard, st = stt(audio)
            rows["stt"].append({"lang": lang, "said": text, "heard": heard, "latency_s": round(st, 3),
                                "rtf": round(st / (len(audio) / 24000), 3)})
    decide("warm up")
    for text in EN + ZH + ["Turn off the living room lights.", "Honey, did you feed the cat?"]:
        answers, dt = decide(text)
        rows["decider"].append({"text": text, "latency_ms": round(dt * 1000), "route": answers.get("route", {}).get("choice"),
                                "addressed": answers.get("addressed", {}).get("noul")})
    json.dump(rows, open(out, "w"), ensure_ascii=False, indent=1); print(json.dumps(rows, ensure_ascii=False))


def load(seconds):
    tts = KokoroTts(threads=4); end = time.time() + seconds; n = 0
    while time.time() < end:
        audio, _, _ = tts_rtf(tts, ZH[n % 2] if n % 3 == 0 else EN[n % 2], "zh" if n % 3 == 0 else "en",
                              "zf_xiaobei" if n % 3 == 0 else None)
        stt(audio); decide(EN[n % 2]); n += 1
    print(json.dumps({"load_cycles": n, "seconds": seconds}))


def roundtrip(out):
    tts = KokoroTts(threads=4); rows = []
    for text in ZH:
        clip = tts.synth(text, "zh", "zf_xiaobei")
        heard, st = stt(clip)
        t = time.perf_counter()
        reply = post_json(NANO, {"model": "nemochonk-nano-95b-a7b-preview", "max_tokens": 400,
                                 "chat_template_kwargs": {"enable_thinking": False},
                                 "messages": [{"role": "system", "content": "你是一个语音助手。请用简短的中文口语回答，一两句话。"},
                                              {"role": "user", "content": heard}]})["choices"][0]["message"]["content"]
        nano_s = time.perf_counter() - t
        audio, tts_s, rtf = tts_rtf(tts, reply, "zh", "zf_xiaobei")
        back, _ = stt(audio)
        sf.write(f"/tmp/rt-{len(rows)}.wav", audio, 24000)
        rows.append({"said": text, "stt_heard": heard, "stt_s": round(st, 2), "nano_reply": reply, "nano_s": round(nano_s, 2),
                     "tts_s": round(tts_s, 2), "tts_rtf": round(rtf, 3), "reply_audio_s": round(len(audio) / 24000, 2),
                     "reply_reheard": back})
    json.dump(rows, open(out, "w"), ensure_ascii=False, indent=1); print(json.dumps(rows, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    {"measure": lambda: measure(sys.argv[2]), "load": lambda: load(float(sys.argv[2])),
     "roundtrip": lambda: roundtrip(sys.argv[2])}[sys.argv[1]]()
