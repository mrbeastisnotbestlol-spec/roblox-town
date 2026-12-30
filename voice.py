import os, json, time, asyncio, urllib.request, edge_tts

SAFE_VOICES = {"en-US-ChristopherNeural", "en-US-GuyNeural", "en-US-JennyNeural", "en-US-AriaNeural"}
DEFAULT_LINES = [
    ("en-US-ChristopherNeural", "+8%", "-2Hz", "In this town, I was the strongest aura farmer."),
    ("en-US-ChristopherNeural", "+10%", "-2Hz", "Until he walked in."),
    ("en-US-JennyNeural", "+8%", "+2Hz", "That is Ren!"),
    ("en-US-ChristopherNeural", "+10%", "-3Hz", "Come at me, bro."),
    ("en-US-GuyNeural", "+8%", "-1Hz", "You first."),
    ("en-US-GuyNeural", "+12%", "+0Hz", "Too slow. You missed."),
    ("en-US-ChristopherNeural", "+10%", "-3Hz", "You were not the target."),
    ("en-US-GuyNeural", "+10%", "-1Hz", "Still waiting for you to move."),
    ("en-US-ChristopherNeural", "+12%", "-3Hz", "Watch your step!")
]

def get_story_lines():
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        return DEFAULT_LINES
    try:
        prompt = (
            'Write a viral 9-line anime-Roblox battle dialogue starting with "In this town, ". '
            'Return ONLY a JSON array of 9 items: [voice, rate, pitch, line]. '
            'Use ONLY voices "en-US-ChristopherNeural", "en-US-GuyNeural", or "en-US-JennyNeural". '
            'Keep lines punchy (3 to 8 words each).'
        )
        api_url = "https://openrouter." + "ai/api/v1/chat/completions"
        req = urllib.request.Request(
            api_url,
            data=json.dumps({"model": "openrouter/free", "messages": [{"role": "user", "content": prompt}]}).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        )
        res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
        txt = res["choices"][0]["message"]["content"].strip()
        txt = txt[txt.find("["):txt.rfind("]")+1]
        parsed = json.loads(txt)
        if isinstance(parsed, list) and len(parsed) >= 5:
            cleaned = []
            for item in parsed[:9]:
                v = item[0] if item[0] in SAFE_VOICES else "en-US-ChristopherNeural"
                r = item[1] if str(item[1]).startswith(("+","-")) else "+8%"
                p = item[2] if str(item[2]).startswith(("+","-")) else "+0Hz"
                cleaned.append((v, r, p, str(item[3])))
            return cleaned
    except Exception as e:
        print("Fallback story used:", e)
    return DEFAULT_LINES

def fmt_ass(sec):
    return f"{int(sec//3600)}:{int((sec%3600)//60):02d}:{sec%60:05.2f}"

async def synth_line(v, r, p, tx):
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(tx, voice=v, rate=r, pitch=p, boundary="WordBoundary")
            lw, lend, buf = [], 0.0, bytearray()
            async for ch in comm.stream():
                if ch["type"] == "audio": buf.extend(ch["data"])
                elif ch["type"] == "WordBoundary":
                    s, d = ch["offset"]/1e7, ch["duration"]/1e7
                    lw.append({"t": ch["text"], "s": s, "e": s+d})
                    lend = max(lend, s+d)
            if buf:
                return buf, lw, lend
        except Exception as e:
            print(f"Retry {attempt+1} for {v}: {e}")
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError("edge-tts failed after retries")

async def main():
    lines = get_story_lines()
    words, audio, cur = [], bytearray(), 0.0
    for v, r, p, tx in lines:
        buf, lw, lend = await synth_line(v, r, p, tx)
        audio.extend(buf)
        for w in lw:
            words.append({"t": w["t"], "s": cur + w["s"], "e": cur + w["e"]})
        cur += lend + 0.16
    open("voice.mp3", "wb").write(audio)
    hdr = "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Default,DejaVu Serif,52,&H00FFFFFF,&H0000D7FF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,4,2,2,40,40,260,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    evs = []
    for i in range(0, len(words), 3):
        grp = words[i:i+3]
        for j, ac in enumerate(grp):
            t1 = grp[j+1]["s"] if j+1 < len(grp) else (words[i+3]["s"] if i+3 < len(words) else ac["e"]+0.35)
            pts = [f"{{\\c&H0000D7FF&}}{w['t']}{{\\c&H00FFFFFF&}}" if k==j else w["t"] for k, w in enumerate(grp)]
            evs.append(f"Dialogue: 0,{fmt_ass(ac['s'])},{fmt_ass(t1)},Default,,0,0,0,,{' '.join(pts)}")
    open("subtitles.ass", "w").write(hdr + "\n".join(evs) + "\n")

asyncio.run(main())
