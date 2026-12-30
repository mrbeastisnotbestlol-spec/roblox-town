import os, json, asyncio, urllib.request, edge_tts

DEFAULT_LINES = [
    ("en-US-ChristopherNeural", "+8%", "-2Hz", "In this town, I was the strongest aura farmer."),
    ("en-US-ChristopherNeural", "+10%", "-2Hz", "Until he walked in."),
    ("en-US-AriaNeural", "+8%", "+2Hz", "That is Ren!"),
    ("en-US-ChristopherNeural", "+10%", "-3Hz", "Come at me, bro."),
    ("en-US-AndrewNeural", "+8%", "-1Hz", "You first."),
    ("en-US-AndrewNeural", "+12%", "+0Hz", "Too slow. You missed."),
    ("en-US-ChristopherNeural", "+10%", "-3Hz", "You were not the target."),
    ("en-US-AndrewNeural", "+10%", "-1Hz", "Still waiting for you to move."),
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
            'Use only voices "en-US-ChristopherNeural" (Hero), "en-US-AndrewNeural" (Rival), or "en-US-AriaNeural" (Spectator). '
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
            return parsed
    except Exception as e:
        print("Fallback story used:", e)
    return DEFAULT_LINES

def fmt_ass(sec):
    return f"{int(sec//3600)}:{int((sec%3600)//60):02d}:{sec%60:05.2f}"

async def main():
    lines = get_story_lines()
    words, audio, cur = [], bytearray(), 0.0
    for v, r, p, tx in lines:
        comm = edge_tts.Communicate(tx, voice=v, rate=r, pitch=(p if p.startswith(("+","-")) else "+"+p), boundary="WordBoundary")
        lw, lend = [], 0.0
        async for ch in comm.stream():
            if ch["type"] == "audio": audio.extend(ch["data"])
            elif ch["type"] == "WordBoundary":
                s, d = ch["offset"]/1e7, ch["duration"]/1e7
                lw.append({"t": ch["text"], "s": cur+s, "e": cur+s+d})
                lend = max(lend, s+d)
        words.extend(lw); cur += lend + 0.16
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
