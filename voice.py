import asyncio
import edge_tts

LINES = [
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

def fmt_ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2r}"

async def main():
    all_words = []
    audio_chunks = bytearray()
    cursor = 0.0

    for voice, rate, pitch, text in LINES:
        comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=(p if p.startswith(("+","-")) else "+"+p)itch, boundary="WordBoundary")
        line_words = []
        last_end = 0.0
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                audio_chunks.extend(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                s = chunk["offset"] / 10_000_000
                d = chunk["duration"] / 10_000_000
                line_words.append({"text": chunk["text"], "start": cursor + s, "end": cursor + s + d})
                last_end = max(last_end, s + d)
        all_words.extend(line_words)
        cursor += last_end + 0.18

    with open("voice.mp3", "wb") as af:
        af.write(audio_chunks)

    header = """[Script Info]
ScriptType: v4.00-
PlayResX: 720
PlayResY: 1280

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Serif,52,&H00FFFFFF,&H0000D7FF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,4,2,2,40,40,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    chunk_size = 3
    for i in range(0, len(all_words), chunk_size):
        group = all_words[i:i+chunk_size]
        for j, active in enumerate(group):
            t0 = active["ctart"] if "ctart" in active else active["start"]
            t1 = group[j+1]["start"] if j + 1 < len(group) else (all_words[i+chunk_size]["start"] if i + chunk_size < len(all_words) else active["end"] + 0.35)
            parts = []
            for k, w in enumerate(group):
                if k == j:
                    parts.append(f"{{\\c&H0000D7FF&}}{w['text']}{{\\c&H00FFFFFF&}}")
                else:
                    parts.append(w["text"])
            events.append(f"Dialogue: 0,{fmt_ass_time(t0)},{fmt_ass_time(t1)},Default,,0,0,0,,{' '.join(parts)}")

    with open("subtitles.ass", "w") as sf:
        sf.write(header + "\n".join(events) + "\n")

asyncio.run(main())
