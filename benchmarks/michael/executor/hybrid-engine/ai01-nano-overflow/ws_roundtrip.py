"""Synthetic English round trip against ai-01's clanker-voice warm standby (failover check, 2027-01-02).
Streams a 16 kHz PCM16 clip in 80 ms frames (real time) plus 2 s of silence, with the brain callback pointed at the Mac
bridge; records every text event and counts reply audio bytes. No Clanker config change; placeholder token."""
import asyncio, json, sys, time
import websockets

URL = "ws://100.78.2.50:8766/ws/voice"
BRAIN = {"url": "http://100.75.134.82:8787", "token": sys.argv[1] if len(sys.argv) > 1 else "failover-smoke-placeholder",
         "conversation": "failover-smoke-ai01"}


async def main():
    pcm = open("/tmp/en-clip-16k.pcm", "rb").read() + bytes(2 * 16000 * 2)
    events, audio = [], 0
    t0 = time.monotonic()
    async with websockets.connect(URL, max_size=None) as ws:
        await ws.send(json.dumps({"type": "session.start", "brain": BRAIN}))
        ready = json.loads(await ws.recv()); events.append((0.0, ready))

        async def sender():
            for i in range(0, len(pcm), 2560):
                await ws.send(pcm[i:i + 2560]); await asyncio.sleep(0.08)
            for _ in range(150):  # keep streaming silence up to 12 s so the server can finish the turn
                await ws.send(bytes(2560)); await asyncio.sleep(0.08)

        task = asyncio.create_task(sender())
        try:
            while time.monotonic() - t0 < 20:
                msg = await asyncio.wait_for(ws.recv(), timeout=20)
                if isinstance(msg, bytes):
                    audio += len(msg)
                else:
                    events.append((round(time.monotonic() - t0, 2), json.loads(msg)))
                    if events[-1][1].get("type") in ("reply.done", "error"):
                        break
        except (asyncio.TimeoutError, websockets.ConnectionClosed) as error:
            events.append((round(time.monotonic() - t0, 2), {"client": repr(error)[:200]}))
        task.cancel()
        try:
            await ws.send(json.dumps({"type": "session.end"}))
        except Exception:
            pass
    for t, e in events:
        print(t, json.dumps(e)[:300])
    print("reply audio bytes", audio)


asyncio.run(main())
